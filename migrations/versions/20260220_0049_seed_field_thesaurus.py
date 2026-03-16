"""Seed field thesaurus with handler-expected aliases

Revision ID: 20260220_0049_seed_field_thesaurus
Revises: 20260219_0048_rule_execution_runs
Create Date: 2026-02-20

Version marker only — actual seeding is handled by entrypoint.sh
(seed file 26-seed-platformdb-field-thesaurus.sql) which runs AFTER
migrations, ensuring parent groups from seed file 10 exist first.
"""

from alembic import op

revision = '20260220_0049_seed_field_thesaurus'
down_revision = '20260219_0048_rule_execution_runs'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # No-op: seeding is handled by docker/api/entrypoint.sh which runs
    # 26-seed-platformdb-field-thesaurus.sql after 10-seed-platformdb-column-aliases.sql
    pass


def downgrade() -> None:
    # Remove only the entries and groups added by this migration
    op.execute("""
        DELETE FROM column_alias_entries WHERE id LIKE 'ce100000-%';
        DELETE FROM column_alias_groups WHERE id IN (
            'ca000000-0000-0000-0001-000000000020',
            'ca000000-0000-0000-0001-000000000021',
            'ca000000-0000-0000-0001-000000000022',
            'ca000000-0000-0000-0001-000000000023',
            'ca000000-0000-0000-0001-000000000024'
        );
    """)
