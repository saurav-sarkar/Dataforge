"""
DFSecure — Role Assignment Model
Tracks role assignments made through DFSecure.
"""
from datetime import date, datetime

from sqlalchemy import BigInteger, Boolean, Date, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureRoleAssignment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_role_assignments"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    fusion_user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    role_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    role_code: Mapped[str] = mapped_column(String(200), nullable=False)
    assignment_status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    assigned_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    oracle_assignment_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_api_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # v2 Phase 1 — Time-Bound Role Assignments
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expiry_action: Mapped[str | None] = mapped_column(String(20), nullable=True, default="REMOVE")
    expiry_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expired_by_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # v2 Phase 2 — Dormant Role Detection
    is_dormant: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dormant_since: Mapped[date | None] = mapped_column(Date, nullable=True)
