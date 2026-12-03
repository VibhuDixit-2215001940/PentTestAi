from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from models import User, UserResponse, UserUpdate, UpdatePasswordRequest
from utils import hash_password, verify_password, get_password_validation_error
from utils.ids import parse_uuid
from database import get_db

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("/", response_model=UserResponse, status_code=200)
async def get_profile(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        user = await db.get(User, parse_uuid(user_id, "user id"))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return UserResponse(name=user.name, email=user.email)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", status_code=200)
async def update_profile(data: UserUpdate, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        user = await db.get(User, parse_uuid(user_id, "user id"))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        user.name = data.name
        user.email = data.email
        await db.commit()
        return {"message": "Profile updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/update-password", status_code=200)
async def update_password(
    data: UpdatePasswordRequest, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        user_payload = getattr(request.state, "user", None)
        user_id = user_payload.get("sub") if user_payload else None
        if not user_id:
            raise HTTPException(status_code=401, detail="Unauthorized")

        user = await db.get(User, parse_uuid(user_id, "user id"))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if not verify_password(data.current_password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect!")

        validation_error = get_password_validation_error(data.new_password)
        if validation_error:
            raise HTTPException(status_code=400, detail=validation_error)

        user.hashed_password = hash_password(data.new_password)
        await db.commit()
        return {"message": "Password updated successfully!"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
