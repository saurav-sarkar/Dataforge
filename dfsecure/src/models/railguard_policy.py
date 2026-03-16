"""
DFSecure — Railguard Policy Model
Configurable policy gates for high-risk operations.
"""
from sqlalchemy import Boolean, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureRailguardPolicy(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_railguard_policies"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    operation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    policy: Mapped[str] = mapped_column(String(30), nullable=False, default="REQUIRE_APPROVAL")
    approver_user_ids: Mapped[list[str] | None] = mapped_column(ARRAY(UUID(as_uuid=False)), nullable=True)
    notify_on_auto_approve: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    max_auto_approve_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # v2 Phase 1 — Pre-Provisioning SoD Check
    sod_enforcement_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="WARN")
