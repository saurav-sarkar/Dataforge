"""v2 Phase 1 Break 4: JML Leaver lifecycle columns + Governance Bridge columns

- Add lifecycle_status, leaver_detected_at, roles_revocation_mode to dfsecure_fusion_users
- Add governance_issue_id, governance_issue_number to dfsecure_approval_requests
- Add governance_issue_id, governance_issue_number to dfsecure_sod_violations
- Add governance_issue_id, governance_issue_number to dfsecure_monitoring_events
- Add leaver_revocation_mode, create_governance_issues to dfsecure_connections

Revision ID: 20260311_0007_v2_phase1_break4_leaver_governance
Revises: 20260311_0006_v2_phase1_break3_remediation_monitoring
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260311_0007_v2_phase1_break4_leaver_governance"
down_revision = "20260311_0006_v2_phase1_break3_remediation_monitoring"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── dfsecure_fusion_users: JML Leaver lifecycle ──────────────
    op.add_column("dfsecure_fusion_users", sa.Column("lifecycle_status", sa.String(50), nullable=False, server_default="ACTIVE"))
    op.add_column("dfsecure_fusion_users", sa.Column("leaver_detected_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("dfsecure_fusion_users", sa.Column("roles_revocation_mode", sa.String(20), nullable=True))
    op.create_index("ix_dfsecure_fusion_users_lifecycle_status", "dfsecure_fusion_users", ["lifecycle_status"])

    # ── dfsecure_approval_requests: Governance Bridge ────────────
    op.add_column("dfsecure_approval_requests", sa.Column("governance_issue_id", postgresql.UUID(as_uuid=False), nullable=True))
    op.add_column("dfsecure_approval_requests", sa.Column("governance_issue_number", sa.String(20), nullable=True))
    op.create_index("ix_dfsecure_approval_requests_gov_issue", "dfsecure_approval_requests", ["governance_issue_id"])

    # ── dfsecure_sod_violations: Governance Bridge ───────────────
    op.add_column("dfsecure_sod_violations", sa.Column("governance_issue_id", postgresql.UUID(as_uuid=False), nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("governance_issue_number", sa.String(20), nullable=True))
    op.create_index("ix_dfsecure_sod_violations_gov_issue", "dfsecure_sod_violations", ["governance_issue_id"])

    # ── dfsecure_monitoring_events: Governance Bridge ────────────
    op.add_column("dfsecure_monitoring_events", sa.Column("governance_issue_id", postgresql.UUID(as_uuid=False), nullable=True))
    op.add_column("dfsecure_monitoring_events", sa.Column("governance_issue_number", sa.String(20), nullable=True))
    op.create_index("ix_dfsecure_monitoring_events_gov_issue", "dfsecure_monitoring_events", ["governance_issue_id"])

    # ── dfsecure_connections: Leaver + Governance config ─────────
    op.add_column("dfsecure_connections", sa.Column("leaver_revocation_mode", sa.String(20), nullable=False, server_default="MANUAL_REVIEW"))
    op.add_column("dfsecure_connections", sa.Column("create_governance_issues", sa.Boolean(), nullable=False, server_default="true"))


def downgrade() -> None:
    op.drop_column("dfsecure_connections", "create_governance_issues")
    op.drop_column("dfsecure_connections", "leaver_revocation_mode")

    op.drop_index("ix_dfsecure_monitoring_events_gov_issue", table_name="dfsecure_monitoring_events")
    op.drop_column("dfsecure_monitoring_events", "governance_issue_number")
    op.drop_column("dfsecure_monitoring_events", "governance_issue_id")

    op.drop_index("ix_dfsecure_sod_violations_gov_issue", table_name="dfsecure_sod_violations")
    op.drop_column("dfsecure_sod_violations", "governance_issue_number")
    op.drop_column("dfsecure_sod_violations", "governance_issue_id")

    op.drop_index("ix_dfsecure_approval_requests_gov_issue", table_name="dfsecure_approval_requests")
    op.drop_column("dfsecure_approval_requests", "governance_issue_number")
    op.drop_column("dfsecure_approval_requests", "governance_issue_id")

    op.drop_index("ix_dfsecure_fusion_users_lifecycle_status", table_name="dfsecure_fusion_users")
    op.drop_column("dfsecure_fusion_users", "roles_revocation_mode")
    op.drop_column("dfsecure_fusion_users", "leaver_detected_at")
    op.drop_column("dfsecure_fusion_users", "lifecycle_status")
