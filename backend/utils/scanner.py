import random
from models import ScanResult, Notification, Scan, ScanTask
from models.base import get_ist_time
from datetime import datetime, timezone, timedelta
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
import asyncio
import importlib.util
import traceback
import logging
import threading
import uuid

from sqlalchemy import select
from database import AsyncSessionLocal

executor = ThreadPoolExecutor()
cancellation_events = {}
last_heartbeats = {}  # {reference_id: datetime}
heartbeat_lock = threading.Lock()


def initialize_heartbeat(reference_id: str):
    with heartbeat_lock:
        last_heartbeats[reference_id] = datetime.now(timezone.utc)


def update_heartbeat(reference_id: str):
    with heartbeat_lock:
        if reference_id in last_heartbeats:
            last_heartbeats[reference_id] = datetime.now(timezone.utc)


def _try_parse_uuid(value: str):
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None


async def cancel_scan_in_db(reference_id: str, reason: str = "Tab closed or manual stop"):
    """
    Centralized logic to mark a scan as failed/cancelled in the DB
    and signal any running tasks to stop.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ScanResult).where(ScanResult.reference_id == reference_id)
        )
        scan_result = result.scalar_one_or_none()

        if not scan_result:
            rid = _try_parse_uuid(reference_id)
            if rid:
                scan_result = await session.get(ScanResult, rid)

        if not scan_result:
            logging.warning(f"cancel_scan_in_db: No ScanResult found for {reference_id}")
            return

        if scan_result.is_completed:
            return

        if scan_result.reference_id in cancellation_events:
            cancellation_events[scan_result.reference_id].set()

        scan_result.is_completed = True
        scan_result.is_failed = True
        scan_result.has_error = True
        scan_result.error_message = f"Scan cancelled ({reason})."
        scan_result.end_time = get_ist_time()

        task = None
        task_id = _try_parse_uuid(scan_result.reference_id)
        if task_id:
            task = await session.get(ScanTask, task_id)

        if not task:
            task_result = await session.execute(
                select(ScanTask).where(
                    ScanTask.scan_id == scan_result.scan_id,
                    ScanTask.status.in_(("pending", "running")),
                )
            )
            tasks = list(task_result.scalars().all())
        else:
            tasks = [task]

        for t in tasks:
            t.status = "failed"
            t.completed_at = get_ist_time()

        await session.commit()


async def _fail_stale_agent_runs(session, ist_now):
    """
    If the Windows agent dies mid-run, ScanResult stays incomplete and the UI
    shows Pending forever. Fail those rows when the agent has gone quiet.
    """
    from models import Agent

    stale_before = ist_now - timedelta(minutes=10)
    agent_cutoff = ist_now - timedelta(minutes=5)

    result = await session.execute(
        select(ScanResult).where(ScanResult.is_completed == False, ScanResult.source == "agent")
    )
    open_results = list(result.scalars().all())
    if not open_results:
        return

    for sr in open_results:
        started = sr.start_time or ist_now
        if started > stale_before:
            continue

        task = None
        task_id = _try_parse_uuid(sr.reference_id)
        if task_id:
            task = await session.get(ScanTask, task_id)

        agent = None
        if task:
            agent = await session.get(Agent, task.agent_id)
        agent_alive = bool(
            agent
            and agent.last_seen
            and agent.last_seen > agent_cutoff
            and (agent.status or "").lower() == "online"
        )
        if agent_alive:
            continue

        sr.is_completed = True
        sr.is_failed = True
        sr.has_error = True
        sr.error_message = sr.error_message or "Agent went offline before the scan finished."
        sr.end_time = ist_now
        if task and task.status in ("pending", "running"):
            task.status = "failed"
            task.completed_at = ist_now
        logging.warning("Marked stale agent run %s as failed (agent offline)", sr.reference_id)

    await session.commit()


async def _monitor_heartbeats():
    """
    Background task (runs on the main event loop)
    to monitor frontend heartbeats and auto-cancel inactive scans.
    """
    logging.info("💓 Starting Heartbeat Monitor task...")
    while True:
        try:
            now = datetime.now(timezone.utc)
            to_cancel = []
            with heartbeat_lock:
                for ref_id, last_time in list(last_heartbeats.items()):
                    if (now - last_time).total_seconds() > 120:
                        to_cancel.append(ref_id)

            for ref_id in to_cancel:
                await cancel_scan_in_db(ref_id, reason="Inactivity timeout")

                with heartbeat_lock:
                    if ref_id in last_heartbeats:
                        del last_heartbeats[ref_id]

            async with AsyncSessionLocal() as session:
                await _fail_stale_agent_runs(session, get_ist_time())
        except Exception as e:
            logging.error(f"Heartbeat Monitor Error: {e}")

        await asyncio.sleep(10)


if getattr(sys, "frozen", False):
    app_path = os.path.dirname(sys.executable)
else:
    path_in_sub = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.abspath(os.path.join(path_in_sub, ".."))

resource_base = getattr(sys, "_MEIPASS", app_path)

astra_scripts_resource_path = os.path.join(resource_base, "astra_scripts")

astra_scripts_write_path = os.path.join(app_path, "astra_scripts")
os.makedirs(astra_scripts_write_path, exist_ok=True)

bin_path = os.path.join(app_path, "bin")
redis_path = os.path.join(app_path, "redis")

success_messages = [
    "✅ Scan '{name}' completed successfully. All systems are go!",
    "✅ Hooray! Scan '{name}' is finished and ready for review.",
    "✅ Scan '{name}' wrapped up nicely. Check your results!",
    "✅ Security scan '{name}' completed without issues.",
    "✅ Success! Your scan '{name}' is now available.",
]

failure_messages = [
    "❌ Scan '{name}' failed. Please try again later.",
    "❌ Uh-oh! Something went wrong with scan '{name}'.",
    "❌ Scan '{name}' ran into a problem. Check logs or re-run.",
    "❌ Scan '{name}' failed to complete. Contact support if needed.",
    "❌ The scan '{name}' didn't finish as expected.",
]


def categorize_severity(cvss_score):
    """Categorizes severity based on CVSS score."""
    try:
        score = float(cvss_score)
        if score >= 9.0:
            return "Critical"
        elif score >= 7.0:
            return "High"
        elif score >= 4.0:
            return "Medium"
        elif score >= 0.1:
            return "Low"
        else:
            return "Info"
    except ValueError:
        return "Unknown"


def extract_vulnerabilities_web(raw_text: str):
    vulnerabilities = []
    lines = raw_text.splitlines()
    for line in lines:
        cve_matches = re.findall(r"(CVE-\d{4}-\d{4,5})", line)
        for cve in cve_matches:
            score_match = re.search(r"\b(\d+\.\d+)\b", line)

            score = "7.5"
            if score_match:
                try:
                    val = float(score_match.group(1))
                    if 0.0 <= val <= 10.0:
                        score = str(val)
                except Exception:
                    pass

            severity = categorize_severity(score)

            if not any(v["name"] == cve for v in vulnerabilities):
                vulnerabilities.append(
                    {
                        "name": cve,
                        "severity": severity,
                        "score": score,
                    }
                )
    return vulnerabilities


def extract_vulnerabilities_nmap(raw_text: str):
    results = []
    current_ip = None
    ip_vulns = {}
    lines = raw_text.splitlines()
    for line in lines:
        ip_match = re.search(r"Nmap scan report for\s+(.+)", line)
        if ip_match:
            content = ip_match.group(1)
            ip_parens = re.search(r"\(([\d\.]+)\)", content)
            if ip_parens:
                current_ip = ip_parens.group(1)
            else:
                current_ip = content

            if current_ip not in ip_vulns:
                ip_vulns[current_ip] = []

            print(f"DEBUG: Found target: {current_ip}")

        cve_match = re.search(r"(CVE-\d{4}-\d{4,5})", line)
        if cve_match and current_ip:
            cve_id = cve_match.group(1)
            dummy_score = "7.5"
            severity = categorize_severity(dummy_score)
            if not any(v["name"] == cve_id for v in ip_vulns[current_ip]):
                ip_vulns[current_ip].append(
                    {
                        "name": cve_id,
                        "severity": severity,
                        "score": dummy_score,
                    }
                )

    for ip, vulns in ip_vulns.items():
        results.append({ip: vulns})

    return results


def _run_native_scan(
    astra_scripts_resource_path: str,
    astra_scripts_write_path: str,
    target: str,
    scan_result_id: str,
    cancel_event: threading.Event = None,
    scan_type: str = None,
):
    astra_file = os.path.join(astra_scripts_resource_path, "Astra.py")

    if astra_scripts_resource_path not in sys.path:
        sys.path.insert(0, astra_scripts_resource_path)

    spec = importlib.util.spec_from_file_location("astra_module", astra_file)
    astra_module = importlib.util.module_from_spec(spec)
    sys.modules["astra_module"] = astra_module
    spec.loader.exec_module(astra_module)

    dispatch_type = None
    if scan_type == "ISO":
        dispatch_type = "iso"
    elif scan_type == "Web Application":
        dispatch_type = "web_scan"

    if hasattr(astra_module, "run_astra"):
        return astra_module.run_astra(
            rf"{target}",
            scan_result_id,
            return_results=True,
            cancel_event=cancel_event,
            scan_type=dispatch_type,
        )
    else:
        raise AttributeError("run_astra function not found in Astra.py")


async def run_scan_task(scan_result_id, scan_type: str):
    if isinstance(scan_result_id, str):
        scan_result_id = uuid.UUID(scan_result_id)

    async with AsyncSessionLocal() as session:
        scan_result = await session.get(ScanResult, scan_result_id)
        if not scan_result:
            return
        scan_result.start_time = get_ist_time()
        await session.commit()

        cancel_event = threading.Event()
        cancellation_events[scan_result.reference_id] = cancel_event

        scan = None
        try:
            scan = await session.get(Scan, scan_result.scan_id)
            if not scan:
                raise ValueError("Linked Scan not found")
            target = scan.target
            loop = asyncio.get_running_loop()

            scan_data_tuple = await loop.run_in_executor(
                executor,
                _run_native_scan,
                astra_scripts_resource_path,
                astra_scripts_write_path,
                target,
                str(scan_result_id),
                cancel_event,
                scan_type,
            )

            if scan_data_tuple:
                json_data, html_report = scan_data_tuple
            else:
                json_data, html_report = ({}, "<p>Error: No data returned or Scan Cancelled</p>")

            # Re-fetch in case session state drifted during executor wait
            scan_result = await session.get(ScanResult, scan_result_id)
            scan = await session.get(Scan, scan_result.scan_id) if scan_result else None
            if not scan_result:
                return

            scan_result.report_html = html_report

            if scan_type == "Web Application":
                cve_list = json_data.get("Network Mapper", "")
                print(f"DEBUG: Web Scan Nmap output (full): {cve_list}")
                scan_result.vulnerabilities = extract_vulnerabilities_web(cve_list)
            elif scan_type == "Network Scan":
                cve_list = json_data.get("Finding Out CVEs", "")
                print(f"DEBUG: Scan Results Keys: {list(json_data.keys())}")
                print(f"DEBUG: Nmap output (full): {cve_list}")
                scan_result.vulnerabilities = extract_vulnerabilities_nmap(cve_list)

            scan_result.end_time = get_ist_time()
            scan_result.elapsed = (
                scan_result.end_time - scan_result.start_time
            ).total_seconds()

            if cancel_event.is_set():
                scan_result.is_completed = True
                scan_result.is_failed = True
                scan_result.has_error = True
                scan_result.error_message = "Scan was cancelled by user."
            else:
                scan_result.is_completed = True

            await session.commit()

            if not cancel_event.is_set() and scan:
                message = random.choice(success_messages).format(name=scan.scan_name)
                session.add(
                    Notification(
                        user_id=scan.user_id,
                        message=message,
                        date=get_ist_time(),
                        acknowledged=False,
                    )
                )
                await session.commit()

        except Exception:
            scan_result = await session.get(ScanResult, scan_result_id)
            if scan_result:
                scan_result.has_error = True
                scan_result.is_failed = True
                scan_result.error_message = traceback.format_exc()
                scan_result.end_time = get_ist_time()
                scan_result.is_completed = True
                await session.commit()

            if scan:
                name = scan.scan_name
                user_id = scan.user_id
            else:
                name = "Unknown"
                user_id = None

            message = random.choice(failure_messages).format(name=name)
            if user_id:
                session.add(
                    Notification(
                        user_id=user_id,
                        message=message,
                        date=get_ist_time(),
                        acknowledged=False,
                    )
                )
                await session.commit()
        finally:
            if scan_result:
                if scan_result.reference_id in cancellation_events:
                    del cancellation_events[scan_result.reference_id]
                with heartbeat_lock:
                    if scan_result.reference_id in last_heartbeats:
                        del last_heartbeats[scan_result.reference_id]
