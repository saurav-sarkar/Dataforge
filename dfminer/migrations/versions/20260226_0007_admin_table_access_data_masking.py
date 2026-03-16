"""Add table access rules and data masking rules for admin governance.

Week 15: Admin Dashboard, Table Allow/Block Lists, Data Masking.
- dfminer_table_access_rules: allow/block lists per connection or global
- dfminer_data_masking_rules: column-level masking (full, partial, hash, null, redact)

Revision ID: 20260226_0007_admin_table_access_data_masking
Revises: 20260226_0006_add_proxy_oauth_mfa_columns
"""

revision = "20260226_0007_admin_table_access_data_masking"
down_revision = "20260226_0006_add_proxy_oauth_mfa_columns"
branch_labels = None
depends_on = None

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


def upgrade() -> None:
    op.create_table(
        "dfminer_table_access_rules",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column(
            "connection_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
            nullable=True,
            index=True,
        ),
        sa.Column("table_pattern", sa.String(200), nullable=False),
        sa.Column("list_type", sa.String(10), nullable=False),
        sa.Column("reason", sa.Text, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("priority", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=False), nullable=True),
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
    )

    op.create_table(
        "dfminer_data_masking_rules",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column(
            "connection_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
            nullable=True,
            index=True,
        ),
        sa.Column("table_pattern", sa.String(200), nullable=False),
        sa.Column("column_pattern", sa.String(200), nullable=False),
        sa.Column("masking_type", sa.String(50), nullable=False),
        sa.Column("masking_config", postgresql.JSONB, nullable=True),
        sa.Column("reason", sa.Text, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("priority", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=False), nullable=True),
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
    )


def downgrade() -> None:
    op.drop_table("dfminer_data_masking_rules")
    op.drop_table("dfminer_table_access_rules")
