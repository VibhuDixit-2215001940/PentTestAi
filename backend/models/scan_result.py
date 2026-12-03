import uuid
from datetime import datetime
from typing import Optional, Any
from enum import Enum

from pydantic import BaseModel, Field
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time

# re-export for older imports
__all__ = ["SeverityLevel", "ScanResult", "ScanResultCreate", "get_ist_time"]


class SeverityLevel(str, Enum):
    INFO = "Info"
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class ScanResult(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "scan_results"

    scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    reference_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )
    source: Mapped[str] = mapped_column(String, default="web", nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_failed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_error: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    elapsed: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    report_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    vulnerabilities: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)

    scan = relationship("Scan", back_populates="results")


class ScanResultCreate(BaseModel):
    scan_id: str
