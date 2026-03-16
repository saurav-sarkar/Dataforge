"""DFMiner — Git integration config table

Revision ID: 20260228_0009_git_integration
Revises: 20260226_0008_ai_query_engine_tables
Create Date: 2026-02-28
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "20260228_0009_git_integration"
down_revision = "20260226_0008_ai_query_engine_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dfminer_git_configs",
        sa.Column("id", UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=False), nullable=False),
        sa.Column("repo_url", sa.String(500), nullable=False),
        sa.Column("branch", sa.String(200), nullable=False, server_default="main"),
        sa.Column("subfolder", sa.String(500), nullable=True, server_default=""),
        sa.Column("provider", sa.String(50), nullable=False, server_default="github"),
        sa.Column("pat_encrypted", sa.String(500), nullable=False),
        sa.Column("git_author_name", sa.String(200), nullable=False, server_default="DFMiner User"),
        sa.Column("git_author_email", sa.String(200), nullable=False, server_default="dfminer@dataforgeai.com"),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_status", sa.String(50), nullable=True),
        sa.Column("last_test_message", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dfminer_git_configs_user_id", "dfminer_git_configs", ["user_id"], unique=True)
    op.create_index("ix_dfminer_git_configs_created_at", "dfminer_git_configs", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_dfminer_git_configs_created_at", table_name="dfminer_git_configs")
    op.drop_index("ix_dfminer_git_configs_user_id", table_name="dfminer_git_configs")
    op.drop_table("dfminer_git_configs")
