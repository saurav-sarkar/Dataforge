"""Add severity column to notifications table

Modifies:
  - notifications: Adds severity column (VARCHAR(20), default 'info', NOT NULL)
    with CHECK constraint and index

Revision ID: 20260207_0026_add_notification_severity
Revises: 20260207_0025_add_notification_preferences
Create Date: 2026-02-07
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260207_0026_add_notification_severity'
down_revision = '20260207_0025_add_notification_preferences'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # =========================================================================
    # ADD severity COLUMN TO notifications TABLE
    # =========================================================================
    op.add_column('notifications', sa.Column(
        'severity', sa.String(20), nullable=False, server_default='info',
        comment='Notification severity: info, success, warning, error'
    ))

    # CHECK constraint — VARCHAR with allowed values (not native ENUM, safe to extend)
    op.create_check_constraint(
        'ck_notifications_severity',
        'notifications',
        "severity IN ('info', 'success', 'warning', 'error')"
    )

    # Index for filtering by severity
    op.create_index('idx_notifications_severity', 'notifications', ['severity'])


def downgrade() -> None:
    op.drop_index('idx_notifications_severity', table_name='notifications')
    op.drop_constraint('ck_notifications_severity', 'notifications', type_='check')
    op.drop_column('notifications', 'severity')
