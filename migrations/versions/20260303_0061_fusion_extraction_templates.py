"""Create fusion_extraction_templates table.

Phase 6 of Reference Data Framework:
BIP SQL extraction templates for pulling Oracle Fusion data via DFMiner
into the 31 ref_fusion_* tables.

Revision ID: 20260303_0061_fusion_extraction_templates
Revises: 20260303_0060_crosswalk_mapping_tables
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '20260303_0061_fusion_extraction_templates'
down_revision = '20260303_0060_crosswalk_mapping_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'fusion_extraction_templates',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('object_name', sa.String(100), nullable=False,
                   comment='e.g. BUSINESS_UNIT, LEDGER, CODE_SET'),
        sa.Column('object_category', sa.String(50), nullable=False,
                   comment='ENTERPRISE_STRUCTURE, FINANCIALS, HCM, etc.'),
        sa.Column('display_name', sa.String(200), nullable=False,
                   comment='Human-readable name'),
        sa.Column('description', sa.Text(), nullable=True,
                   comment='What this template extracts'),
        sa.Column('bip_sql_template', sa.Text(), nullable=False,
                   comment='BIP SQL query (may contain {snapshot_date} placeholders)'),
        sa.Column('source_tables', JSONB(), nullable=True,
                   comment='Oracle source tables/views used'),
        sa.Column('column_mapping', JSONB(), nullable=False,
                   comment='Maps BIP result columns to ref_fusion_* columns'),
        sa.Column('natural_keys', JSONB(), nullable=False,
                   comment='Columns forming the natural key for dedup'),
        sa.Column('target_table', sa.String(200), nullable=False,
                   comment='Target ref_fusion_* table name'),
        sa.Column('target_model', sa.String(100), nullable=False,
                   comment='SQLAlchemy model class name'),
        sa.Column('conflict_columns', JSONB(), nullable=False,
                   comment='UC columns for ON CONFLICT'),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0',
                   comment='Sort order within category'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true',
                   comment='Soft disable'),
        sa.Column('bip_service', sa.String(20), nullable=False, server_default='FSCM',
                   comment='BIP pod: FSCM, HCM, CRM'),
        sa.Column('estimated_rows', sa.String(20), nullable=True,
                   comment='Expected magnitude: LOW, MEDIUM, HIGH'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                   server_default=sa.func.now()),
    )

    # Unique constraint
    op.create_unique_constraint(
        'uq_fusion_extraction_template_object_name',
        'fusion_extraction_templates',
        ['object_name'],
    )

    # Indexes
    op.create_index(
        'ix_fusion_extraction_template_category',
        'fusion_extraction_templates',
        ['object_category'],
    )
    op.create_index(
        'ix_fusion_extraction_template_active',
        'fusion_extraction_templates',
        ['is_active'],
    )
    op.create_index(
        'ix_fusion_extraction_template_bip_service',
        'fusion_extraction_templates',
        ['bip_service'],
    )


def downgrade() -> None:
    op.drop_index('ix_fusion_extraction_template_bip_service', table_name='fusion_extraction_templates')
    op.drop_index('ix_fusion_extraction_template_active', table_name='fusion_extraction_templates')
    op.drop_index('ix_fusion_extraction_template_category', table_name='fusion_extraction_templates')
    op.drop_constraint('uq_fusion_extraction_template_object_name', 'fusion_extraction_templates', type_='unique')
    op.drop_table('fusion_extraction_templates')
