from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
import psutil

from models import Scan
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/setting", tags=["setting"])


@router.get("/keypoints")
async def get_pentestai_usage(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        total_scans = (
            await db.execute(
                select(func.count())
                .select_from(Scan)
                .where(Scan.user_id == uid, Scan.is_deleted == False)
            )
        ).scalar() or 0

        keyword = "Python"
        target_proc = None
        for proc in psutil.process_iter(["pid", "name", "cmdline", "cpu_percent", "memory_info"]):
            try:
                if proc.info["name"] == "python.exe" and any(
                    keyword in cmd for cmd in (proc.info["cmdline"] or [])
                ):
                    target_proc = proc
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if not target_proc:
            raise HTTPException(status_code=404, detail="PentestAI python process not found")

        cpu = target_proc.cpu_percent(interval=1)
        memory = target_proc.memory_info().rss / (1024**2)

        if cpu < 40:
            cpu_alert = {"level": "Healthy", "message": "CPU load is within optimal limits."}
        elif cpu < 70:
            cpu_alert = {
                "level": "Warning",
                "message": "CPU usage is getting high. Performance might degrade under load.",
            }
        else:
            cpu_alert = {
                "level": "Critical",
                "message": "CPU usage is too high. This might affect scanning performance.",
            }

        if memory < 500:
            memory_alert = {"level": "Healthy", "message": "Memory usage is under safe limits."}
        elif memory < 1500:
            memory_alert = {
                "level": "Warning",
                "message": "Memory usage is elevated. Consider checking background processes.",
            }
        else:
            memory_alert = {
                "level": "Critical",
                "message": "Memory usage is critically high. This can lead to crashes or slowdowns.",
            }

        return {
            "process": "python.exe",
            "pid": target_proc.pid,
            "cpu_percent": round(cpu, 2),
            "cpu_alert": cpu_alert,
            "memory_used_mb": round(memory, 2),
            "memory_alert": memory_alert,
            "total_scans": total_scans,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/donut-usage")
def get_scanner_usage():
    try:
        total_memory = psutil.virtual_memory().total / (1024**2)
        memory_usage = {"total": round(total_memory, 2), "used_by_astra": None}

        disk = psutil.disk_usage("/")
        disk_usage = {
            "total": round(disk.total / (1024**3), 2),
            "used": round(disk.used / (1024**3), 2),
            "free": round(disk.free / (1024**3), 2),
        }

        astra_memory = 0
        for proc in psutil.process_iter(["name", "memory_info", "cmdline"]):
            try:
                if proc.info["name"] == "python.exe" and any(
                    "main.py" in arg for arg in (proc.info["cmdline"] or [])
                ):
                    astra_memory = proc.memory_info().rss / (1024**2)
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        memory_usage["used_by_astra"] = round(astra_memory, 2)
        return {"memory_usage": memory_usage, "disk_usage": disk_usage}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
