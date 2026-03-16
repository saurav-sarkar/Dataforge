"""DFSecure v2 Phase 3 Break 3 — Elevated/Firefighter Access Sessions.

Creates dfsecure_elevated_access_sessions table for tracking
temporary privileged access grants with auto-expiry.

Revision ID: 20260312_0012_v2_phase3_break3_elevated_access
Revises: 20260312_0011_v2_phase3_break2_auto_deprovision
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

revision = "20260312_0012_v2_phase3_break3_elevated_access"
down_revision = "20260312_0011_v2_phase3_break2_auto_deprovision"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dfsecure_elevated_access_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("connection_id", sa.String(36), sa.ForeignKey("dfsecure_connections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("fusion_user_id", sa.String(36), sa.ForeignKey("dfsecure_fusion_users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("role_codes", ARRAY(sa.Text), nullable=False),
        sa.Column("justification", sa.Text, nullable=False),
        sa.Column("ticket_reference", sa.String(200), nullable=True),
        sa.Column("duration_hours", sa.Integer, nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="PENDING_APPROVAL"),
        sa.Column("requested_by", sa.String(36), nullable=False),
        sa.Column("approved_by", sa.String(36), nullable=True),
        sa.Column("approval_request_id", sa.String(36), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_reason", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=True),
    )

    op.create_index(
        "ix_dfsecure_elevated_sessions_status",
        "dfsecure_elevated_access_sessions",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_dfsecure_elevated_sessions_status")
    op.drop_table("dfsecure_elevated_access_sessions")
