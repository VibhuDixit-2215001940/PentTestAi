from fastapi import APIRouter, HTTPException, Header, Depends, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Dict, Any, Optional
import datetime
import logging
import os
import secrets
import random

from models import (
    Scan,
    ScanResult,
    Agent,
    ScanTask,
    AgentLog,
    ActivationPass as DownloadToken,
    User,
    Notification,
)
from models.base import get_ist_time
from astra_scripts.formating import generate_report, Network_generate_report, Device_generate_report
from astra_scripts.ping_scanner import Ping_generate_report
from astra_scripts.Astra import is_ip_or_network
from config import config
from utils.scanner import success_messages, failure_messages
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/agent", tags=["Agent"])


def get_client_ip(request: Request) -> str:
    """Extracts true client IP address behind proxies and load balancers (AWS ALB, Nginx, Cloudflare)."""
    for header in ["X-Forwarded-For", "X-Real-IP", "CF-Connecting-IP"]:
        val = request.headers.get(header)
        if val:
            ip = val.split(",")[0].strip()
            if ip:
                return ip
    return request.client.host if request.client else "127.0.0.1"


@router.get("/download")
async def download_agent_automatic(request: Request, db: AsyncSession = Depends(get_db)):
    """Endpoint for 'Smart Download' that encodes a registration token into the filename."""
    user_payload = getattr(request.state, "user", None)
    if not user_payload:
        raise HTTPException(status_code=401, detail="Unauthorized")

    user_id = parse_uuid(user_payload.get("sub"), "user id")
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    client_ip = get_client_ip(request)
    # Invalidate prior unused passes for this user so online-status never
    # hits MultipleResultsFound on (user_id, ip) duplicates.
    prior = await db.execute(
        select(DownloadToken).where(
            DownloadToken.user_id == user.id,
            DownloadToken.is_used == False,
        )
    )
    for old in prior.scalars().all():
        old.is_used = True

    token_record = DownloadToken(user_id=user.id, ip_address=client_ip)
    db.add(token_record)
    await db.commit()
    await db.refresh(token_record)

    build_name = "PentestAI-Agent.exe"
    file_path = os.path.join(config.STATIC_DIR, build_name)

    if not os.path.exists(file_path):
        # Fall back to legacy build artifact name if present.
        for candidate in (build_name, "AstraAgent.exe"):
            alt_path = os.path.join(os.getcwd(), "static", candidate)
            packaged = os.path.join(config.STATIC_DIR, candidate)
            if os.path.exists(packaged):
                file_path = packaged
                break
            if os.path.exists(alt_path):
                file_path = alt_path
                break
        else:
            raise HTTPException(
                status_code=404,
                detail="Agent executable not found on server. Build PentestAI-Agent.exe into backend/static first.",
            )

    # Stamp activation code into download name so double-click registration
    # can bind the agent to this user even when public IP differs (NAT/VPN).
    code = (token_record.code or secrets.token_hex(4)).strip()
    safe_filename = f"PentestAI-Agent_{code}.exe"
    headers = {
        "Content-Disposition": f'attachment; filename="{safe_filename}"',
        "Content-Type": "application/octet-stream",
        "Cache-Control": "no-cache",
        "X-Agent-Activation-Code": code,
    }

    with open(file_path, "rb") as f:
        content = f.read()

    return Response(content=content, headers=headers, media_type="application/octet-stream")


# --- Models ---

class AgentRegister(BaseModel):
    hostname: str
    os: str
    version: str = "1.0.0"
    download_token: Optional[str] = None


class AgentHeartbeat(BaseModel):
    status: str = "online"
    version: Optional[str] = None


class ReportPayload(BaseModel):
    task_id: str
    results: Dict[str, Any]
    report_html: Optional[str] = None
    is_failed: bool = False
    error_message: Optional[str] = None


class TaskAssignRequest(BaseModel):
    scan_id: str
    target: str


# --- Helper ---

async def verify_agent(
    authorization: str = Header(...), db: AsyncSession = Depends(get_db)
):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    secret = authorization.split(" ")[1].strip().strip("'\"")

    result = await db.execute(select(Agent).where(Agent.access_key == secret))
    agent = result.scalar_one_or_none()

    if not agent:
        logging.warning(f"VERIFY_AGENT: Auth failed for secret: {secret[:5]}...")
        raise HTTPException(status_code=401, detail="Unauthorized")

    return agent


# --- Endpoints ---

