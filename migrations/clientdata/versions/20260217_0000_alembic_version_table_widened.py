"""Widen alembic_version.version_num from VARCHAR(32) to VARCHAR(255).

Alembic creates alembic_version with VARCHAR(32) by default. Our convention
uses full-filename revision IDs (e.g. '20260303_0006_fusion_enterprise_structure_tables')
which exceed 32 characters.  env.py already sets version_num_length=255 for
new table creation, but existing databases need this ALTER.

Revision ID: 20260217_0000_alembic_version_table_widened
Revises: None
Create Date: 2026-02-17
"""

from alembic import op
import sqlalchemy as sa

revision = '20260217_0000_alembic_version_table_widened'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Idempotent: safe to run even if column is already VARCHAR(255)
    op.alter_column(
        'alembic_version',
        'version_num',
        type_=sa.String(255),
        existing_type=sa.String(32),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        'alembic_version',
        'version_num',
        type_=sa.String(32),
        existing_type=sa.String(255),
        existing_nullable=False,
    )
