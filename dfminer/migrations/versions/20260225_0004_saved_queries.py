"""Add saved_queries table

Revision ID: 20260225_0004_saved_queries
Revises: 20260225_0003_audit_log_and_bip_status
Create Date: 2026-02-25 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260225_0004_saved_queries'
down_revision = '20260225_0003_audit_log_and_bip_status'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dfminer_saved_queries",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("sql_text", sa.Text, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("connection_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("folder", sa.String(100), nullable=True, server_default="General"),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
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
    op.create_index("ix_dfminer_saved_queries_user_id", "dfminer_saved_queries", ["user_id"])
    op.create_index("ix_dfminer_saved_queries_connection_id", "dfminer_saved_queries", ["connection_id"])
    op.create_index("ix_dfminer_saved_queries_created_at", "dfminer_saved_queries", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_dfminer_saved_queries_created_at", table_name="dfminer_saved_queries")
    op.drop_index("ix_dfminer_saved_queries_connection_id", table_name="dfminer_saved_queries")
    op.drop_index("ix_dfminer_saved_queries_user_id", table_name="dfminer_saved_queries")
    op.drop_table("dfminer_saved_queries")
