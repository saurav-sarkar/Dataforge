"""Add project_id to oracle_fusion_endpoints and oracle_api_configs.

Scopes endpoints and API configs to specific projects.
Existing rows keep project_id=NULL (global/unscoped).

Revision ID: 20260208_0031_add_project_id_to_oracle_endpoints_and_configs
Revises: 20260208_0030_fix_governance_enum_values
Create Date: 2026-02-08
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '20260208_0031_add_project_id_to_oracle_endpoints_and_configs'
down_revision = '20260208_0030_fix_governance_enum_values'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- oracle_fusion_endpoints ---
    op.add_column(
        'oracle_fusion_endpoints',
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    )
    op.create_index('ix_oracle_fusion_endpoints_project_id', 'oracle_fusion_endpoints', ['project_id'])
    op.create_index(
        'ix_oracle_fusion_endpoints_project_entity',
        'oracle_fusion_endpoints',
        ['project_id', 'entity_type_id']
    )

    # --- oracle_api_configs ---
    op.add_column(
        'oracle_api_configs',
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    )
    op.create_index('ix_oracle_api_configs_project_id', 'oracle_api_configs', ['project_id'])


def downgrade() -> None:
    # --- oracle_api_configs ---
    op.drop_index('ix_oracle_api_configs_project_id', table_name='oracle_api_configs')
    op.drop_column('oracle_api_configs', 'project_id')

    # --- oracle_fusion_endpoints ---
    op.drop_index('ix_oracle_fusion_endpoints_project_entity', table_name='oracle_fusion_endpoints')
    op.drop_index('ix_oracle_fusion_endpoints_project_id', table_name='oracle_fusion_endpoints')
    op.drop_column('oracle_fusion_endpoints', 'project_id')
