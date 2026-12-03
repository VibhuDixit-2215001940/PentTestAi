import secrets
import uuid
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time


class ActivationPass(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "activation_passes"

    code: Mapped[str] = mapped_column(
        String, default=lambda: secrets.token_hex(4), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    ip_address: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: get_ist_time() + timedelta(hours=24),
        nullable=False,
    )
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="activation_passes")
