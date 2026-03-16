"""Add assigned_to and assigned_at columns to decisions table.

Revision ID: 20260208_0029_add_decision_assigned_columns
Revises: 20260208_0028_add_project_erp_systems_junction
Create Date: 2026-02-08
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260208_0029_add_decision_assigned_columns'
down_revision = '20260208_0028_add_project_erp_systems_junction'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('decisions', sa.Column('assigned_to', sa.String(100), nullable=True))
    op.add_column('decisions', sa.Column('assigned_at', sa.DateTime(), nullable=True))
    op.create_index('ix_decisions_assigned_to', 'decisions', ['assigned_to'])


def downgrade() -> None:
    op.drop_index('ix_decisions_assigned_to', table_name='decisions')
    op.drop_column('decisions', 'assigned_at')
    op.drop_column('decisions', 'assigned_to')
