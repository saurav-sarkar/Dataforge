"""
DFSecure — Approval Request Model
Tracks railguarded operation requests and their approval status.
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureApprovalRequest(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_approval_requests"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    policy_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    request_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False, default="MEDIUM")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING_APPROVAL", index=True)
    requester_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    target_fusion_user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    target_summary: Mapped[str | None] = mapped_column(String(500), nullable=True)
    operation_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    oracle_rest_endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)
    oracle_rest_method: Mapped[str | None] = mapped_column(String(10), nullable=True)
    justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    approver_user_ids: Mapped[list[str] | None] = mapped_column(ARRAY(UUID(as_uuid=False)), nullable=True)
    approved_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    second_approver_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    second_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    execution_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # v2 Phase 2 — Multi-Stage Approval Routing
    current_stage: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_stages: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # v2 Phase 1 — Pre-Provisioning SoD Check
    sod_conflicts: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    sod_override_justification: Mapped[str | None] = mapped_column(Text, nullable=True)

    # v2 Phase 1 — Governance Bridge
    governance_issue_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    governance_issue_number: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # v2 Phase 4 — External ITSM
    itsm_ticket_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    itsm_ticket_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
