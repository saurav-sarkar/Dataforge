"""Add mentions, shoutouts, and shoutout_reactions tables

Creates:
- mentions: Platform-wide @mention tracking
- shoutouts: Team recognition messages
- shoutout_reactions: Reaction tracking for shoutouts
- Enables pg_trgm extension for fuzzy mention search

Revision ID: 20260209_0035_add_mentions_and_shoutouts
Revises: 20260209_0034_add_teams_integration_tables
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers
revision = '20260209_0035_add_mentions_and_shoutouts'
down_revision = '20260209_0034_add_teams_integration_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pg_trgm for fuzzy @mention autocomplete
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # ── mentions ─────────────────────────────────────────────
    op.create_table(
        'mentions',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        # Who mentioned whom
        sa.Column('mentioner_id', UUID(as_uuid=False),
                  sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('mentioned_user_id', UUID(as_uuid=False),
                  sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=False, index=True),

        # Source context
        sa.Column('source_module', sa.String(50), nullable=False,
                  comment='files, mapping, governance, shoutouts, etc.'),
        sa.Column('source_entity_type', sa.String(50), nullable=False,
                  comment='project, wave, file, mapping, sign_off, etc.'),
        sa.Column('source_entity_id', UUID(as_uuid=False), nullable=True),
        sa.Column('source_field', sa.String(100), nullable=True,
                  comment='comment, notes, status_update, etc.'),

        # Content
        sa.Column('text_excerpt', sa.Text, nullable=True,
                  comment='~100 chars surrounding the mention'),
        sa.Column('mention_offset', sa.Integer, nullable=True),
        sa.Column('mention_length', sa.Integer, nullable=True),

        # Deep link
        sa.Column('deep_link_url', sa.String(500), nullable=True),

        # Notification reference
        sa.Column('notification_id', UUID(as_uuid=False),
                  sa.ForeignKey('notifications.id', ondelete='SET NULL'),
                  nullable=True),
        sa.Column('teams_message_id', sa.String(255), nullable=True),

        # Read tracking
        sa.Column('is_read', sa.Boolean, nullable=False,
                  server_default='false'),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),

        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()"), index=True),
    )
    op.create_index('ix_mentions_source_entity',
                    'mentions', ['source_module', 'source_entity_id'])
    op.create_index('ix_mentions_unread',
                    'mentions', ['mentioned_user_id', 'is_read'],
                    postgresql_where=sa.text("is_read = false"))

    # ── shoutouts ────────────────────────────────────────────
    op.create_table(
        'shoutouts',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        sa.Column('sender_id', UUID(as_uuid=False),
                  sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('recipient_id', UUID(as_uuid=False),
                  sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=False, index=True),

        # Content
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('message_mentions', JSONB, nullable=True,
                  comment='Parsed mention tokens from message'),
        sa.Column('category', sa.String(50), nullable=False,
                  server_default='teamwork',
                  comment='teamwork, innovation, quality, delivery, mentorship'),

        # Scope
        sa.Column('project_id', UUID(as_uuid=False),
                  sa.ForeignKey('projects.id', ondelete='SET NULL'),
                  nullable=True),
        sa.Column('wave_id', UUID(as_uuid=False),
                  sa.ForeignKey('waves.id', ondelete='SET NULL'),
                  nullable=True),

        # Visibility & source
        sa.Column('visibility', sa.String(20), nullable=False,
                  server_default='public',
                  comment='public, private, team'),
        sa.Column('source', sa.String(20), nullable=False,
                  server_default='dataforge',
                  comment='dataforge or teams'),
        sa.Column('teams_message_id', sa.String(255), nullable=True),

        # Engagement
        sa.Column('reaction_count', sa.Integer, nullable=False,
                  server_default='0'),
        sa.Column('is_pinned', sa.Boolean, nullable=False,
                  server_default='false'),

        # Audit
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()"), index=True),
    )
    op.create_index('ix_shoutouts_project', 'shoutouts', ['project_id'])

    # ── shoutout_reactions ───────────────────────────────────
    op.create_table(
        'shoutout_reactions',
        sa.Column('id', UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),

        sa.Column('shoutout_id', UUID(as_uuid=False),
                  sa.ForeignKey('shoutouts.id', ondelete='CASCADE'),
                  nullable=False),
        sa.Column('user_id', UUID(as_uuid=False),
                  sa.ForeignKey('users.id', ondelete='CASCADE'),
                  nullable=False),
        sa.Column('reaction_type', sa.String(20), nullable=False,
                  server_default='like'),

        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),

        sa.UniqueConstraint('shoutout_id', 'user_id',
                            name='uq_shoutout_reaction_user'),
    )
    op.create_index('ix_shoutout_reactions_shoutout',
                    'shoutout_reactions', ['shoutout_id'])


def downgrade() -> None:
    op.drop_table('shoutout_reactions')
    op.drop_table('shoutouts')
    op.drop_table('mentions')
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
