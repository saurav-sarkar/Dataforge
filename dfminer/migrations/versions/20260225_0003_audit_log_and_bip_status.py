"""Add audit_log table and BIP status columns to connections

Revision ID: 20260225_0003_audit_log_and_bip_status
Revises: 20260225_0002_add_auth_type_columns
Create Date: 2026-02-25 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260225_0003_audit_log_and_bip_status'
down_revision = '20260225_0002_add_auth_type_columns'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Create dfminer_audit_log table ──────────────────────────────────
    op.create_table(
        "dfminer_audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("details", postgresql.JSONB, nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(500), nullable=True),
        sa.Column("connection_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="success"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dfminer_audit_log_user_id", "dfminer_audit_log", ["user_id"])
    op.create_index("ix_dfminer_audit_log_action", "dfminer_audit_log", ["action"])
    op.create_index("ix_dfminer_audit_log_resource_type", "dfminer_audit_log", ["resource_type"])
    op.create_index("ix_dfminer_audit_log_resource_id", "dfminer_audit_log", ["resource_id"])
    op.create_index("ix_dfminer_audit_log_connection_id", "dfminer_audit_log", ["connection_id"])
    op.create_index("ix_dfminer_audit_log_created_at", "dfminer_audit_log", ["created_at"])

    # ── 2. Add BIP status columns to dfminer_connections ───────────────────
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "bip_setup_status", sa.String(50), nullable=True,
            server_default="pending",
            comment="BIP report status: pending, available, unavailable, setup_failed",
        ),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "bip_report_path", sa.String(500), nullable=True,
            comment="Path to deployed BIP report",
        ),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "bip_data_source", sa.String(100), nullable=True,
            comment="BIP data source used (e.g. ApplicationDB_FSCM)",
        ),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "bip_last_setup_at", sa.DateTime(timezone=True), nullable=True,
        ),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column(
            "bip_last_setup_message", sa.Text, nullable=True,
        ),
    )


def downgrade() -> None:
    # Drop BIP columns from connections
    op.drop_column("dfminer_connections", "bip_last_setup_message")
    op.drop_column("dfminer_connections", "bip_last_setup_at")
    op.drop_column("dfminer_connections", "bip_data_source")
    op.drop_column("dfminer_connections", "bip_report_path")
    op.drop_column("dfminer_connections", "bip_setup_status")

    # Drop audit log table
    op.drop_index("ix_dfminer_audit_log_created_at", table_name="dfminer_audit_log")
    op.drop_index("ix_dfminer_audit_log_connection_id", table_name="dfminer_audit_log")
    op.drop_index("ix_dfminer_audit_log_resource_id", table_name="dfminer_audit_log")
    op.drop_index("ix_dfminer_audit_log_resource_type", table_name="dfminer_audit_log")
    op.drop_index("ix_dfminer_audit_log_action", table_name="dfminer_audit_log")
    op.drop_index("ix_dfminer_audit_log_user_id", table_name="dfminer_audit_log")
    op.drop_table("dfminer_audit_log")
