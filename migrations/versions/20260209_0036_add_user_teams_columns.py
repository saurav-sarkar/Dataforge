"""Add Teams-related columns to users and notification_preferences

Alters:
- users: 12 new columns for Microsoft identity & presence
- notification_preferences: 5 new columns for Teams delivery settings
- Trigram indexes on users for fuzzy @mention autocomplete

Revision ID: 20260209_0036_add_user_teams_columns
Revises: 20260209_0035_add_mentions_and_shoutouts
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260209_0036_add_user_teams_columns'
down_revision = '20260209_0035_add_mentions_and_shoutouts'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── users table extensions ───────────────────────────────
    # Microsoft Entra ID identity
    op.add_column('users', sa.Column(
        'ms_entra_oid', sa.String(36), nullable=True, unique=True,
        comment='Entra ID Object ID'))
    op.add_column('users', sa.Column(
        'ms_teams_user_id', sa.String(255), nullable=True,
        comment='Teams-specific user ID'))
    op.add_column('users', sa.Column(
        'ms_tenant_id', sa.String(36), nullable=True))

    # Microsoft profile fields
    op.add_column('users', sa.Column(
        'ms_display_name', sa.String(200), nullable=True))
    op.add_column('users', sa.Column(
        'ms_job_title', sa.String(200), nullable=True))
    op.add_column('users', sa.Column(
        'ms_department', sa.String(200), nullable=True))
    op.add_column('users', sa.Column(
        'ms_office_location', sa.String(200), nullable=True))
    op.add_column('users', sa.Column(
        'ms_presence_status', sa.String(20), nullable=True,
        comment='Last known Teams presence'))

    # Sync & auth
    op.add_column('users', sa.Column(
        'ms_last_synced_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column(
        'auth_provider', sa.String(20), nullable=True,
        server_default='local',
        comment='local, auth0, or microsoft'))
    op.add_column('users', sa.Column(
        'ms_refresh_token_enc', sa.Text, nullable=True,
        comment='Fernet-encrypted refresh token'))

    # Mention handle (for @mention resolution)
    op.add_column('users', sa.Column(
        'mention_handle', sa.String(100), nullable=True, unique=True,
        comment='Preferred @mention handle'))

    # Indexes
    op.create_index('ix_users_ms_entra_oid', 'users', ['ms_entra_oid'])
    op.create_index('ix_users_auth_provider', 'users', ['auth_provider'])
    op.create_index('ix_users_mention_handle', 'users', ['mention_handle'])

    # Trigram indexes for fuzzy @mention autocomplete
    # (pg_trgm was enabled in migration _0035)
    op.execute("""
        CREATE INDEX ix_users_username_trgm
        ON users USING gin (username gin_trgm_ops)
    """)
    op.execute("""
        CREATE INDEX ix_users_full_name_trgm
        ON users USING gin (full_name gin_trgm_ops)
    """)
    op.execute("""
        CREATE INDEX ix_users_mention_handle_trgm
        ON users USING gin (mention_handle gin_trgm_ops)
    """)

    # ── notification_preferences extensions ──────────────────
    op.add_column('notification_preferences', sa.Column(
        'teams_enabled', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('notification_preferences', sa.Column(
        'teams_personal_chat', sa.Boolean, nullable=False, server_default='true'))
    op.add_column('notification_preferences', sa.Column(
        'teams_activity_feed', sa.Boolean, nullable=False, server_default='true'))
    op.add_column('notification_preferences', sa.Column(
        'teams_mention_notify', sa.Boolean, nullable=False, server_default='true'))
    op.add_column('notification_preferences', sa.Column(
        'teams_quiet_hours_override', sa.Boolean, nullable=False,
        server_default='false'))


def downgrade() -> None:
    # notification_preferences
    op.drop_column('notification_preferences', 'teams_quiet_hours_override')
    op.drop_column('notification_preferences', 'teams_mention_notify')
    op.drop_column('notification_preferences', 'teams_activity_feed')
    op.drop_column('notification_preferences', 'teams_personal_chat')
    op.drop_column('notification_preferences', 'teams_enabled')

    # Trigram indexes
    op.execute("DROP INDEX IF EXISTS ix_users_mention_handle_trgm")
    op.execute("DROP INDEX IF EXISTS ix_users_full_name_trgm")
    op.execute("DROP INDEX IF EXISTS ix_users_username_trgm")

    # users columns
    op.drop_index('ix_users_mention_handle', 'users')
    op.drop_index('ix_users_auth_provider', 'users')
    op.drop_index('ix_users_ms_entra_oid', 'users')

    op.drop_column('users', 'mention_handle')
    op.drop_column('users', 'ms_refresh_token_enc')
    op.drop_column('users', 'auth_provider')
    op.drop_column('users', 'ms_last_synced_at')
    op.drop_column('users', 'ms_presence_status')
    op.drop_column('users', 'ms_office_location')
    op.drop_column('users', 'ms_department')
    op.drop_column('users', 'ms_job_title')
    op.drop_column('users', 'ms_display_name')
    op.drop_column('users', 'ms_tenant_id')
    op.drop_column('users', 'ms_teams_user_id')
    op.drop_column('users', 'ms_entra_oid')
