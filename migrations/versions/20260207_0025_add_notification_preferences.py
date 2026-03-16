"""Add notification_preferences table

Creates:
  - notification_preferences: User-level notification delivery settings

Revision ID: 20260207_0025_add_notification_preferences
Revises: 20260205_0024_wave_assignments
Create Date: 2026-02-07
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers
revision = '20260207_0025_add_notification_preferences'
down_revision = '20260205_0024_wave_assignments'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # =========================================================================
    # CREATE notification_preferences TABLE
    # =========================================================================
    op.create_table(
        'notification_preferences',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', UUID(as_uuid=False), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('in_app_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('email_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('slack_enabled', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('quiet_hours_start', sa.Time(), nullable=True),
        sa.Column('quiet_hours_end', sa.Time(), nullable=True),
        sa.Column('event_overrides', JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # Unique constraint: one preferences row per user
    op.create_unique_constraint(
        'uq_notification_preferences_user_id',
        'notification_preferences',
        ['user_id']
    )

    # Index on user_id for FK lookups
    op.create_index('ix_notification_preferences_user_id', 'notification_preferences', ['user_id'])


def downgrade() -> None:
    op.drop_index('ix_notification_preferences_user_id', table_name='notification_preferences')
    op.drop_constraint('uq_notification_preferences_user_id', 'notification_preferences', type_='unique')
    op.drop_table('notification_preferences')
