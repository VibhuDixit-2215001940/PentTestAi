from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import pytz

from models import Scan, ScanResult
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/about", tags=["about"])


def format_ist_time(utc_datetime):
    if utc_datetime is None:
        return None
    ist_timezone = pytz.timezone("Asia/Kolkata")
    if utc_datetime.tzinfo is None:
        utc_datetime = pytz.utc.localize(utc_datetime)
    ist_datetime = utc_datetime.astimezone(ist_timezone)
    return ist_datetime.strftime("%B %d, %Y %I:%M %p")


@router.get("/allScanInfo")
async def get_all_scans_info(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        scans_result = await db.execute(select(Scan).where(Scan.user_id == uid))
        all_scans = scans_result.scalars().all()
        if not all_scans:
            return {"message": "No scans found for this user.", "data": []}

        scan_ids = [scan.id for scan in all_scans]
        results = await db.execute(select(ScanResult).where(ScanResult.scan_id.in_(scan_ids)))
        scan_results = results.scalars().all()

        result_map = {}
        for res in scan_results:
            result_map[str(res.scan_id)] = {
                "start_time": format_ist_time(res.start_time),
                "end_time": format_ist_time(res.end_time),
            }

        combined_data = []
        for scan in all_scans:
            scan_id_str = str(scan.id)
            result_data = result_map.get(scan_id_str, {})
            combined_data.append(
                {
                    "scan_id": scan_id_str,
                    "scan_name": scan.scan_name,
                    "target": scan.target,
                    "start_time": result_data.get("start_time"),
                    "end_time": result_data.get("end_time"),
                }
            )

        return {"total_scans": len(combined_data), "data": combined_data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
