"""Create table registry tables in Client Data DB

Revision ID: 20260217_0001_create_table_registry_tables
Revises: 20260217_0000_alembic_version_table_widened
Create Date: 2026-02-17

Creates the 5 table registry tables that were moved from Platform DB:
- source_table_definitions
- load_table_definitions
- reference_table_definitions
- source_to_load_mappings
- field_mapping_details

Cross-DB FK constraints (to Platform DB tables) are omitted.
Internal FKs (within Client Data DB) are preserved.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260217_0001_create_table_registry_tables'
down_revision = '20260217_0000_alembic_version_table_widened'
branch_labels = None
depends_on = None


def upgrade():
    # --- source_table_definitions ---
    op.create_table(
        'source_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('entity_type_id', postgresql.UUID(as_uuid=True), nullable=True,
                   comment='Entity type this mapping is for (CUSTOMER, SUPPLIER, etc.)'),
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('total_columns', sa.Integer(), server_default='0', nullable=False),
        sa.Column('sample_data', postgresql.JSONB(), nullable=True),
        sa.Column('row_count', sa.Integer(), nullable=True),
        sa.Column('file_catalog_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_source_table_project_name', 'source_table_definitions', ['project_id', 'table_name'])

    # --- load_table_definitions ---
    op.create_table(
        'load_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('endpoint_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('oracle_object_name', sa.String(200), nullable=True),
        sa.Column('oracle_api_name', sa.String(200), nullable=True),
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('required_fields', postgresql.JSONB(), nullable=True),
        sa.Column('reference_data_requirements', postgresql.JSONB(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('table_name'),
    )

    # --- reference_table_definitions ---
    op.create_table(
        'reference_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('reference_type', sa.String(100), nullable=False),
        sa.Column('oracle_lookup_type', sa.String(200), nullable=True),
        sa.Column('oracle_set_id', sa.String(100), nullable=True),
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('key_columns', postgresql.JSONB(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('is_system', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('last_synced_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('table_name'),
    )

    # --- source_to_load_mappings ---
    op.create_table(
        'source_to_load_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('load_table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('mapping_name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('mapping_status', sa.String(50), server_default='draft', nullable=False),
        sa.Column('entity_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('erp_module_id', postgresql.UUID(as_uuid=True), nullable=True,
                   comment='ERP module this mapping belongs to (AP, AR, GL, etc.)'),
        sa.Column('operating_company_id', postgresql.UUID(as_uuid=True), nullable=True,
                   comment='Operating company scope'),
        sa.Column('current_version_id', postgresql.UUID(as_uuid=True), nullable=True,
                   comment='Current active version of this mapping (mapping_versions in Platform DB)'),
        sa.Column('current_version_number', sa.Integer(), server_default='1', nullable=False,
                   comment='Current version number'),
        sa.Column('approval_workflow_id', postgresql.UUID(as_uuid=True), nullable=True,
                   comment='Override approval rule for this specific mapping'),
        sa.Column('requires_approval', sa.Boolean(), server_default='true', nullable=False,
                   comment='Whether this mapping requires approval before activation'),
        sa.Column('total_target_fields', sa.Integer(), server_default='0', nullable=False),
        sa.Column('mapped_fields_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('mapping_percentage', sa.Integer(), server_default='0', nullable=False),
        sa.Column('ai_suggested', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('ai_confidence_score', sa.Integer(), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('approved_by', sa.String(100), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['source_table_id'], ['source_table_definitions.id']),
        sa.ForeignKeyConstraint(['load_table_id'], ['load_table_definitions.id']),
    )
    op.create_index('ix_mapping_project_status', 'source_to_load_mappings', ['project_id', 'mapping_status'])
    op.create_index('ix_mapping_entity_type', 'source_to_load_mappings', ['entity_type_id'])
    op.create_index('ix_mapping_erp_module', 'source_to_load_mappings', ['erp_module_id'])
    op.create_index('ix_mapping_opco', 'source_to_load_mappings', ['operating_company_id'])

    # --- field_mapping_details ---
    op.create_table(
        'field_mapping_details',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('table_mapping_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('target_field_name', sa.String(200), nullable=False),
        sa.Column('target_field_type', sa.String(50), nullable=False),
        sa.Column('is_required', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('mapping_type', sa.String(50), nullable=False),
        sa.Column('source_field_name', sa.String(200), nullable=True),
        sa.Column('source_fields', postgresql.JSONB(), nullable=True),
        sa.Column('transformation_rule', postgresql.JSONB(), nullable=True),
        sa.Column('reference_table_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('lookup_config', postgresql.JSONB(), nullable=True),
        sa.Column('constant_value', sa.String(500), nullable=True),
        sa.Column('default_value', sa.String(500), nullable=True),
        sa.Column('ai_suggested', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('ai_confidence', sa.Integer(), nullable=True),
        sa.Column('ai_reasoning', sa.Text(), nullable=True),
        sa.Column('validation_rules', postgresql.JSONB(), nullable=True),
        sa.Column('is_mapped', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('is_validated', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['table_mapping_id'], ['source_to_load_mappings.id']),
        sa.ForeignKeyConstraint(['reference_table_id'], ['reference_table_definitions.id']),
    )
    op.create_index('ix_field_mapping_target', 'field_mapping_details', ['table_mapping_id', 'target_field_name'])


def downgrade():
    op.drop_table('field_mapping_details')
    op.drop_table('source_to_load_mappings')
    op.drop_table('reference_table_definitions')
    op.drop_table('load_table_definitions')
    op.drop_table('source_table_definitions')