@router.post("/register")
async def register_agent(request: Request, data: AgentRegister, db: AsyncSession = Depends(get_db)):
    """Registers an agent. Can use either a download_token or existing auth session."""
    user = None
    token_record = None

    # 1. Try registration via Download Token
    if data.download_token:
        result = await db.execute(
            select(DownloadToken).where(
                DownloadToken.code == data.download_token,
                DownloadToken.is_used == False,
            )
        )
        token_record = result.scalar_one_or_none()
        if token_record:
            if token_record.expires_at > get_ist_time():
                user = await db.get(User, token_record.user_id)
                token_record.is_used = True
            else:
                raise HTTPException(status_code=410, detail="Download token expired")
        else:
            raise HTTPException(status_code=400, detail="Invalid or already used download token")

    # 2. Try Silent Registration via IP Matching (Fallback)
    if not user:
        client_ip = get_client_ip(request)
        raw_ip = request.client.host if request.client else ""
        logging.info(f"Attempting silent registration for IP: {client_ip} (raw: {raw_ip})")

        candidate_ips = list(set([client_ip, raw_ip, "127.0.0.1", "::1"]))

        result = await db.execute(
            select(DownloadToken).where(
                DownloadToken.ip_address.in_(candidate_ips),
                DownloadToken.is_used == False,
                DownloadToken.expires_at > get_ist_time(),
            )
        )
        tokens = list(result.scalars().all())
        token_record = max(tokens, key=lambda t: t.expires_at) if tokens else None

        if not token_record and (
            client_ip.startswith("172.")
            or raw_ip.startswith("172.")
            or client_ip.startswith("10.")
            or raw_ip.startswith("10.")
        ):
            result = await db.execute(
                select(DownloadToken).where(
                    DownloadToken.is_used == False,
                    DownloadToken.expires_at > get_ist_time(),
                )
            )
            fallback_tokens = list(result.scalars().all())
            if fallback_tokens:
                token_record = max(fallback_tokens, key=lambda t: t.expires_at)

        if token_record:
            user = await db.get(User, token_record.user_id)
            token_record.is_used = True
            logging.info(
                f"✨ Silent registration matched IP {client_ip} (via {token_record.ip_address}) to user {user.email if user else '?'}"
            )

    # 3. Fallback to existing user session (AuthMiddleware)
    if not user:
        user_payload = getattr(request.state, "user", None)
        if user_payload:
            user = await db.get(User, parse_uuid(user_payload.get("sub"), "user id"))

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required to register agent. No pending registration found for your IP.",
        )

    logging.info(f"DEBUG: Registering agent: {data.hostname} for user: {user.email}")

    result = await db.execute(
        select(Agent).where(Agent.hostname == data.hostname, Agent.user_id == user.id)
    )
    existing = result.scalar_one_or_none()

    if existing:
        # Re-launch must flip the agent online immediately — otherwise the
        # portal can still see a stale offline row until the first heartbeat.
        existing.status = "online"
        existing.last_seen = get_ist_time()
        existing.os = data.os or existing.os
        existing.version = data.version or existing.version
        await db.commit()
        return {
            "agent_id": str(existing.id),
            "secret": existing.access_key,
        }

    secret = secrets.token_urlsafe(32)
    agent = Agent(
        hostname=data.hostname,
        os=data.os,
        access_key=secret,
        user_id=user.id,
        version=data.version,
        status="online",
        last_seen=get_ist_time(),
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return {
        "agent_id": str(agent.id),
        "secret": secret,
    }


@router.post("/heartbeat")
async def heartbeat(
    data: AgentHeartbeat,
    agent: Agent = Depends(verify_agent),
    db: AsyncSession = Depends(get_db),
):
    agent.last_seen = get_ist_time()
    agent.status = data.status
    if data.version:
        agent.version = data.version

    threshold = get_ist_time() - datetime.timedelta(hours=1)
    result = await db.execute(
        select(ScanTask).where(
            ScanTask.agent_id == agent.id,
            ScanTask.status == "failed",
            ScanTask.completed_at > threshold,
        )
    )
    failed_tasks = result.scalars().all()
    await db.commit()

    return {
        "status": "ok",
        "cancel_tasks": [str(t.id) for t in failed_tasks],
    }


@router.get("/latest-version")
async def get_latest_version():
    """Returns the latest available agent version and download URL."""
    return {
        "version": config.LATEST_AGENT_VERSION,
        "download_url": f"{config.BACKEND_URL}/api/agent/download",
    }


@router.get("/online-status")
async def get_online_status(request: Request, db: AsyncSession = Depends(get_db)):
    """Endpoint used by frontend to check if user's agent is online."""
    user_payload = getattr(request.state, "user", None)
    if not user_payload:
        return {"is_online": False, "agent_name": None}

    user_id = parse_uuid(user_payload.get("sub"), "user id")
    # Keep in sync with /assign-task so the UI never shows "online" for an
    # agent that assign-task would reject (or the reverse).
    threshold = get_ist_time() - datetime.timedelta(minutes=5)

    result = await db.execute(
        select(Agent).where(
            Agent.user_id == user_id,
            Agent.last_seen > threshold,
        )
    )
    agents = list(result.scalars().all())
    # Prefer explicitly online agents; fall back to any recently heartbeating one.
    online_agents = [a for a in agents if (a.status or "").lower() == "online"]
    pool = online_agents or agents
    agent = max(pool, key=lambda a: a.last_seen) if pool else None

    if agent:
        is_outdated = bool(
            agent.version and agent.version != config.LATEST_AGENT_VERSION
        )
        return {
            "is_online": True,
            "agent_name": agent.hostname,
            "agent_id": str(agent.id),
            "version": agent.version,
            "is_outdated": is_outdated,
            "latest_version": config.LATEST_AGENT_VERSION,
        }

    return {"is_online": False, "agent_name": None}


@router.post("/assign-task")
async def assign_task(
    request: Request, data: TaskAssignRequest, db: AsyncSession = Depends(get_db)
):
    """Assigns a scan task to the user's available online agent."""
    user_payload = getattr(request.state, "user", None)
    if not user_payload:
        raise HTTPException(status_code=401, detail="Unauthorized")

    user_id = parse_uuid(user_payload.get("sub"), "user id")
    threshold = get_ist_time() - datetime.timedelta(minutes=5)

    result = await db.execute(
        select(Agent).where(
            Agent.user_id == user_id,
            Agent.last_seen > threshold,
        )
    )
    recent_agents = list(result.scalars().all())
    online_agents = [a for a in recent_agents if (a.status or "").lower() == "online"]
    pool = online_agents or recent_agents
    active_agent = max(pool, key=lambda a: a.last_seen) if pool else None

    if not active_agent:
        logging.warning(
            "assign-task: no agent for user=%s within 5m (recent=%s)",
            user_id,
            len(recent_agents),
        )
        raise HTTPException(status_code=404, detail="No online agents found for your account.")

    # Ensure status reflects that we are about to use this agent.
    active_agent.status = "online"
    active_agent.last_seen = get_ist_time()

    scan = await db.get(Scan, parse_uuid(data.scan_id, "scan id"))
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found.")

    if scan.user_id != user_id:
        raise HTTPException(status_code=403, detail="Forbidden: Scan does not belong to you.")

    # Supersede any leftover incomplete runs so refresh never hits MultipleResultsFound
    # and the agent does not keep two "running" tasks for the same scan.
    now = get_ist_time()
    stale_tasks = await db.execute(
        select(ScanTask).where(
            ScanTask.scan_id == scan.id,
            ScanTask.status.in_(("pending", "running")),
        )
    )
    for old_task in stale_tasks.scalars().all():
        old_task.status = "failed"
        old_task.completed_at = now

    stale_results = await db.execute(
        select(ScanResult).where(
            ScanResult.scan_id == scan.id,
            ScanResult.is_completed == False,
        )
    )
    for old_result in stale_results.scalars().all():
        old_result.is_completed = True
        old_result.is_failed = True
        old_result.has_error = True
        old_result.error_message = old_result.error_message or "Superseded by a new scan start."
        old_result.end_time = now

    task = ScanTask(
        agent_id=active_agent.id,
        scan_id=scan.id,
        target=data.target,
        scan_type=(
            "endpoint_scan"
            if scan.type == "Endpoint Scan"
            else (
                "ping_only"
                if scan.type == "Ping Only"
                else ("network_scan" if is_ip_or_network(data.target) else "web_scan")
            )
        ),
        status="pending",
    )
    db.add(task)
    await db.flush()

    new_result = ScanResult(
        scan_id=scan.id,
        reference_id=str(task.id),
        source="agent",
        is_completed=False,
        is_failed=False,
        has_error=False,
        start_time=now,
    )
    db.add(new_result)
    await db.commit()
    await db.refresh(task)
    await db.refresh(new_result)

    logging.info(
        f"Task {task.id} assigned to agent {active_agent.hostname} for target {data.target}"
    )

    return {
        "ref_id": str(task.id),
        "result_id": str(new_result.id),
        "agent_name": active_agent.hostname,
        "message": "Task assigned successfully",
    }


@router.get("/task")
async def get_task(agent: Agent = Depends(verify_agent), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ScanTask).where(
            ScanTask.agent_id == agent.id,
            ScanTask.status == "pending",
        )
    )
    pending_tasks = list(result.scalars().all())
    task = min(pending_tasks, key=lambda t: t.created_at) if pending_tasks else None

    if not task:
        return {}

    task.status = "running"
    agent.last_seen = get_ist_time()
    await db.commit()

    return {
        "task_id": str(task.id),
        "type": task.scan_type,
        "target": task.target,
        "profile": task.profile,
    }


