"""
DFSecure — Segregation of Duties (SoD) Models
Rules defining conflicting role pairs and violations found during scans.
"""
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureSoDRule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_sod_rules"
    __table_args__ = (
        UniqueConstraint("role_code_a", "role_code_b", name="uq_sod_rule_pair"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    role_code_a: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    role_code_b: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="HIGH")
    category: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_seeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DFSecureSoDViolation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_sod_violations"

    scan_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    fusion_user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    sod_rule_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    role_code_a: Mapped[str] = mapped_column(String(200), nullable=False)
    role_code_b: Mapped[str] = mapped_column(String(200), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="OPEN")
    acknowledged_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    mitigation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # v2 Phase 1 — Remediation Workflow
    remediation_action: Mapped[str | None] = mapped_column(String(50), nullable=True)
    remediation_status: Mapped[str] = mapped_column(String(50), nullable=False, default="OPEN")
    remediation_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    remediation_assigned_to: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    remediation_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    mitigating_control_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    risk_acceptance_justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_accepted_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)

    # v2 Phase 1 — Governance Bridge
    governance_issue_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    governance_issue_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
