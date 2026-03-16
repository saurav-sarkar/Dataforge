"""Add auth_type, api_base_path, rest_api_version, oracle_config_id to connections

Revision ID: 20260225_0002_add_auth_type_columns
Revises: 20260224_0001_initial_tables
Create Date: 2026-02-25 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260225_0002_add_auth_type_columns'
down_revision = '20260224_0001_initial_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "dfminer_connections",
        sa.Column("auth_type", sa.String(50), nullable=False, server_default="BASIC"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("api_base_path", sa.String(500), nullable=True, server_default="/fscmRestApi/resources"),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("rest_api_version", sa.String(50), nullable=True),
    )
    op.add_column(
        "dfminer_connections",
        sa.Column("oracle_config_id", postgresql.UUID(as_uuid=False), nullable=True),
    )
    op.create_index(
        "ix_dfminer_connections_oracle_config_id",
        "dfminer_connections",
        ["oracle_config_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_dfminer_connections_oracle_config_id", table_name="dfminer_connections")
    op.drop_column("dfminer_connections", "oracle_config_id")
    op.drop_column("dfminer_connections", "rest_api_version")
    op.drop_column("dfminer_connections", "api_base_path")
    op.drop_column("dfminer_connections", "auth_type")
