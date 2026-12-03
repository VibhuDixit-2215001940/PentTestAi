from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from models import SMTPConfig, AuthMethod, User, SMTPFilter
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/smtp", tags=["SMTP"])


@router.get("/", response_model=Optional[SMTPFilter], status_code=200)
async def get_smtp_settings(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(select(SMTPConfig).where(SMTPConfig.user_id == uid))
        smtp = result.scalar_one_or_none()
        if not smtp:
            return None

        return SMTPFilter(
            host=smtp.host,
            port=smtp.port,
            sender=smtp.sender,
            encryption=smtp.encryption,
            auth_method=smtp.auth_method,
            username=smtp.username,
            password=smtp.password,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", status_code=201)
async def update_smtp_settings(
    data: SMTPFilter, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        user = await db.get(User, parse_uuid(user_id, "user id"))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if data.auth_method == AuthMethod.LOGIN and (not data.username or not data.password):
            raise HTTPException(
                status_code=400,
                detail="Username and password are required for Login authentication method.",
            )

        result = await db.execute(select(SMTPConfig).where(SMTPConfig.user_id == user.id))
        existing_smtp = result.scalar_one_or_none()

        enc = data.encryption.value if hasattr(data.encryption, "value") else data.encryption
        auth = data.auth_method.value if hasattr(data.auth_method, "value") else data.auth_method

        if existing_smtp:
            existing_smtp.host = data.host
            existing_smtp.port = data.port
            existing_smtp.sender = data.sender
            existing_smtp.encryption = enc
            existing_smtp.auth_method = auth
            existing_smtp.username = data.username
            existing_smtp.password = data.password
        else:
            db.add(
                SMTPConfig(
                    user_id=user.id,
                    host=data.host,
                    port=data.port,
                    sender=str(data.sender),
                    encryption=enc,
                    auth_method=auth,
                    username=data.username,
                    password=data.password,
                )
            )

        await db.commit()
        return {"message": "SMTP settings updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
