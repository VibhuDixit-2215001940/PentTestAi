import json
import logging
import os
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import config
from models import Base, TypeScan

engine = create_async_engine(config.DATABASE_URL, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    if not config.DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logging.info("Database connected successfully (Supabase/Postgres)!")
    await seed_type_scans()


async def seed_type_scans(json_path: str = "data.json"):
    base = getattr(sys, "_MEIPASS", os.getcwd())
    path = Path(os.path.join(base, json_path))
    if not path.exists():
        logging.warning(f"File not found: {json_path}")
        return

    with path.open("r", encoding="utf-8") as f:
        scan_data = json.load(f)

    async with AsyncSessionLocal() as session:
        for entry in scan_data:
            result = await session.execute(
                select(TypeScan).where(TypeScan.name == entry["name"])
            )
            existing = result.scalar_one_or_none()
            type_value = entry["type"]
            if hasattr(type_value, "value"):
                type_value = type_value.value
            type_str = type_value if isinstance(type_value, str) else str(type_value)

            if not existing:
                session.add(
                    TypeScan(
                        name=entry["name"],
                        description=entry["description"],
                        type=type_str,
                        image=entry["image"],
                        coming_soon=entry.get("coming_soon", False),
                        premium_feat=entry.get("premium_feat", False),
                    )
                )
                logging.info(f"Inserted type scan: {entry['name']}")
            else:
                existing.description = entry["description"]
                existing.type = type_str
                existing.image = entry["image"]
                existing.coming_soon = entry.get("coming_soon", False)
                existing.premium_feat = entry.get("premium_feat", False)
                logging.info(f"Updated type scan: {entry['name']}")
        await session.commit()
