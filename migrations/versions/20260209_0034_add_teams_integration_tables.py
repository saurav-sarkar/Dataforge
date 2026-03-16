"""Add Teams integration tables

Creates:
- teams_config: Azure AD credentials, sync settings, last sync state
- teams_role_mappings: Entra ID group → DataForge role mapping
- teams_channel_mappings: Project → Teams channel links

Revision ID: 20260209_0034_add_teams_integration_tables
Revises: 20260209_0033_add_discovery_tables_and_seed_data
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers
revision = '20260209_0034_add_teams_integration_tables'
down_revision = '20260209_0033_add_discovery_tables_and_seed_data'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── teams_config ─────────────────────────────────────────
    op.create_table(
        'teams_config',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        # Azure AD / Entra ID credentials
        sa.Column('tenant_id', sa.String(36), nullable=False),
        sa.Column('client_id', sa.String(100), nullable=False),
        sa.Column('client_secret_enc', sa.Text, nullable=False,
                  comment='Fernet-encrypted client secret'),

        # Bot Framework
        sa.Column('bot_id', sa.String(100), nullable=True),
        sa.Column('bot_secret_enc', sa.Text, nullable=True,
                  comment='Fernet-encrypted bot secret'),

        # Sync settings
        sa.Column('sync_scope', sa.String(50), nullable=False,
                  server_default='all',
                  comment='all | security_groups | attribute_filter'),
        sa.Column('sync_filter', sa.Text, nullable=True,
                  comment='Entra filter expression when scope != all'),
        sa.Column('auto_provision', sa.Boolean, nullable=False,
                  server_default='true'),
        sa.Column('deactivation_policy', sa.String(50), nullable=False,
                  server_default='flag_for_review',
                  comment='auto_deactivate | flag_for_review'),
        sa.Column('default_role_code', sa.String(50), nullable=False,
                  server_default='VIEWER'),
        sa.Column('mention_handle_strategy', sa.String(50), nullable=False,
                  server_default='upn_prefix',
                  comment='upn_prefix | display_name | custom_field'),
        sa.Column('sync_schedule', sa.String(50), nullable=False,
                  server_default='*/15 * * * *'),

        # Last sync state
        sa.Column('last_full_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_delta_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delta_link', sa.Text, nullable=True,
                  comment='@odata.deltaLink for incremental sync'),
        sa.Column('last_sync_status', sa.String(50), nullable=True),
        sa.Column('last_sync_error', sa.Text, nullable=True),
        sa.Column('last_sync_user_count', sa.Integer, nullable=True),

        # Status
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),

        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
    )

    # ── teams_role_mappings ──────────────────────────────────
    op.create_table(
        'teams_role_mappings',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        sa.Column('entra_group_id', sa.String(36), nullable=False,
                  comment='Entra ID security group Object ID'),
        sa.Column('entra_group_name', sa.String(200), nullable=False,
                  comment='Cached display name'),

        sa.Column('dataforge_role_id', UUID(as_uuid=False),
                  sa.ForeignKey('roles.id', ondelete='CASCADE'),
                  nullable=False),

        # Optional scope
        sa.Column('project_scope', UUID(as_uuid=False),
                  sa.ForeignKey('projects.id', ondelete='CASCADE'),
                  nullable=True),
        sa.Column('wave_scope', UUID(as_uuid=False),
                  sa.ForeignKey('waves.id', ondelete='CASCADE'),
                  nullable=True),

        sa.Column('priority', sa.Integer, nullable=False, server_default='0',
                  comment='Higher priority wins on conflict'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('auto_revoke', sa.Boolean, nullable=False, server_default='true',
                  comment='Revoke role when user leaves Entra group'),

        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
    )
    op.create_index('ix_teams_role_mappings_entra_group',
                    'teams_role_mappings', ['entra_group_id'])
    op.create_index('ix_teams_role_mappings_role',
                    'teams_role_mappings', ['dataforge_role_id'])

    # ── teams_channel_mappings ───────────────────────────────
    op.create_table(
        'teams_channel_mappings',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        sa.Column('project_id', UUID(as_uuid=False),
                  sa.ForeignKey('projects.id', ondelete='CASCADE'),
                  nullable=False),

        sa.Column('channel_type', sa.String(50), nullable=False,
                  server_default='project',
                  comment='project | alert'),
        sa.Column('teams_team_id', sa.String(255), nullable=False),
        sa.Column('teams_channel_id', sa.String(255), nullable=False),
        sa.Column('teams_channel_name', sa.String(200), nullable=True),

        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),

        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
    )
    op.create_index('ix_teams_channel_mappings_project',
                    'teams_channel_mappings', ['project_id'])
    op.create_unique_constraint(
        'uq_teams_channel_project_type',
        'teams_channel_mappings',
        ['project_id', 'channel_type'],
    )


def downgrade() -> None:
    op.drop_table('teams_channel_mappings')
    op.drop_table('teams_role_mappings')
    op.drop_table('teams_config')
