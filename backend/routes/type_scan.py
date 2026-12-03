from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from collections import defaultdict

from models import TypeScan, TypeScanCreate
from database import get_db

router = APIRouter(prefix="/typescan", tags=["TypeScan"])


@router.get("/", status_code=200)
async def get_all_typescans(db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(TypeScan))
        typescans = result.scalars().all()
        types = list({scan.type for scan in typescans})

        type_scan_data = defaultdict(list)
        for type_scan in typescans:
            type_scan_data[type_scan.type].append(
                {
                    "title": type_scan.name,
                    "description": type_scan.description,
                    "icon": type_scan.image,
                    "coming_soon": type_scan.coming_soon,
                    "premium_feat": type_scan.premium_feat,
                }
            )

        return {"typescans": type_scan_data, "types": types}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", status_code=201)
async def create_typescan(data: TypeScanCreate, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(TypeScan).where(TypeScan.name == data.name))
        if result.scalar_one_or_none():
            raise HTTPException(status_code=409, detail=f"TypeScan '{data.name}' already exists!")

        type_value = data.type.value if hasattr(data.type, "value") else data.type
        db.add(
            TypeScan(
                name=data.name,
                description=data.description,
                type=type_value,
                image=data.image,
                coming_soon=data.coming_soon,
                premium_feat=data.premium_feat,
            )
        )
        await db.commit()
        return {"message": f"TypeScan: {data.name} created!"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{typescan_name}", status_code=200)
async def delete_typescan(typescan_name: str, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(TypeScan).where(TypeScan.name == typescan_name))
        typescan = result.scalar_one_or_none()
        if not typescan:
            raise HTTPException(status_code=404, detail=f"TypeScan '{typescan_name}' not found!")

        await db.delete(typescan)
        await db.commit()
        return {"message": f"TypeScan: {typescan.name} deleted!"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
