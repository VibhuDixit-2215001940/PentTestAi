import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time


class AgentLog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "agent_logs"

    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    log_message: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(String, default="INFO", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=get_ist_time, nullable=False
    )

    agent = relationship("Agent", back_populates="logs")
