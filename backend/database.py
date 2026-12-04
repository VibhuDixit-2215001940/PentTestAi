import json
import logging
import os
import sys
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from config import config
from models import Base, TypeScan


def _async_database_url(url: str) -> str:
    if not url:
        return url
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://") :]
    return url


# Prefer DIRECT_URL (bypasses Supabase PgBouncer) when available.
_raw_url = os.getenv("DIRECT_URL") or config.DATABASE_URL
DATABASE_URL = _async_database_url(_raw_url)

# PgBouncer (transaction/statement mode) cannot keep prepared statements across
# checkouts. Zero caches + unique names keep the pooler URL usable when
# DIRECT_URL is unset. Disable pool_pre_ping — asyncpg's ping path also uses
# prepared statements and is a common source of InvalidSQLStatementNameError.
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=False,
    poolclass=NullPool,
    connect_args={
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4().hex}__",
    },
)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    if not DATABASE_URL:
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
