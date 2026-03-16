"""
Alembic migration: Add file attribution columns
Revision ID: 20260105_0008_add_file_attribution
Revises: 20260102_0006_add_foreign_keys
Create Date: 2026-01-05

Description:
- Adds optional attribute columns to files table for comprehensive file attribution
- Adds indexes for new foreign key columns
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260105_0008_add_file_attribution'
down_revision = '20260102_0006_add_foreign_keys'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add new attribute columns to files table"""
    
    # Add new columns to files table
    op.add_column('files', 
        sa.Column('oracle_fusion_endpoint_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column('files', 
        sa.Column('oracle_api_config_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column('files', 
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column('files', 
        sa.Column('target_entity_type_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column('files', 
        sa.Column('intended_load_method', sa.String(50), nullable=True)
    )
    op.add_column('files', 
        sa.Column('load_method_override_reason', sa.Text(), nullable=True)
    )
    op.add_column('files', 
        sa.Column('target_environment', sa.String(50), nullable=True)
    )
    op.add_column('files', 
        sa.Column('expected_record_count', sa.Integer(), nullable=True)
    )
    op.add_column('files', 
        sa.Column('data_quality_threshold', sa.Float(), nullable=True)
    )
    op.add_column('files', 
        sa.Column('upload_purpose', sa.Text(), nullable=True)
    )
    op.add_column('files', 
        sa.Column('business_priority', sa.String(20), nullable=True)
    )
    op.add_column('files', 
        sa.Column('required_by_date', sa.Date(), nullable=True)
    )
    op.add_column('files', 
        sa.Column('depends_on_file_id', postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column('files', 
        sa.Column('dependency_type', sa.String(50), nullable=True)
    )
    
    # Add foreign key constraints
    op.create_foreign_key(
        'fk_files_oracle_fusion_endpoint',
        'files', 'oracle_fusion_endpoints',
        ['oracle_fusion_endpoint_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_files_oracle_api_config',
        'files', 'oracle_api_configs',
        ['oracle_api_config_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_files_dataset',
        'files', 'datasets',
        ['dataset_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_files_entity_type',
        'files', 'entity_types',
        ['target_entity_type_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_files_depends_on',
        'files', 'files',
        ['depends_on_file_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # Create indexes for new columns
    op.create_index(
        'idx_files_oracle_endpoint',
        'files',
        ['oracle_fusion_endpoint_id']
    )
    op.create_index(
        'idx_files_oracle_config',
        'files',
        ['oracle_api_config_id']
    )
    op.create_index(
        'idx_files_dataset',
        'files',
        ['dataset_id']
    )
    op.create_index(
        'idx_files_target_entity',
        'files',
        ['target_entity_type_id']
    )
    op.create_index(
        'idx_files_environment',
        'files',
        ['target_environment']
    )
    op.create_index(
        'idx_files_priority',
        'files',
        ['business_priority']
    )
    op.create_index(
        'idx_files_required_by',
        'files',
        ['required_by_date']
    )
    op.create_index(
        'idx_files_depends_on',
        'files',
        ['depends_on_file_id']
    )
    
    print("✅ Added file attribution columns and indexes")


def downgrade() -> None:
    """Remove file attribution columns"""
    
    # Drop indexes
    op.drop_index('idx_files_depends_on', table_name='files')
    op.drop_index('idx_files_required_by', table_name='files')
    op.drop_index('idx_files_priority', table_name='files')
    op.drop_index('idx_files_environment', table_name='files')
    op.drop_index('idx_files_target_entity', table_name='files')
    op.drop_index('idx_files_dataset', table_name='files')
    op.drop_index('idx_files_oracle_config', table_name='files')
    op.drop_index('idx_files_oracle_endpoint', table_name='files')
    
    # Drop foreign key constraints
    op.drop_constraint('fk_files_depends_on', 'files', type_='foreignkey')
    op.drop_constraint('fk_files_entity_type', 'files', type_='foreignkey')
    op.drop_constraint('fk_files_dataset', 'files', type_='foreignkey')
    op.drop_constraint('fk_files_oracle_api_config', 'files', type_='foreignkey')
    op.drop_constraint('fk_files_oracle_fusion_endpoint', 'files', type_='foreignkey')
    
    # Drop columns
    op.drop_column('files', 'dependency_type')
    op.drop_column('files', 'depends_on_file_id')
    op.drop_column('files', 'required_by_date')
    op.drop_column('files', 'business_priority')
    op.drop_column('files', 'upload_purpose')
    op.drop_column('files', 'data_quality_threshold')
    op.drop_column('files', 'expected_record_count')
    op.drop_column('files', 'target_environment')
    op.drop_column('files', 'load_method_override_reason')
    op.drop_column('files', 'intended_load_method')
    op.drop_column('files', 'target_entity_type_id')
    op.drop_column('files', 'dataset_id')
    op.drop_column('files', 'oracle_api_config_id')
    op.drop_column('files', 'oracle_fusion_endpoint_id')
    
    print("✅ Removed file attribution columns and indexes")
