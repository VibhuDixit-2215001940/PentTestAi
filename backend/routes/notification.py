from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from models.notification import Notification
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/")
async def get_user_notifications(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(
            select(Notification)
            .where(Notification.user_id == uid)
            .order_by(desc(Notification.date))
        )
        notifications = result.scalars().all()

        formatted = [
            {
                "id": str(n.id),
                "message": n.message,
                "acknowledged": n.acknowledged,
                "date": n.date.strftime("%m/%d/%Y, %I:%M:%S %p") if n.date else None,
            }
            for n in notifications
        ]
        return {"notifications": formatted}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/acknowledge/{notification_id}")
async def acknowledge_notification(
    notification_id: str, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        notification = await db.get(Notification, parse_uuid(notification_id, "notification id"))
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")

        if str(notification.user_id) != user_id:
            raise HTTPException(
                status_code=403, detail="You don't have permission to modify this notification."
            )

        notification.acknowledged = True
        await db.commit()
        return {"message": "Notification marked as acknowledged."}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/latest")
async def get_latest_notifications(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        uid = parse_uuid(user_id, "user id")
        result = await db.execute(
            select(Notification)
            .where(Notification.user_id == uid)
            .order_by(desc(Notification.date))
            .limit(4)
        )
        notifications = result.scalars().all()

        formatted = [
            {
                "id": str(n.id),
                "message": n.message,
                "acknowledged": n.acknowledged,
                "date": n.date.strftime("%m/%d/%Y, %I:%M:%S %p") if n.date else None,
            }
            for n in notifications
        ]
        return {"latest_notifications": formatted}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
