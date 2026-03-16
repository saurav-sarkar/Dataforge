"""DFSecure v2 Phase 3 Break 2 — Automated de-provisioning.

Adds leaver_grace_period_days to connections for configurable grace period.
Adds mover_detected_at to fusion_users for mover detection.

Revision ID: 20260312_0011_v2_phase3_break2_auto_deprovision
Revises: 20260312_0010_v2_phase2_break3_approval_stages
"""
from alembic import op
import sqlalchemy as sa

revision = "20260312_0011_v2_phase3_break2_auto_deprovision"
down_revision = "20260312_0010_v2_phase2_break3_approval_stages"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Grace period (days) before auto-revoking leaver roles (0 = immediate)
    op.add_column(
        "dfsecure_connections",
        sa.Column("leaver_grace_period_days", sa.Integer, nullable=False, server_default="0"),
    )

    # Mover detection: when a user's roles change externally
    op.add_column(
        "dfsecure_fusion_users",
        sa.Column("mover_detected_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("dfsecure_fusion_users", "mover_detected_at")
    op.drop_column("dfsecure_connections", "leaver_grace_period_days")
