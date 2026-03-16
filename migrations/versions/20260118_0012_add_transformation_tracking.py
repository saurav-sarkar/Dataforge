"""Add transformation tracking to file_catalog

Revision ID: 20260118_0012_add_transformation_tracking
Revises: 20260113_0011_add_user_roles_audit_columns
Create Date: 2026-01-18 10:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, NUMERIC

# revision identifiers, used by Alembic.
revision = '20260118_0012_add_transformation_tracking'
down_revision = '20260113_0011_add_user_roles_audit_columns'
branch_labels = None
depends_on = None


def upgrade():
    """Add transformation tracking columns to file_catalog table"""
    
    # Add transformed_at - When transformation was completed
    op.add_column('file_catalog',
        sa.Column('transformed_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when file transformation was completed'))
    
    # Add transformed_file_path - MinIO path to transformed file
    op.add_column('file_catalog',
        sa.Column('transformed_file_path', sa.TEXT, nullable=True,
                  comment='MinIO object key for transformed file'))
    
    # Add transformation_status - Current status of transformation
    op.add_column('file_catalog',
        sa.Column('transformation_status', sa.VARCHAR(50), nullable=True,
                  comment='Status: queued, processing, completed, failed'))
    
    # Add transformation_execution_id - Link to execution tracking
    op.add_column('file_catalog',
        sa.Column('transformation_execution_id', UUID(as_uuid=True), nullable=True,
                  comment='UUID of transformation execution record'))
    
    # Add transformation_started_at - When transformation began
    op.add_column('file_catalog',
        sa.Column('transformation_started_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when transformation started'))
    
    # Add transformation_completed_at - When transformation finished
    op.add_column('file_catalog',
        sa.Column('transformation_completed_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when transformation completed'))
    
    # Add transformation_duration_seconds - How long transformation took
    op.add_column('file_catalog',
        sa.Column('transformation_duration_seconds', NUMERIC, nullable=True,
                  comment='Duration of transformation in seconds'))
    
    # Add transformation_records_processed - Number of records processed
    op.add_column('file_catalog',
        sa.Column('transformation_records_processed', sa.INTEGER, nullable=True,
                  comment='Number of records processed during transformation'))
    
    # Add transformation_rules_applied - Number of rules applied
    op.add_column('file_catalog',
        sa.Column('transformation_rules_applied', sa.INTEGER, nullable=True,
                  comment='Number of transformation rules applied'))
    
    # Add transformation_error_message - Error details if failed
    op.add_column('file_catalog',
        sa.Column('transformation_error_message', sa.TEXT, nullable=True,
                  comment='Error message if transformation failed'))
    
    # Create index on transformation_status for filtering
    op.create_index('idx_file_catalog_transformation_status', 
                    'file_catalog', 
                    ['transformation_status'])


def downgrade():
    """Remove transformation tracking columns from file_catalog table"""
    
    # Drop index first
    op.drop_index('idx_file_catalog_transformation_status', 'file_catalog')
    
    # Drop columns in reverse order
    op.drop_column('file_catalog', 'transformation_error_message')
    op.drop_column('file_catalog', 'transformation_rules_applied')
    op.drop_column('file_catalog', 'transformation_records_processed')
    op.drop_column('file_catalog', 'transformation_duration_seconds')
    op.drop_column('file_catalog', 'transformation_completed_at')
    op.drop_column('file_catalog', 'transformation_started_at')
    op.drop_column('file_catalog', 'transformation_execution_id')
    op.drop_column('file_catalog', 'transformation_status')
    op.drop_column('file_catalog', 'transformed_file_path')
    op.drop_column('file_catalog', 'transformed_at')
