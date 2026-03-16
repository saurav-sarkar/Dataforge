"""Add in-app notification tracking fields

Revision ID: 20260205_0023_add_notification_inapp_fields
Revises: 20260205_0022_add_project_cancellation_fields
Create Date: 2026-02-05

Adds is_read, read_at, read_by, priority, action_url, icon columns
to the existing notifications table to support the in-app notification bell.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260205_0023_add_notification_inapp_fields'
down_revision = '20260205_0022_add_project_cancellation_fields'  # chains after cancellation migration
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add in-app tracking columns to notifications table
    op.add_column('notifications', sa.Column(
        'is_read', sa.Boolean(), nullable=False, server_default='false',
        comment='Whether the notification has been read by the recipient'
    ))
    op.add_column('notifications', sa.Column(
        'read_at', sa.DateTime(timezone=True), nullable=True,
        comment='Timestamp when notification was read'
    ))
    op.add_column('notifications', sa.Column(
        'read_by', sa.String(100), nullable=True,
        comment='User who read the notification'
    ))
    op.add_column('notifications', sa.Column(
        'priority', sa.String(20), nullable=False, server_default='normal',
        comment='Notification priority: low, normal, high, urgent'
    ))
    op.add_column('notifications', sa.Column(
        'action_url', sa.String(500), nullable=True,
        comment='Frontend route to navigate to on click'
    ))
    op.add_column('notifications', sa.Column(
        'icon', sa.String(50), nullable=False, server_default='info',
        comment='Material/Lucide icon name for display'
    ))
    op.add_column('notifications', sa.Column(
        'title', sa.String(200), nullable=True,
        comment='Short notification title for bell dropdown'
    ))
    op.add_column('notifications', sa.Column(
        'decision_id', sa.UUID(), nullable=True,
        comment='FK to associated decision if applicable'
    ))

    # Add indexes for efficient notification queries
    op.create_index(
        'idx_notifications_is_read', 'notifications', ['is_read'],
        postgresql_where=sa.text("is_read = false")
    )
    op.create_index(
        'idx_notifications_priority', 'notifications', ['priority']
    )

    # Add FK for decision_id
    op.create_foreign_key(
        'fk_notifications_decision',
        'notifications', 'decisions',
        ['decision_id'], ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_notifications_decision', 'notifications', type_='foreignkey')
    op.drop_index('idx_notifications_priority', table_name='notifications')
    op.drop_index('idx_notifications_is_read', table_name='notifications')
    op.drop_column('notifications', 'decision_id')
    op.drop_column('notifications', 'title')
    op.drop_column('notifications', 'icon')
    op.drop_column('notifications', 'action_url')
    op.drop_column('notifications', 'priority')
    op.drop_column('notifications', 'read_by')
    op.drop_column('notifications', 'read_at')
    op.drop_column('notifications', 'is_read')
