"""v2 Phase 1 Break 2 — Notification tables

Create dfsecure_notifications and dfsecure_notification_preferences tables
for in-app + email notification system.

Revision ID: 20260311_0005_v2_phase1_break2_notifications
Revises: 20260311_0004_v2_phase1_break1_time_bound_sod_precheck
Create Date: 2026-03-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "20260311_0005_v2_phase1_break2_notifications"
down_revision = "20260311_0004_v2_phase1_break1_time_bound_sod_precheck"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── dfsecure_notifications ──────────────────────────────────────
    op.create_table(
        "dfsecure_notifications",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=False), nullable=False, index=True),
        sa.Column("notification_type", sa.String(50), nullable=False, index=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=True),
        sa.Column("resource_id", UUID(as_uuid=False), nullable=True),
        sa.Column("is_read", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("email_sent", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("email_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    # Partial index: unread notifications per user (most common query)
    op.create_index(
        "ix_dfsecure_notifications_unread",
        "dfsecure_notifications",
        ["user_id", "created_at"],
        postgresql_where=sa.text("is_read = false"),
    )

    # Partial index: unsent emails for batch processor
    op.create_index(
        "ix_dfsecure_notifications_unsent_email",
        "dfsecure_notifications",
        ["created_at"],
        postgresql_where=sa.text("email_sent = false"),
    )

    # ── dfsecure_notification_preferences ───────────────────────────
    op.create_table(
        "dfsecure_notification_preferences",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=False), nullable=False, unique=True, index=True),
        sa.Column("email_enabled", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("email_on_approval_pending", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("email_on_approval_decided", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("email_on_expiry_warning", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("email_on_sod_violation", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("email_on_scan_complete", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("email_on_monitoring_alert", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("in_app_enabled", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("dfsecure_notification_preferences")
    op.drop_index("ix_dfsecure_notifications_unsent_email", table_name="dfsecure_notifications")
    op.drop_index("ix_dfsecure_notifications_unread", table_name="dfsecure_notifications")
    op.drop_table("dfsecure_notifications")
