"""DFSecure v2 Phase 2 Break 1 — Compliance Tags table.

Revision ID: 20260312_0008_v2_phase2_break1_compliance_tags
Revises: 20260311_0007_v2_phase1_break4_leaver_governance
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260312_0008_v2_phase2_break1_compliance_tags"
down_revision = "20260311_0007_v2_phase1_break4_leaver_governance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── New table: dfsecure_compliance_tags ──
    op.create_table(
        "dfsecure_compliance_tags",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("framework", sa.String(50), nullable=False, comment="SOX, ITGC, GDPR, HIPAA, ISO27001, CUSTOM"),
        sa.Column("control_id", sa.String(100), nullable=False, comment="e.g. SOX-AC-01, ITGC-AC-02"),
        sa.Column("control_name", sa.String(300), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("resource_type", sa.String(50), nullable=True, comment="sod_rule, role_catalog, mitigating_control, access_review, entity_role_requirement"),
        sa.Column("resource_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # Indexes for common queries
    op.create_index(
        "ix_dfsecure_compliance_tags_framework",
        "dfsecure_compliance_tags",
        ["framework"],
    )
    op.create_index(
        "ix_dfsecure_compliance_tags_resource",
        "dfsecure_compliance_tags",
        ["resource_type", "resource_id"],
    )
    op.create_index(
        "ix_dfsecure_compliance_tags_control_id",
        "dfsecure_compliance_tags",
        ["control_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_dfsecure_compliance_tags_control_id", table_name="dfsecure_compliance_tags")
    op.drop_index("ix_dfsecure_compliance_tags_resource", table_name="dfsecure_compliance_tags")
    op.drop_index("ix_dfsecure_compliance_tags_framework", table_name="dfsecure_compliance_tags")
    op.drop_table("dfsecure_compliance_tags")
