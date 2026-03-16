"""Add Phase 2 source table columns

Revision ID: 20260126_0017_source_tables
Revises: 20260126_0016_table_registry_and_mapping
Create Date: 2026-01-26

Adds columns needed for Phase 2 Source Table System:
- last_refreshed_at for tracking data reloads
- ddl_statement for storing generated DDL
- file_hash for change detection
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260126_0017_source_tables'
down_revision = '20260126_0016_table_registry_and_mapping'
branch_labels = None
depends_on = None


def upgrade():
    """Add Phase 2 columns to source_table_definitions."""
    
    # Check and add columns if they don't exist
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_columns = [col['name'] for col in inspector.get_columns('source_table_definitions')]
    
    # Add last_refreshed_at column
    if 'last_refreshed_at' not in existing_columns:
        op.add_column(
            'source_table_definitions',
            sa.Column('last_refreshed_at', sa.DateTime(timezone=True), nullable=True)
        )
        print("✅ Added column: last_refreshed_at")
    
    # Add ddl_statement column
    if 'ddl_statement' not in existing_columns:
        op.add_column(
            'source_table_definitions',
            sa.Column('ddl_statement', sa.Text(), nullable=True)
        )
        print("✅ Added column: ddl_statement")
    
    # Add file_hash column
    if 'file_hash' not in existing_columns:
        op.add_column(
            'source_table_definitions',
            sa.Column('file_hash', sa.String(64), nullable=True)
        )
        print("✅ Added column: file_hash")
    
    # Add source_file_path column
    if 'source_file_path' not in existing_columns:
        op.add_column(
            'source_table_definitions',
            sa.Column('source_file_path', sa.String(500), nullable=True)
        )
        print("✅ Added column: source_file_path")
    
    # Create index on last_refreshed_at
    try:
        op.create_index(
            'idx_source_table_definitions_last_refreshed',
            'source_table_definitions',
            ['last_refreshed_at']
        )
        print("✅ Created index: idx_source_table_definitions_last_refreshed")
    except Exception:
        pass  # Index may already exist
    
    # Add field_mapping_details table if it doesn't exist (prep for Phase 3)
    if 'field_mapping_details' not in [t for t in inspector.get_table_names()]:
        op.create_table(
            'field_mapping_details',
            sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
            sa.Column('mapping_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
            sa.Column('source_column', sa.String(100), nullable=False),
            sa.Column('target_column', sa.String(100), nullable=False),
            sa.Column('transformation_rule', sa.String(50), nullable=True),
            sa.Column('transformation_expression', sa.Text(), nullable=True),
            sa.Column('default_value', sa.String(500), nullable=True),
            sa.Column('is_required', sa.Boolean(), default=False),
            sa.Column('is_key_field', sa.Boolean(), default=False),
            sa.Column('reference_table_id', postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column('reference_join_column', sa.String(100), nullable=True),
            sa.Column('reference_value_column', sa.String(100), nullable=True),
            sa.Column('ai_confidence', sa.Numeric(5, 4), nullable=True),
            sa.Column('ai_suggestion_source', sa.String(50), nullable=True),
            sa.Column('validation_rules', postgresql.JSONB(), nullable=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('sequence_order', sa.Integer(), default=0),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
            sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('CURRENT_TIMESTAMP')),
            sa.Column('created_by', sa.String(100), nullable=True),
        )
        print("✅ Created table: field_mapping_details")
        
        # Create indexes for field_mapping_details
        op.create_index('idx_field_mapping_details_mapping_id', 'field_mapping_details', ['mapping_id'])
        op.create_index('idx_field_mapping_details_source_column', 'field_mapping_details', ['source_column'])
        op.create_index('idx_field_mapping_details_target_column', 'field_mapping_details', ['target_column'])
        print("✅ Created indexes for field_mapping_details")


def downgrade():
    """Remove Phase 2 columns from source_table_definitions."""
    
    # Drop field_mapping_details table
    op.drop_table('field_mapping_details')
    
    # Drop columns
    op.drop_column('source_table_definitions', 'last_refreshed_at')
    op.drop_column('source_table_definitions', 'ddl_statement')
    op.drop_column('source_table_definitions', 'file_hash')
    op.drop_column('source_table_definitions', 'source_file_path')
