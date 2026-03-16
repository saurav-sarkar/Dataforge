"""Make oracle_api_configs.entity_type and rest_api_version nullable

The CredentialDialog now captures instance-level credentials only.
Entity type and REST API version are configured per-endpoint, not per-instance.

Revision ID: 20260209_0037_oracle_config_nullable_fields
Revises: 20260209_0036_add_user_teams_columns
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "20260209_0037_oracle_config_nullable_fields"
down_revision = "20260209_0036_add_user_teams_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "oracle_api_configs", "entity_type",
        existing_type=sa.String(100),
        nullable=True,
    )
    op.alter_column(
        "oracle_api_configs", "rest_api_version",
        existing_type=sa.String(50),
        nullable=True,
    )


def downgrade() -> None:
    # Backfill NULLs before making NOT NULL again
    op.execute("UPDATE oracle_api_configs SET entity_type = 'SUPPLIER' WHERE entity_type IS NULL")
    op.execute("UPDATE oracle_api_configs SET rest_api_version = '11.13.18.05' WHERE rest_api_version IS NULL")
    op.alter_column(
        "oracle_api_configs", "entity_type",
        existing_type=sa.String(100),
        nullable=False,
    )
    op.alter_column(
        "oracle_api_configs", "rest_api_version",
        existing_type=sa.String(50),
        nullable=False,
    )
