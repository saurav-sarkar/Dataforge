"""
DFSecure v2 Phase 1 Break 1 — Time-Bound Role Assignments + Pre-Provisioning SoD Check

Adds:
- expires_at, expiry_action, expiry_notified_at, expired_by_system to dfsecure_role_assignments
- sod_enforcement_mode to dfsecure_railguard_policies
- sod_conflicts, sod_override_justification to dfsecure_approval_requests

Revision ID: 20260311_0004_v2_phase1_break1_time_bound_sod_precheck
Revises: 20260311_0003_phase7_composite_indexes
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision = "20260311_0004_v2_phase1_break1_time_bound_sod_precheck"
down_revision = "20260311_0003_phase7_composite_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Time-Bound Role Assignments ──────────────────────
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("expiry_action", sa.String(20), nullable=True, server_default="REMOVE"),
    )
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("expiry_notified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("expired_by_system", sa.Boolean(), nullable=False, server_default="false"),
    )
    # Index for the expiry sweep Celery task
    op.create_index(
        "ix_dfsecure_role_assignments_expires_at",
        "dfsecure_role_assignments",
        ["expires_at"],
        postgresql_where=sa.text("expires_at IS NOT NULL AND assignment_status = 'ASSIGNED'"),
    )

    # ── Pre-Provisioning SoD Check ───────────────────────
    op.add_column(
        "dfsecure_railguard_policies",
        sa.Column("sod_enforcement_mode", sa.String(20), nullable=False, server_default="WARN"),
    )
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("sod_conflicts", JSONB, nullable=True),
    )
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("sod_override_justification", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("dfsecure_approval_requests", "sod_override_justification")
    op.drop_column("dfsecure_approval_requests", "sod_conflicts")
    op.drop_column("dfsecure_railguard_policies", "sod_enforcement_mode")
    op.drop_index(
        "ix_dfsecure_role_assignments_expires_at",
        table_name="dfsecure_role_assignments",
    )
    op.drop_column("dfsecure_role_assignments", "expired_by_system")
    op.drop_column("dfsecure_role_assignments", "expiry_notified_at")
    op.drop_column("dfsecure_role_assignments", "expiry_action")
    op.drop_column("dfsecure_role_assignments", "expires_at")
