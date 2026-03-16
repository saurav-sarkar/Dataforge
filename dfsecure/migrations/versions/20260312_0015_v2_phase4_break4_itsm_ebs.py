"""
v2 Phase 4 Break 4 — External ITSM Connectors + EBS Import.

Creates:
  - dfsecure_itsm_integrations table
  - dfsecure_ebs_role_mappings table
  - itsm_ticket_id, itsm_ticket_url columns on dfsecure_approval_requests
"""

from alembic import op
import sqlalchemy as sa

revision = "20260312_0015_v2_phase4_break4_itsm_ebs"
down_revision = "20260312_0014_v2_phase4_break3_webhooks"
branch_labels = None
depends_on = None


def upgrade():
    # ITSM Integrations
    op.create_table(
        "dfsecure_itsm_integrations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), sa.ForeignKey("dfsecure_connections.id"), nullable=False),
        sa.Column("itsm_type", sa.String(20), nullable=False),  # SERVICENOW, JIRA, AZURE_DEVOPS
        sa.Column("base_url", sa.String(500), nullable=False),
        sa.Column("api_key_encrypted", sa.String(500), nullable=True),
        sa.Column("project_key", sa.String(100), nullable=True),
        sa.Column("create_ticket_on_approval", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("sync_ticket_status", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # EBS Role Mappings
    op.create_table(
        "dfsecure_ebs_role_mappings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ebs_responsibility_name", sa.String(400), nullable=False),
        sa.Column("ebs_responsibility_key", sa.String(200), nullable=True),
        sa.Column("fusion_role_code", sa.String(200), nullable=True),
        sa.Column("mapping_status", sa.String(30), nullable=False, server_default="UNMAPPED"),  # MAPPED, UNMAPPED, AI_SUGGESTED, CONFIRMED
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_ebs_role_mappings_responsibility_key", "dfsecure_ebs_role_mappings", ["ebs_responsibility_key"])

    # ITSM ticket columns on approval_requests
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("itsm_ticket_id", sa.String(100), nullable=True),
    )
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("itsm_ticket_url", sa.String(500), nullable=True),
    )


def downgrade():
    op.drop_column("dfsecure_approval_requests", "itsm_ticket_url")
    op.drop_column("dfsecure_approval_requests", "itsm_ticket_id")
    op.drop_index("ix_ebs_role_mappings_responsibility_key", "dfsecure_ebs_role_mappings")
    op.drop_table("dfsecure_ebs_role_mappings")
    op.drop_table("dfsecure_itsm_integrations")
