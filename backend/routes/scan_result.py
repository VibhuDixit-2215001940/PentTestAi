import random
import traceback
from uuid import uuid4
from collections import Counter

from fastapi import APIRouter, HTTPException, Request, BackgroundTasks, Depends
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from models import ScanResult, Scan, ScanResultCreate
from models.base import get_ist_time
from utils import run_scan_task
from utils.scanner import cancel_scan_in_db
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/scan_result", tags=["Scan Results"])

start_messages = [
    "🚀 Scan '{name}' has just started. Sit tight!",
    "🛡️ Your scan '{name}' is in progress. We'll notify you once it's done.",
    "🔍 Scan '{name}' has kicked off. Monitoring security...",
    "📡 Beginning scan '{name}'. Please be patient.",
    "🕵️ Scan '{name}' is underway. Gathering data...",
]


def _serialize_scan_result(result: ScanResult) -> dict:
    return {
        "id": str(result.id),
        "scan_id": str(result.scan_id),
        "reference_id": result.reference_id,
        "created_at": result.created_at,
        "source": result.source,
        "is_completed": result.is_completed,
        "is_failed": result.is_failed,
        "has_error": result.has_error,
        "error_message": result.error_message,
        "start_time": result.start_time,
        "end_time": result.end_time,
        "elapsed": result.elapsed,
        "report_html": result.report_html,
        "vulnerabilities": result.vulnerabilities,
    }


@router.post("/", status_code=201)
async def create_scan_result(
    data: ScanResultCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        scan = await db.get(Scan, parse_uuid(data.scan_id, "scan id"))
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")

        if str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        reference_id = str(uuid4())
        new_result = ScanResult(
            scan_id=scan.id,
            reference_id=reference_id,
            source="web",
            is_completed=False,
            is_failed=False,
            has_error=False,
            start_time=get_ist_time(),
        )
        db.add(new_result)
        await db.commit()
        await db.refresh(new_result)

        background_tasks.add_task(run_scan_task, new_result.id, scan.type)

        message = random.choice(start_messages).format(name=scan.scan_name)
        return {
            "message": message,
            "reference_id": reference_id,
            "result_id": str(new_result.id),
        }
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel/{reference_id}")
async def cancel_scan(reference_id: str, request: Request):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        await cancel_scan_in_db(reference_id, reason="Manual stop")
        return {"status": "success", "message": f"Scan {reference_id} marked for cancellation."}

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/heartbeat/{reference_id}")
async def scan_heartbeat(reference_id: str):
    from utils.scanner import update_heartbeat

    update_heartbeat(reference_id)
    return {"status": "ok"}


@router.get("/track/{reference_id}")
async def track_scan(reference_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        result = await db.execute(
            select(ScanResult).where(ScanResult.reference_id == reference_id)
        )
        scan_result = result.scalar_one_or_none()

        if not scan_result:
            try:
                scan_result = await db.get(ScanResult, parse_uuid(reference_id, "result id"))
            except HTTPException:
                scan_result = None

        if not scan_result:
            return {"is_completed": False, "has_error": False, "error_message": None}

        scan = await db.get(Scan, scan_result.scan_id)
        if not scan or str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        return {
            "is_completed": scan_result.is_completed,
            "has_error": scan_result.has_error,
            "error_message": scan_result.error_message,
            "start_time": scan_result.start_time.isoformat() if scan_result.start_time else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{result_id}", status_code=200)
async def get_scan_result(result_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        result = await db.get(ScanResult, parse_uuid(result_id, "result id"))
        if not result:
            raise HTTPException(status_code=404, detail="Scan result not found")

        if not result.is_completed:
            raise HTTPException(status_code=400, detail="Scan is not completed yet.")

        scan = await db.get(Scan, result.scan_id)
        if not scan or str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        return _serialize_scan_result(result)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scan/{scan_id}", status_code=200)
async def get_scan_results_for_scan(
    scan_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        scan = await db.get(Scan, parse_uuid(scan_id, "scan id"))
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")

        if str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        result = await db.execute(
            select(ScanResult)
            .where(ScanResult.scan_id == scan.id)
            .order_by(desc(ScanResult.created_at))
        )
        results = result.scalars().all()
        return {"results": [_serialize_scan_result(r) for r in results]}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scanInfo/{result_id}", status_code=200)
async def get_scan_info(result_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        result = await db.get(ScanResult, parse_uuid(result_id, "result id"))
        if not result:
            raise HTTPException(status_code=404, detail="Scan result not found")

        scan = await db.get(Scan, result.scan_id)
        if not scan or str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        vulnerability_counts = {}
        if result.vulnerabilities and isinstance(result.vulnerabilities, list):
            counts = Counter([v.get("severity", "Info") for v in result.vulnerabilities])
            vulnerability_counts = dict(counts)

        return {
            "id": str(result.id),
            "reference_id": result.reference_id,
            "scan_id": str(result.scan_id),
            "scan_name": scan.scan_name if scan else "Unknown",
            "scan_type": scan.type if scan else "Web Application",
            "is_completed": result.is_completed,
            "is_failed": result.is_failed,
            "has_error": result.has_error,
            "error_message": result.error_message,
            "start_time": result.start_time.isoformat() if result.start_time else None,
            "end_time": result.end_time.isoformat() if result.end_time else None,
            "elapsed": result.elapsed,
            "report": result.report_html,
            "vulnerabilities": result.vulnerabilities,
            "vulnerability_counts": vulnerability_counts,
            "created_at": result.created_at.isoformat() if result.created_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
