"""Align source_table_definitions with model — add missing columns.

The model was simplified after the original migration 0016, introducing:
- file_catalog_id   (FK to file_catalog.file_id) — replaces source_file_id
- total_columns     (Integer, default 0)
- sample_data       (JSONB, nullable)
- version           (Integer, default 1)

These columns are needed by ProfilingService._publish_source_schema.

Revision ID: 20260217_0044_align_source_table_defs_with_model
Revises: 20260217_0043_add_oracle_details_to_load_table_defs
Create Date: 2026-02-17
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers
revision = '20260217_0044_align_source_table_defs_with_model'
down_revision = '20260217_0043_add_oracle_details_to_load_table_defs'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = [c['name'] for c in inspector.get_columns('source_table_definitions')]

    if 'file_catalog_id' not in existing:
        op.add_column(
            'source_table_definitions',
            sa.Column('file_catalog_id', postgresql.UUID(as_uuid=True), nullable=True)
        )
        op.create_foreign_key(
            'fk_source_table_def_file_catalog',
            'source_table_definitions',
            'file_catalog',
            ['file_catalog_id'],
            ['file_id'],
        )

    if 'total_columns' not in existing:
        op.add_column(
            'source_table_definitions',
            sa.Column('total_columns', sa.Integer(), nullable=False, server_default='0')
        )

    if 'sample_data' not in existing:
        op.add_column(
            'source_table_definitions',
            sa.Column('sample_data', postgresql.JSONB(), nullable=True)
        )

    if 'version' not in existing:
        op.add_column(
            'source_table_definitions',
            sa.Column('version', sa.Integer(), nullable=False, server_default='1')
        )


def downgrade() -> None:
    op.drop_constraint('fk_source_table_def_file_catalog', 'source_table_definitions', type_='foreignkey')
    op.drop_column('source_table_definitions', 'version')
    op.drop_column('source_table_definitions', 'sample_data')
    op.drop_column('source_table_definitions', 'total_columns')
    op.drop_column('source_table_definitions', 'file_catalog_id')
