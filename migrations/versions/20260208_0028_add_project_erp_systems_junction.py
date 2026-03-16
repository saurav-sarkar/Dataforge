"""Add project_erp_systems junction table for multi-target-system support.

Revision ID: 20260208_0028_add_project_erp_systems_junction
Revises: 20260207_0027_make_batch_received_date_nullable
Create Date: 2026-02-08
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers
revision = '20260208_0028_add_project_erp_systems_junction'
down_revision = '20260207_0027_make_batch_received_date_nullable'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'project_erp_systems',
        sa.Column('id', UUID(as_uuid=False), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', UUID(as_uuid=False), nullable=False),
        sa.Column('erp_system_id', UUID(as_uuid=False), nullable=False),
        sa.Column('is_primary', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['erp_system_id'], ['erp_systems.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('project_id', 'erp_system_id', name='uq_project_erp_system'),
    )
    op.create_index('ix_project_erp_systems_project_id', 'project_erp_systems', ['project_id'])
    op.create_index('ix_project_erp_systems_erp_system_id', 'project_erp_systems', ['erp_system_id'])


def downgrade() -> None:
    op.drop_index('ix_project_erp_systems_erp_system_id', table_name='project_erp_systems')
    op.drop_index('ix_project_erp_systems_project_id', table_name='project_erp_systems')
    op.drop_table('project_erp_systems')
