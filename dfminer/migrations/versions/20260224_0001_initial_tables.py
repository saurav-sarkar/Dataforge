"""DFMiner initial tables: connections + query_history

Revision ID: 20260224_0001_initial_tables
Revises:
Create Date: 2026-02-24 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260224_0001_initial_tables'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Fix version table column size (must run first) ──────────────────────
    # Alembic creates dfminer_alembic_version with VARCHAR(32) by default.
    # Our revision IDs are 36+ chars, so widen to VARCHAR(255).
    op.execute("""
        ALTER TABLE dfminer_alembic_version
        ALTER COLUMN version_num TYPE VARCHAR(255);
    """)

    # dfminer_connections
    op.create_table(
        "dfminer_connections",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("pod_url", sa.String(500), nullable=False),
        sa.Column("environment", sa.String(50), nullable=False, server_default="DEV"),
        sa.Column("username", sa.String(200), nullable=False),
        sa.Column("password_encrypted", sa.String(500), nullable=False),
        sa.Column("query_timeout_seconds", sa.Integer(), nullable=False, server_default="300"),
        sa.Column("max_rows", sa.Integer(), nullable=False, server_default="100000"),
        sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_status", sa.String(50), nullable=True),
        sa.Column("last_test_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dfminer_connections_created_at", "dfminer_connections", ["created_at"])
    op.create_index("ix_dfminer_connections_updated_at", "dfminer_connections", ["updated_at"])
    op.create_index("ix_dfminer_connections_created_by", "dfminer_connections", ["created_by"])
    op.create_index("ix_dfminer_connections_project_id", "dfminer_connections", ["project_id"])

    # dfminer_query_history
    op.create_table(
        "dfminer_query_history",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column(
            "connection_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sql_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("column_names", postgresql.JSONB(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("result_data", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("executed_by", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("is_background", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("celery_task_id", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dfminer_query_history_connection_id", "dfminer_query_history", ["connection_id"])
    op.create_index("ix_dfminer_query_history_executed_by", "dfminer_query_history", ["executed_by"])
    op.create_index("ix_dfminer_query_history_created_at", "dfminer_query_history", ["created_at"])
    op.create_index("ix_dfminer_query_history_updated_at", "dfminer_query_history", ["updated_at"])


def downgrade() -> None:
    op.drop_table("dfminer_query_history")
    op.drop_table("dfminer_connections")
