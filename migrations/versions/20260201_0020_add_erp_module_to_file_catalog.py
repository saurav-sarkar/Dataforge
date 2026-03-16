"""Add erp_module_id to file_catalog table

Revision ID: 20260201_0020_add_erp_module_to_file_catalog
Revises: 20260131_0019_mapping_execution
Create Date: 2026-02-01

Description:
    Adds erp_module_id foreign key to file_catalog table to enable direct
    relationship between files and ERP modules. This allows filtering files
    by ERP module without having to traverse through entity_type.
    
Changes:
    - Add erp_module_id column to file_catalog (nullable, FK to erp_modules.id)
    - Add index for erp_module_id
    - Add denormalized erp_module_name column for query performance
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260201_0020_add_erp_module_to_file_catalog'
down_revision = '20260131_0019_mapping_execution'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ==========================================================================
    # Add erp_module_id column to file_catalog
    # ==========================================================================
    op.add_column(
        'file_catalog',
        sa.Column(
            'erp_module_id',
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey('erp_modules.id', ondelete='SET NULL'),
            nullable=True,
            comment='Target ERP module for this file'
        )
    )
    
    # Add index for efficient queries by ERP module
    op.create_index(
        'ix_file_catalog_erp_module_id',
        'file_catalog',
        ['erp_module_id']
    )
    
    # ==========================================================================
    # Add denormalized erp_module_name for query performance
    # ==========================================================================
    op.add_column(
        'file_catalog',
        sa.Column(
            'erp_module_name',
            sa.String(255),
            nullable=True,
            comment='Denormalized ERP module name'
        )
    )
    
    # ==========================================================================
    # Backfill erp_module_id from entity_type where possible
    # ==========================================================================
    op.execute("""
        UPDATE file_catalog fc
        SET 
            erp_module_id = et.erp_module_id,
            erp_module_name = em.module_name
        FROM entity_types et
        LEFT JOIN erp_modules em ON et.erp_module_id = em.id
        WHERE fc.entity_type_id = et.id
        AND fc.erp_module_id IS NULL
        AND et.erp_module_id IS NOT NULL
    """)
    
    print("✅ Migration 0020: Added erp_module_id to file_catalog table")


def downgrade() -> None:
    # Drop the index first
    op.drop_index('ix_file_catalog_erp_module_id', table_name='file_catalog')
    
    # Drop the columns
    op.drop_column('file_catalog', 'erp_module_name')
    op.drop_column('file_catalog', 'erp_module_id')
    
    print("✅ Migration 0020: Removed erp_module_id from file_catalog table")
