"""
DFSecure — Mitigating Controls Model
Compensating controls that can be applied to SoD violations.
"""
from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureMitigatingControl(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_mitigating_controls"

    name: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    control_type: Mapped[str] = mapped_column(String(50), nullable=False, default="DETECTIVE")
    frequency: Mapped[str] = mapped_column(String(50), nullable=False, default="MONTHLY")
    owner_user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    sox_control_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
