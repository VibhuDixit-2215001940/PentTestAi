from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import traceback

from models import Scan, ScanCreate, User, ScanResult
from models.base import get_ist_time
from utils import is_valid_url, is_valid_ip
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/scans", tags=["All Scans"])


@router.get("/", status_code=200)
async def get_all_scans(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(
            select(Scan).where(Scan.user_id == uid, Scan.is_deleted == False)
        )
        scans = result.scalars().all()

        all_scans = [
            {
                "id": str(scan.id),
                "type": scan.type,
                "scan_name": scan.scan_name,
                "description": scan.description,
                "target": scan.target,
                "created_at": scan.created_at,
            }
            for scan in scans
        ]
        return {"scans": sorted(all_scans, key=lambda s: s["created_at"], reverse=True)}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in get_all_scans: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/deleted", status_code=200)
async def get_all_Deleted_scans(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(
            select(Scan).where(Scan.user_id == uid, Scan.is_deleted == True)
        )
        scans = result.scalars().all()

        all_scans = [
            {
                "id": str(scan.id),
                "type": scan.type,
                "scan_name": scan.scan_name,
                "description": scan.description,
                "target": scan.target,
                "created_at": scan.created_at,
            }
            for scan in scans
        ]
        return {"scans": sorted(all_scans, key=lambda s: s["created_at"], reverse=True)}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in get_all_Deleted_scans: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{scan_id}", status_code=200)
async def get_webscan(scan_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        scan = await db.get(Scan, parse_uuid(scan_id, "scan id"))
        if not scan or scan.is_deleted:
            raise HTTPException(status_code=404, detail="Scan not found or deleted.")

        if str(scan.user_id) != user_id:
            raise HTTPException(
                status_code=400, detail="Forbidden: You don't have access to this scan."
            )

        running = await db.execute(
            select(ScanResult)
            .where(ScanResult.scan_id == scan.id, ScanResult.is_completed == False)
            .order_by(ScanResult.start_time.desc())
        )
        # Multiple incomplete rows can exist if Start was clicked twice; never
        # use scalar_one_or_none() here — it 500s the whole scan detail page.
        running_scan = running.scalars().first()

        return {
            "id": str(scan.id),
            "scan_name": scan.scan_name,
            "description": scan.description,
            "type": scan.type,
            "target": scan.target,
            "created_at": scan.created_at,
            "deleted_at": scan.deleted_at if scan.deleted_at else None,
            "runningScan": running_scan.reference_id if running_scan else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in get_webscan: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", status_code=201)
async def create_webscan(
    data: ScanCreate, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        if (user_payload or {}).get("premium_key") == "demo":
            raise HTTPException(
                status_code=403,
                detail="Demo access is read-only. Create a workspace to run scans.",
            )

        uid = parse_uuid(user_id, "user id")

        if data.type in ("Web Application", "ISO") and not is_valid_url(data.target):
            raise HTTPException(status_code=400, detail=f"Invalid target URL: {data.target}")

        if data.type in ("Network Scan", "Ping Only", "Host Discovery") and not is_valid_ip(
            data.target
        ):
            raise HTTPException(status_code=400, detail=f"Invalid target IP: {data.target}")

        user = await db.get(User, uid)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        new_scan = Scan(
            scan_name=data.scan_name,
            type=data.type,
            description=data.description,
            target=data.target,
            user_id=user.id,
        )
        db.add(new_scan)
        await db.commit()
        await db.refresh(new_scan)

        return {"message": f"Scan '{data.scan_name}' created.", "new_scan_id": str(new_scan.id)}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logging.error(f"Error in create_webscan: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{scan_id}", status_code=200)
async def soft_delete_webscan(scan_id: str, db: AsyncSession = Depends(get_db)):
    try:
        scan = await db.get(Scan, parse_uuid(scan_id, "scan id"))
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found.")
        if scan.is_deleted:
            scan.is_deleted = False
            scan.deleted_at = None
            action = "restored"
        else:
            scan.is_deleted = True
            scan.deleted_at = get_ist_time()
            action = "deleted"
        await db.commit()
        return {"message": f"Scan '{scan.scan_name}' has been {action}."}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logging.error(f"Error in soft_delete_webscan: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
