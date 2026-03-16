"""v2 Phase 1 Break 3 — SoD Remediation + Continuous Monitoring

Add remediation columns to sod_violations, create mitigating_controls table,
create monitoring_events table, add monitoring columns to connections.

Revision ID: 20260311_0006_v2_phase1_break3_remediation_monitoring
Revises: 20260311_0005_v2_phase1_break2_notifications
Create Date: 2026-03-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "20260311_0006_v2_phase1_break3_remediation_monitoring"
down_revision = "20260311_0005_v2_phase1_break2_notifications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Remediation columns on dfsecure_sod_violations ──────────────
    op.add_column("dfsecure_sod_violations", sa.Column("remediation_action", sa.String(50), nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("remediation_status", sa.String(50), nullable=False, server_default="OPEN"))
    op.add_column("dfsecure_sod_violations", sa.Column("remediation_deadline", sa.Date, nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("remediation_assigned_to", UUID(as_uuid=False), nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("remediation_completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("mitigating_control_id", UUID(as_uuid=False), nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("risk_acceptance_justification", sa.Text, nullable=True))
    op.add_column("dfsecure_sod_violations", sa.Column("risk_accepted_by", UUID(as_uuid=False), nullable=True))

    op.create_index("ix_dfsecure_sod_violations_remediation_status", "dfsecure_sod_violations", ["remediation_status"])

    # ── dfsecure_mitigating_controls ────────────────────────────────
    op.create_table(
        "dfsecure_mitigating_controls",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("control_type", sa.String(50), nullable=False, server_default="DETECTIVE"),
        sa.Column("frequency", sa.String(50), nullable=False, server_default="MONTHLY"),
        sa.Column("owner_user_id", UUID(as_uuid=False), nullable=True),
        sa.Column("sox_control_id", sa.String(100), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── dfsecure_monitoring_events ──────────────────────────────────
    op.create_table(
        "dfsecure_monitoring_events",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("connection_id", UUID(as_uuid=False), nullable=False, index=True),
        sa.Column("event_type", sa.String(50), nullable=False, index=True),
        sa.Column("fusion_user_id", UUID(as_uuid=False), nullable=True, index=True),
        sa.Column("username", sa.String(200), nullable=False),
        sa.Column("detail", JSONB, nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("is_authorized", sa.Boolean, nullable=True),
        sa.Column("acknowledged_by", UUID(as_uuid=False), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # Partial index: unacknowledged events
    op.create_index(
        "ix_dfsecure_monitoring_events_unacked",
        "dfsecure_monitoring_events",
        ["connection_id", "created_at"],
        postgresql_where=sa.text("acknowledged_by IS NULL"),
    )

    # ── Monitoring columns on dfsecure_connections ──────────────────
    op.add_column("dfsecure_connections", sa.Column("monitoring_enabled", sa.Boolean, nullable=False, server_default=sa.text("false")))
    op.add_column("dfsecure_connections", sa.Column("monitoring_interval_minutes", sa.Integer, nullable=False, server_default=sa.text("30")))
    op.add_column("dfsecure_connections", sa.Column("last_monitored_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("dfsecure_connections", "last_monitored_at")
    op.drop_column("dfsecure_connections", "monitoring_interval_minutes")
    op.drop_column("dfsecure_connections", "monitoring_enabled")

    op.drop_index("ix_dfsecure_monitoring_events_unacked", table_name="dfsecure_monitoring_events")
    op.drop_table("dfsecure_monitoring_events")
    op.drop_table("dfsecure_mitigating_controls")

    op.drop_index("ix_dfsecure_sod_violations_remediation_status", table_name="dfsecure_sod_violations")
    op.drop_column("dfsecure_sod_violations", "risk_accepted_by")
    op.drop_column("dfsecure_sod_violations", "risk_acceptance_justification")
    op.drop_column("dfsecure_sod_violations", "mitigating_control_id")
    op.drop_column("dfsecure_sod_violations", "remediation_completed_at")
    op.drop_column("dfsecure_sod_violations", "remediation_assigned_to")
    op.drop_column("dfsecure_sod_violations", "remediation_deadline")
    op.drop_column("dfsecure_sod_violations", "remediation_status")
    op.drop_column("dfsecure_sod_violations", "remediation_action")
