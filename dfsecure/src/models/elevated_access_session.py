"""
DFSecure — Elevated Access Session Model
Tracks temporary privileged access grants (firefighter access).
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureElevatedAccessSession(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_elevated_access_sessions"

    connection_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    fusion_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    role_codes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    ticket_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING_APPROVAL")
    requested_by: Mapped[str] = mapped_column(String(36), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    approval_request_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_reason: Mapped[str | None] = mapped_column(String(50), nullable=True)
