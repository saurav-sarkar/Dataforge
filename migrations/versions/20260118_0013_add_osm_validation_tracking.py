"""Add OSM validation tracking to file_catalog

Revision ID: 20260118_0013_add_osm_validation_tracking
Revises: 20260118_0012_add_transformation_tracking
Create Date: 2026-01-18 10:05:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, NUMERIC, JSONB

# revision identifiers, used by Alembic.
revision = '20260118_0013_add_osm_validation_tracking'
down_revision = '20260118_0012_add_transformation_tracking'
branch_labels = None
depends_on = None


def upgrade():
    """Add OSM validation tracking columns to file_catalog table"""
    
    # Add osm_validated_at - When OSM validation was completed
    op.add_column('file_catalog',
        sa.Column('osm_validated_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when OSM validation was completed'))
    
    # Add osm_enriched_file_path - MinIO path to enriched file
    op.add_column('file_catalog',
        sa.Column('osm_enriched_file_path', sa.TEXT, nullable=True,
                  comment='MinIO object key for OSM-enriched file'))
    
    # Add osm_validation_status - Current status of OSM validation
    op.add_column('file_catalog',
        sa.Column('osm_validation_status', sa.VARCHAR(50), nullable=True,
                  comment='Status: queued, processing, completed, failed'))
    
    # Add osm_validation_execution_id - Link to execution tracking
    op.add_column('file_catalog',
        sa.Column('osm_validation_execution_id', UUID(as_uuid=True), nullable=True,
                  comment='UUID of OSM validation execution record'))
    
    # Add osm_validation_started_at - When OSM validation began
    op.add_column('file_catalog',
        sa.Column('osm_validation_started_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when OSM validation started'))
    
    # Add osm_validation_completed_at - When OSM validation finished
    op.add_column('file_catalog',
        sa.Column('osm_validation_completed_at', sa.TIMESTAMP(timezone=True), nullable=True,
                  comment='Timestamp when OSM validation completed'))
    
    # Add osm_validation_duration_seconds - How long OSM validation took
    op.add_column('file_catalog',
        sa.Column('osm_validation_duration_seconds', NUMERIC, nullable=True,
                  comment='Duration of OSM validation in seconds'))
    
    # Add osm_addresses_validated - Number of addresses validated via OSM
    op.add_column('file_catalog',
        sa.Column('osm_addresses_validated', sa.INTEGER, nullable=True,
                  comment='Number of addresses validated through OSM'))
    
    # Add osm_addresses_enriched - Number of addresses successfully enriched
    op.add_column('file_catalog',
        sa.Column('osm_addresses_enriched', sa.INTEGER, nullable=True,
                  comment='Number of addresses successfully enriched with OSM data'))
    
    # Add osm_enrichment_summary - JSONB summary of enrichment results
    op.add_column('file_catalog',
        sa.Column('osm_enrichment_summary', JSONB, nullable=True,
                  comment='Summary of OSM validation results (JSON)'))
    
    # Add osm_validation_error_message - Error details if failed
    op.add_column('file_catalog',
        sa.Column('osm_validation_error_message', sa.TEXT, nullable=True,
                  comment='Error message if OSM validation failed'))
    
    # Create index on osm_validation_status for filtering
    op.create_index('idx_file_catalog_osm_validation_status', 
                    'file_catalog', 
                    ['osm_validation_status'])


def downgrade():
    """Remove OSM validation tracking columns from file_catalog table"""
    
    # Drop index first
    op.drop_index('idx_file_catalog_osm_validation_status', 'file_catalog')
    
    # Drop columns in reverse order
    op.drop_column('file_catalog', 'osm_validation_error_message')
    op.drop_column('file_catalog', 'osm_enrichment_summary')
    op.drop_column('file_catalog', 'osm_addresses_enriched')
    op.drop_column('file_catalog', 'osm_addresses_validated')
    op.drop_column('file_catalog', 'osm_validation_duration_seconds')
    op.drop_column('file_catalog', 'osm_validation_completed_at')
    op.drop_column('file_catalog', 'osm_validation_started_at')
    op.drop_column('file_catalog', 'osm_validation_execution_id')
    op.drop_column('file_catalog', 'osm_validation_status')
    op.drop_column('file_catalog', 'osm_enriched_file_path')
    op.drop_column('file_catalog', 'osm_validated_at')
