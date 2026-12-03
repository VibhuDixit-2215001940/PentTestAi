import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time


class Scan(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "scans"

    scan_name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    target: Mapped[str] = mapped_column(String, default="", nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )

    user = relationship("User", back_populates="scans")
    results = relationship("ScanResult", back_populates="scan")
    tasks = relationship("ScanTask", back_populates="scan")


class ScanTask(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "scan_tasks"

    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    target: Mapped[str] = mapped_column(String, default="", nullable=False)
    scan_type: Mapped[str] = mapped_column(String, nullable=False)
    profile: Mapped[str] = mapped_column(String, default="fast", nullable=False)
    status: Mapped[str] = mapped_column(String, default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    agent = relationship("Agent", back_populates="tasks")
    scan = relationship("Scan", back_populates="tasks")


class ScanCreate(BaseModel):
    scan_name: str
    description: str
    target: str = ""
    type: str
