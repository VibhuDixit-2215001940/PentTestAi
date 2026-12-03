from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models import Scan, ScanResult
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/filter")
async def dashboard_filter(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")

        async def count_scans(extra=None):
            stmt = select(func.count()).select_from(Scan).where(
                Scan.user_id == uid, Scan.is_deleted == False
            )
            if extra is not None:
                stmt = stmt.where(extra)
            return (await db.execute(stmt)).scalar() or 0

        total_scans = await count_scans()
        network_scans = await count_scans(Scan.type == "Network Scan")
        web_scans = await count_scans(Scan.type == "Web Application")
        endpoint_scans = await count_scans(Scan.type == "Endpoint Scan")

        latest = await db.execute(
            select(Scan)
            .where(Scan.user_id == uid, Scan.is_deleted == False)
            .order_by(Scan.created_at.desc())
            .limit(1)
        )
        latest_scan = latest.scalar_one_or_none()

        severity_total = 0
        if latest_scan and latest_scan.type == "Web Application":
            res = await db.execute(
                select(ScanResult).where(ScanResult.scan_id == latest_scan.id).limit(1)
            )
            scan_result = res.scalar_one_or_none()
            if scan_result and scan_result.vulnerabilities:
                vulns = scan_result.vulnerabilities
                if isinstance(vulns, list):
                    severity_total = len(vulns)

        return {
            "total_scans": total_scans,
            "network_scans": network_scans,
            "web_scans": web_scans,
            "endpoint_scans": endpoint_scans,
            "severity_counts": severity_total,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@router.get("/BarChart")
async def bar_chart(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(
            select(Scan).where(
                Scan.user_id == uid,
                Scan.is_deleted == False,
                Scan.type == "Web Application",
            )
        )
        scans = result.scalars().all()
        if not scans:
            return {"message": "No Web Application scans found for this user", "data": []}

        response_data = []
        count = 1
        for scan in scans:
            results = await db.execute(select(ScanResult).where(ScanResult.scan_id == scan.id))
            for scan_result in results.scalars().all():
                vulnerabilities = scan_result.vulnerabilities or []
                if not isinstance(vulnerabilities, list):
                    vulnerabilities = []

                severity_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
                for vuln in vulnerabilities:
                    if isinstance(vuln, dict):
                        severity = str(vuln.get("severity", "")).capitalize()
                        if severity in severity_counts:
                            severity_counts[severity] += 1

                response_data.append(
                    {
                        "id": count,
                        "name": scan.scan_name,
                        "schedule": "On Demand",
                        "status": "Completed" if scan_result.is_completed else "Pending",
                        "severityCritical": severity_counts["Critical"],
                        "severityHigh": severity_counts["High"],
                        "severityMedium": severity_counts["Medium"],
                        "severityLow": severity_counts["Low"],
                    }
                )
                count += 1

        return {"message": "Web Application scans fetched successfully", "data": response_data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
