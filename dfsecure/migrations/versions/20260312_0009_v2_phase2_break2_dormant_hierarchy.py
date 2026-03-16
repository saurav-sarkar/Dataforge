"""DFSecure v2 Phase 2 Break 2 — Dormant role detection columns.

Adds is_dormant + dormant_since to dfsecure_role_assignments for
dormant/unused role detection workflow.

Revision ID: 20260312_0009_v2_phase2_break2_dormant_hierarchy
Revises: 20260312_0008_v2_phase2_break1_compliance_tags
"""
from alembic import op
import sqlalchemy as sa

revision = "20260312_0009_v2_phase2_break2_dormant_hierarchy"
down_revision = "20260312_0008_v2_phase2_break1_compliance_tags"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add dormant detection columns to role_assignments
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("is_dormant", sa.Boolean, nullable=False, server_default="false"),
    )
    op.add_column(
        "dfsecure_role_assignments",
        sa.Column("dormant_since", sa.Date, nullable=True),
    )

    # Partial index for fast dormant queries
    op.create_index(
        "ix_dfsecure_role_assignments_dormant",
        "dfsecure_role_assignments",
        ["is_dormant"],
        postgresql_where=sa.text("is_dormant = true"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_dfsecure_role_assignments_dormant",
        table_name="dfsecure_role_assignments",
    )
    op.drop_column("dfsecure_role_assignments", "dormant_since")
    op.drop_column("dfsecure_role_assignments", "is_dormant")
