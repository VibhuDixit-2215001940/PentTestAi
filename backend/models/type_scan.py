from enum import Enum

from pydantic import BaseModel
from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, UUIDPrimaryKeyMixin


class TypeScanType(str, Enum):
    DISCOVERY = "Discovery"
    VULNERABILITIES = "Vulnerabilities"
    COMPLIANCE = "Compliance"


class TypeScan(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "type_scans"

    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)
    image: Mapped[str] = mapped_column(String, nullable=False)
    coming_soon: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    premium_feat: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TypeScanCreate(BaseModel):
    name: str
    description: str
    type: TypeScanType
    image: str
    coming_soon: bool = False
    premium_feat: bool = False