@router.post("/report")
async def receive_report(
    payload: ReportPayload,
    agent: Agent = Depends(verify_agent),
    db: AsyncSession = Depends(get_db),
):
    try:
        task = await db.get(ScanTask, parse_uuid(payload.task_id, "task id"))
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        logging.info(
            f"Received report from agent {agent.hostname} for task {payload.task_id} (Target: {task.target})"
        )

        timed_out_tools = [
            k
            for k, v in payload.results.items()
            if isinstance(v, str) and "timed out" in v.lower()
        ]
        if timed_out_tools:
            logging.warning(f"⚠️ Task {payload.task_id} had timed out tools: {timed_out_tools}")

        logging.info(f"Scan result keys: {list(payload.results.keys())}")

        if task.status != "failed":
            task.status = "completed"
            task.completed_at = get_ist_time()
        else:
            logging.warning(
                f"Task {payload.task_id} is already marked as 'failed' (likely cancelled). Ignoring task status update."
            )

        is_network = is_ip_or_network(task.target)
        resource_path = (
            "/app/templates"
            if os.path.exists("/app/templates")
            else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "astra_scripts"))
        )

        html_content = payload.report_html
        if not html_content:
            try:
                if task.scan_type == "network_scan":
                    html_content = Network_generate_report(
                        payload.results,
                        "network_report.html",
                        f"{payload.task_id}.html",
                        resource_path=resource_path,
                        write_path=None,
                    )
                elif task.scan_type == "endpoint_scan":
                    html_content = Device_generate_report(
                        payload.results,
                        "device_report.html",
                        f"{payload.task_id}.html",
                        resource_path=resource_path,
                        write_path=None,
                    )
                elif task.scan_type == "ping_only":
                    html_content = Ping_generate_report(payload.results)
                else:
                    html_content = generate_report(
                        payload.results,
                        "report.html",
                        f"{payload.task_id}.html",
                        resource_path=resource_path,
                        write_path=None,
                    )
            except Exception as e:
                logging.error(f"Failed to generate HTML report: {e}")
                html_content = f"<p>Error generating report: {e}</p>"

        scan = await db.get(Scan, task.scan_id)
        if not scan:
            result = await db.execute(select(Scan).where(Scan.target == task.target))
            scan = result.scalar_one_or_none()

        if not scan:
            scan = Scan(
                scan_name=f"Agent Scan - {task.target}",
                description=f"Generated from task {payload.task_id}",
                target=task.target,
                type=(
                    "Endpoint Scan"
                    if task.scan_type == "endpoint_scan"
                    else ("Network Scan" if is_network else "Web Application")
                ),
                user_id=agent.user_id,
            )
            db.add(scan)
            await db.flush()

        result = await db.execute(
            select(ScanResult).where(ScanResult.reference_id == str(task.id))
        )
        scan_result = result.scalar_one_or_none()

        if scan_result:
            if not scan_result.is_failed:
                scan_result.is_completed = True
                scan_result.is_failed = payload.is_failed
                scan_result.has_error = payload.is_failed
                scan_result.error_message = payload.error_message if payload.is_failed else None
                scan_result.end_time = get_ist_time()

            scan_result.vulnerabilities = payload.results
            scan_result.report_html = html_content
        else:
            scan_result = ScanResult(
                scan_id=scan.id,
                reference_id=str(task.id),
                source="agent",
                is_completed=True,
                is_failed=payload.is_failed,
                has_error=payload.is_failed,
                error_message=payload.error_message if payload.is_failed else None,
                start_time=task.created_at,
                end_time=get_ist_time(),
                vulnerabilities=payload.results,
                report_html=html_content,
            )
            db.add(scan_result)

        if not scan_result.is_failed:
            if not payload.is_failed:
                message = random.choice(success_messages).format(name=scan.scan_name)
            else:
                message = random.choice(failure_messages).format(name=scan.scan_name)

            db.add(
                Notification(
                    user_id=scan.user_id,
                    message=message,
                    date=get_ist_time(),
                    acknowledged=False,
                )
            )
        else:
            logging.warning(
                f"Scan {payload.task_id} already marked as failed/cancelled. Skipping notification."
            )

        await db.commit()
        return {"status": "success", "message": "Report received and stored."}

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logging.error(f"Error processing agent report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/log")
async def log_agent_message(
    message: str,
    level: str = "INFO",
    agent: Agent = Depends(verify_agent),
    db: AsyncSession = Depends(get_db),
):
    db.add(AgentLog(agent_id=agent.id, log_message=message, level=level))
    await db.commit()
    return {"status": "ok"}
