"""Add columns to reference_table_definitions for promote-to-reference flow

Revision ID: 20260224_0002_add_reference_table_promote_columns
Revises: 20260217_0001_create_table_registry_tables
Create Date: 2026-02-24

Adds columns needed for the Oracle Data Viewer → Promote to Reference Table flow:
- source_object_name: Oracle endpoint code (source identifier)
- project_id: Cross-DB reference to project
- oracle_api_config_id: Cross-DB reference to Oracle API config
- column_count, row_count: Data statistics
- extraction_status, extraction_error: Extraction tracking
- extraction_query, extraction_filters, extraction_fields: Extraction config
- last_extracted_at, table_version: Metadata

Also sets defaults for reference_type and key_columns to support the promote flow.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260224_0002_add_reference_table_promote_columns'
down_revision = '20260217_0001_create_table_registry_tables'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns to reference_table_definitions
    op.add_column('reference_table_definitions',
        sa.Column('source_object_name', sa.String(200), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('oracle_api_config_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('column_count', sa.Integer(), server_default='0', nullable=False))
    op.add_column('reference_table_definitions',
        sa.Column('row_count', sa.Integer(), server_default='0', nullable=False))
    op.add_column('reference_table_definitions',
        sa.Column('extraction_status', sa.String(50), server_default='pending', nullable=False))
    op.add_column('reference_table_definitions',
        sa.Column('extraction_error', sa.Text(), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('extraction_query', sa.Text(), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('extraction_filters', postgresql.JSONB(), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('extraction_fields', postgresql.JSONB(), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('last_extracted_at', sa.DateTime(), nullable=True))
    op.add_column('reference_table_definitions',
        sa.Column('table_version', sa.String(50), server_default='v1', nullable=False))

    # Set default for reference_type so promote flow doesn't need to specify it
    op.alter_column('reference_table_definitions', 'reference_type',
        server_default='oracle_data')

    # Make key_columns nullable with default (promote flow doesn't use lookup keys)
    op.alter_column('reference_table_definitions', 'key_columns',
        nullable=True, server_default=sa.text("'[]'::jsonb"))

    # Index for project_id lookups
    op.create_index('ix_ref_table_project_id', 'reference_table_definitions', ['project_id'])


def downgrade():
    op.drop_index('ix_ref_table_project_id', table_name='reference_table_definitions')

    op.alter_column('reference_table_definitions', 'key_columns',
        nullable=False, server_default=None)
    op.alter_column('reference_table_definitions', 'reference_type',
        server_default=None)

    op.drop_column('reference_table_definitions', 'table_version')
    op.drop_column('reference_table_definitions', 'last_extracted_at')
    op.drop_column('reference_table_definitions', 'extraction_fields')
    op.drop_column('reference_table_definitions', 'extraction_filters')
    op.drop_column('reference_table_definitions', 'extraction_query')
    op.drop_column('reference_table_definitions', 'extraction_error')
    op.drop_column('reference_table_definitions', 'extraction_status')
    op.drop_column('reference_table_definitions', 'row_count')
    op.drop_column('reference_table_definitions', 'column_count')
    op.drop_column('reference_table_definitions', 'oracle_api_config_id')
    op.drop_column('reference_table_definitions', 'project_id')
    op.drop_column('reference_table_definitions', 'source_object_name')
