"""
DFSecure — Approval Stage Models
Configurable multi-stage approval routing per Railguard policy.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureApprovalStage(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_approval_stages"

    policy_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfsecure_railguard_policies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_name: Mapped[str] = mapped_column(String(100), nullable=False)
    approver_user_ids: Mapped[list[str]] = mapped_column(
        ARRAY(UUID(as_uuid=False)), nullable=False
    )
    approval_mode: Mapped[str] = mapped_column(
        String(10), nullable=False, default="ANY_ONE"
    )
    auto_approve_after_hours: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )


class DFSecureApprovalStageDecision(Base, UUIDMixin):
    __tablename__ = "dfsecure_approval_stage_decisions"

    request_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfsecure_approval_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfsecure_approval_stages.id", ondelete="SET NULL"),
        nullable=True,
    )
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_name: Mapped[str] = mapped_column(String(100), nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    decided_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
