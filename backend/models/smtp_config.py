import uuid
from typing import Optional
from enum import Enum

from pydantic import BaseModel, EmailStr, conint
from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDPrimaryKeyMixin


class EncryptionType(str, Enum):
    NONE = "No Encryption"
    SSL = "SSL"
    TLS = "TLS"
    STARTTLS = "Start TLS"


class AuthMethod(str, Enum):
    LOGIN = "Login"
    NONE = "None"


class SMTPConfig(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "smtp_configs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    host: Mapped[str] = mapped_column(String, nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    sender: Mapped[str] = mapped_column(String, nullable=False)
    encryption: Mapped[str] = mapped_column(String, nullable=False)
    auth_method: Mapped[str] = mapped_column(String, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    password: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    user = relationship("User", back_populates="smtp_configs")


class SMTPFilter(BaseModel):
    host: str
    port: conint(gt=0)
    sender: EmailStr
    encryption: EncryptionType
    auth_method: AuthMethod
    username: Optional[str] = None
    password: Optional[str] = None
