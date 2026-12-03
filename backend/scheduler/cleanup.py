from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from models import Scan, ScanResult, ScanTask, Agent
from models.base import get_ist_time
from database import AsyncSessionLocal
import logging
import pytz


async def delete_old_soft_deleted_entries():
    print("🧹 Running cleanup job...")

    threshold_date = datetime.now(pytz.utc) - timedelta(days=30)
    # Compare with naive IST-style timestamps stored in DB by stripping tz if needed
    threshold_naive = threshold_date.replace(tzinfo=None)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Scan).where(
                Scan.is_deleted == True,
                Scan.deleted_at <= threshold_naive,
            )
        )
        old_scans = result.scalars().all()

        deleted_count = 0
        for scan in old_scans:
            await session.delete(scan)
            deleted_count += 1

        await session.commit()

    print(f"✅ Deleted {deleted_count} scan entries older than 30 days.")


async def check_failed_functions():
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ScanTask).where(ScanTask.status.in_(["running", "pending"]))
            )
            active_tasks = list(result.scalars().all())

            stale_count = 0
            now_time = get_ist_time()
            offline_threshold = now_time - timedelta(minutes=5)
            safety_timeout = now_time - timedelta(minutes=70)

            for task in active_tasks:
                agent = await session.get(Agent, task.agent_id)
                if not agent:
                    continue

                is_offline = agent.last_seen < offline_threshold or agent.status == "offline"

                if task.scan_type == "endpoint_scan" and (
                    now_time - task.created_at
                ).total_seconds() < 900:
                    is_offline = False

                is_net_scan = task.scan_type and task.scan_type.lower() in [
                    "network_scan",
                    "network scan",
                ]
                is_stale = is_net_scan and task.created_at < safety_timeout

                from utils.scanner import last_heartbeats, heartbeat_lock

                is_plugin_offline = False
                ref_id = str(task.id)
                plugin_timeout_threshold = datetime.now(timezone.utc) - timedelta(seconds=120)

                with heartbeat_lock:
                    if ref_id in last_heartbeats:
                        if last_heartbeats[ref_id] < plugin_timeout_threshold:
                            is_plugin_offline = True

                if is_offline or is_stale or is_plugin_offline:
                    if is_plugin_offline:
                        reason = "Chrome tab closed (heartbeat timeout)"
                    elif is_offline:
                        reason = f"Agent {agent.hostname} offline"
                    else:
                        reason = "Safety timeout (70m) reached"

                    logging.info(f"Cleanup: Marking task {task.id} as failed ({reason}).")

                    task.status = "failed"
                    task.completed_at = now_time

                    result = await session.execute(
                        select(ScanResult).where(ScanResult.reference_id == str(task.id))
                    )
                    scan_result = result.scalar_one_or_none()

                    if scan_result:
                        if not scan_result.is_completed:
                            scan_result.is_failed = True
                            scan_result.has_error = True
                            scan_result.is_completed = True
                            scan_result.end_time = now_time
                            scan_result.error_message = f"Automatic Failure: {reason}."
                    else:
                        scan = await session.get(Scan, task.scan_id)
                        if scan:
                            session.add(
                                ScanResult(
                                    scan_id=scan.id,
                                    reference_id=str(task.id),
                                    source="agent",
                                    is_completed=True,
                                    is_failed=True,
                                    has_error=True,
                                    start_time=now_time,
                                    end_time=now_time,
                                    error_message=f"Automatic Failure: {reason}.",
                                    report_html=(
                                        "<div style='color:red; padding:20px;'>"
                                        f"<h3>Scan Interrupted</h3><p>{reason}</p></div>"
                                    ),
                                )
                            )

                    stale_count += 1

            if stale_count > 0:
                logging.info(f"✅ Marked {stale_count} stale agent tasks as failed.")

            stale_results = await session.execute(
                select(ScanResult).where(
                    ScanResult.is_completed == False,
                    ScanResult.has_error == False,
                    ScanResult.source == "agent",
                )
            )
            for res in stale_results.scalars().all():
                if res.created_at < get_ist_time() - timedelta(minutes=120):
                    res.is_failed = True
                    res.has_error = True
                    res.is_completed = True
                    res.end_time = get_ist_time()
                    res.error_message = "Scan timed out or agent failed to report back."

            await session.commit()

    except Exception as e:
        logging.error(f"❌ Error while checking failed scans: {e}")
