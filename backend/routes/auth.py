from fastapi import APIRouter, HTTPException, Depends
import traceback
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User, UserCreate, UserLogin
from utils import hash_password, verify_password, create_access_token, get_password_validation_error
from config import config
from database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])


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


@router.post("/signin", status_code=200)
async def signin(user: UserLogin, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(User).where(User.email == user.email))
        db_user = result.scalar_one_or_none()
        if not db_user or not verify_password(user.password, db_user.hashed_password):
            raise HTTPException(status_code=400, detail="Invalid email or password")

        token_data = {
            "sub": str(db_user.id),
            "email": db_user.email,
            "name": db_user.name,
            "premium_key": config.PREMIUM_KEY,
        }
        access_token = create_access_token(data=token_data)
        return {"access_token": access_token, "message": "Logged in successfully!"}

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
