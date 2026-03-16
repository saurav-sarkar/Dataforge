"""Column alias groups + decision override columns

Creates:
- column_alias_groups table (equivalence groups for column name mapping)
- column_alias_entries table (individual aliases within a group)
- Adds decision override columns to qualification_scores

Revision ID: 20260211_0041_column_aliases_and_decision_override
Revises: 20260211_0040_add_load_method_to_qualification_rules
Create Date: 2026-02-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260211_0041_column_aliases_and_decision_override'
down_revision = '20260211_0040_add_load_method_to_qualification_rules'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Column Alias Groups ────────────────────────────────────
    op.create_table(
        'column_alias_groups',
        sa.Column('id', postgresql.UUID(as_uuid=False), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('group_name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('group_name', name='uq_column_alias_group_name'),
    )
    op.create_index('ix_column_alias_groups_created_at', 'column_alias_groups', ['created_at'])

    # ── Column Alias Entries ───────────────────────────────────
    op.create_table(
        'column_alias_entries',
        sa.Column('id', postgresql.UUID(as_uuid=False), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column('col_name', sa.String(200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['group_id'], ['column_alias_groups.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('group_id', 'col_name', name='uq_alias_entry_group_col'),
    )
    op.create_index('ix_column_alias_entries_group_id', 'column_alias_entries', ['group_id'])
    op.create_index('ix_column_alias_entries_created_at', 'column_alias_entries', ['created_at'])
    # Functional index for fast case-insensitive lookup
    op.execute(
        'CREATE INDEX ix_column_alias_entries_col_name_lower '
        'ON column_alias_entries (lower(col_name))'
    )

    # ── Decision Override columns on qualification_scores ──────
    op.add_column('qualification_scores', sa.Column(
        'decision_override', sa.String(30), nullable=True,
    ))
    op.add_column('qualification_scores', sa.Column(
        'decision_override_reason', sa.Text(), nullable=True,
    ))
    op.add_column('qualification_scores', sa.Column(
        'decision_overridden_by', sa.String(200), nullable=True,
    ))
    op.add_column('qualification_scores', sa.Column(
        'decision_overridden_at', sa.DateTime(timezone=True), nullable=True,
    ))
    op.create_index(
        'ix_qualification_scores_decision_override',
        'qualification_scores',
        ['decision_override'],
    )


def downgrade() -> None:
    # ── Remove decision override columns ───────────────────────
    op.drop_index('ix_qualification_scores_decision_override', table_name='qualification_scores')
    op.drop_column('qualification_scores', 'decision_overridden_at')
    op.drop_column('qualification_scores', 'decision_overridden_by')
    op.drop_column('qualification_scores', 'decision_override_reason')
    op.drop_column('qualification_scores', 'decision_override')

    # ── Drop alias tables ──────────────────────────────────────
    op.execute('DROP INDEX IF EXISTS ix_column_alias_entries_col_name_lower')
    op.drop_index('ix_column_alias_entries_created_at', table_name='column_alias_entries')
    op.drop_index('ix_column_alias_entries_group_id', table_name='column_alias_entries')
    op.drop_table('column_alias_entries')
    op.drop_index('ix_column_alias_groups_created_at', table_name='column_alias_groups')
    op.drop_table('column_alias_groups')
