import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import String, Text, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, UUIDPrimaryKeyMixin, get_ist_time

ALLOWED_SERVICES = {
    "Web Application VAPT",
    "Network Security Assessment",
    "Endpoint Security Assessment",
    "API Security Testing",
    "Security Consultation",
    "Other",
}


class ContactEnquiry(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "contact_enquiries"

    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    service: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reference_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    source_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    admin_email_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    customer_email_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=get_ist_time, nullable=False)


class ContactSubmitRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    service: str = Field(..., min_length=2, max_length=120)
    phone: Optional[str] = Field(None, max_length=40)
    message: str = Field(..., min_length=10, max_length=5000)
    # Honeypot — must stay empty. Avoid names like "website"/"email" (browser autofill).
    hp_trap: Optional[str] = Field(default="", max_length=200)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = " ".join((v or "").split())
        if len(cleaned) < 2:
            raise ValueError("Full name is required")
        if any(ch in cleaned for ch in ("\n", "\r", "\0")):
            raise ValueError("Invalid characters in name")
        return cleaned

    @field_validator("service")
    @classmethod
    def validate_service(cls, v: str) -> str:
        service = (v or "").strip()
        if service not in ALLOWED_SERVICES:
            raise ValueError("Please select a valid service")
        return service

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        phone = v.strip()
        if not phone:
            return None
        import re

        if not re.fullmatch(r"\+?[0-9][0-9\-\s()]{6,18}", phone):
            raise ValueError("Enter a valid phone number")
        return phone

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if len(cleaned) < 10:
            raise ValueError("Please provide more detail in your message")
        if len(cleaned) > 5000:
            raise ValueError("Message is too long")
        return cleaned


class ContactSubmitResponse(BaseModel):
    success: bool
    message: str
    enquiry_id: Optional[str] = None
    reference: Optional[str] = None
    admin_notified: bool = False
    customer_notified: bool = False
