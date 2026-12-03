import uuid
from datetime import datetime

from pydantic import Field
from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time


class Agent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "agents"

    uuid_str: Mapped[str] = mapped_column(
        String, default=lambda: str(uuid.uuid4()), nullable=False
    )
    hostname: Mapped[str] = mapped_column(String, nullable=False)
    os: Mapped[str] = mapped_column(String, nullable=False)
    access_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String, default="offline", nullable=False)
    last_seen: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )
    version: Mapped[str] = mapped_column(String, default="1.1.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )

    user = relationship("User", back_populates="agents")
    tasks = relationship("ScanTask", back_populates="agent")
    logs = relationship("AgentLog", back_populates="agent")
