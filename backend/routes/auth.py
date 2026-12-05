from fastapi import APIRouter, HTTPException, Depends
import os
import traceback
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User, UserCreate, UserLogin
from utils import hash_password, verify_password, create_access_token, get_password_validation_error
from config import config
from database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])

DEMO_EMAIL = os.getenv("DEMO_EMAIL", "demo@pentestai.app")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "DemoAccess1!")
DEMO_NAME = os.getenv("DEMO_NAME", "Demo Visitor")


@router.post("/signup", status_code=201)
async def signup(user: UserCreate, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(User).where(User.email == user.email))
        existing_user = result.scalar_one_or_none()
        if existing_user:
            raise HTTPException(status_code=409, detail="Email already registered")

        password_error = get_password_validation_error(user.password)
        if password_error:
            raise HTTPException(status_code=400, detail=password_error)

        hashed_pw = hash_password(user.password)
        new_user = User(name=user.name, email=user.email, hashed_password=hashed_pw)
        db.add(new_user)
        await db.commit()
        return {"message": "User registered successfully!"}

    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"Invalid input data: {str(ve)}")
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def _token_for_user(db_user: User, *, premium_key: str | None = None) -> dict:
    token_data = {
        "sub": str(db_user.id),
        "email": db_user.email,
        "name": db_user.name,
        "premium_key": premium_key if premium_key is not None else config.PREMIUM_KEY,
    }
    return {
        "access_token": create_access_token(data=token_data),
        "message": "Logged in successfully!",
    }


@router.post("/signin", status_code=200)
async def signin(user: UserLogin, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(User).where(User.email == user.email))
        db_user = result.scalar_one_or_none()
        if not db_user or not verify_password(user.password, db_user.hashed_password):
            raise HTTPException(status_code=400, detail="Invalid email or password")

        # Demo account stays read-only even if signed in via email/password.
        premium = "demo" if db_user.email.lower() == DEMO_EMAIL.lower() else config.PREMIUM_KEY
        payload = _token_for_user(db_user, premium_key=premium)
        if premium == "demo":
            payload["message"] = "Demo access — browse only; scans stay locked."
        return payload

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/demo", status_code=200)
async def demo_signin(db: AsyncSession = Depends(get_db)):
    """
    One-click demo login. Creates the demo user if missing.
    JWT premium_key=demo → UI + API treat the session as read-only (no new scans).
    """
    try:
        result = await db.execute(select(User).where(User.email == DEMO_EMAIL))
        db_user = result.scalar_one_or_none()
        if not db_user:
            db_user = User(
                name=DEMO_NAME,
                email=DEMO_EMAIL,
                hashed_password=hash_password(DEMO_PASSWORD),
            )
            db.add(db_user)
            await db.commit()
            await db.refresh(db_user)

        payload = _token_for_user(db_user, premium_key="demo")
        payload["message"] = "Demo access — browse only; scans stay locked."
        return payload
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
