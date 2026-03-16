"""Add project cancellation governance fields

Revision ID: 20260205_0022_add_project_cancellation_fields
Revises: 20260202_0021_create_system_settings
Create Date: 2026-02-05

Adds cancelled_at, cancelled_by, cancellation_reason to projects table
to support the 24-hour cooling-off governance workflow.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260205_0022_add_project_cancellation_fields'
down_revision = '20260202_0021_create_system_settings'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add cancellation tracking columns to projects table
    op.add_column('projects', sa.Column(
        'cancelled_at', sa.DateTime(timezone=True), nullable=True,
        comment='Timestamp when project was cancelled - reference for 24h cooldown'
    ))
    op.add_column('projects', sa.Column(
        'cancelled_by', sa.String(100), nullable=True,
        comment='User who initiated the cancellation'
    ))
    op.add_column('projects', sa.Column(
        'cancellation_reason', sa.Text(), nullable=True,
        comment='Reason provided for cancellation'
    ))
    op.add_column('projects', sa.Column(
        'deletion_decision_id', sa.UUID(), nullable=True,
        comment='FK to the auto-created PROJECT_DELETION decision'
    ))

    # Add index for efficient queries on cancelled projects
    op.create_index(
        'idx_projects_cancelled_at', 'projects', ['cancelled_at'],
        postgresql_where=sa.text("cancelled_at IS NOT NULL")
    )

    # Add FK constraint for deletion_decision_id
    op.create_foreign_key(
        'fk_projects_deletion_decision',
        'projects', 'decisions',
        ['deletion_decision_id'], ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_projects_deletion_decision', 'projects', type_='foreignkey')
    op.drop_index('idx_projects_cancelled_at', table_name='projects')
    op.drop_column('projects', 'deletion_decision_id')
    op.drop_column('projects', 'cancellation_reason')
    op.drop_column('projects', 'cancelled_by')
    op.drop_column('projects', 'cancelled_at')
