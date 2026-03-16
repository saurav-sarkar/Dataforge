"""Seed MAP_GLOBAL rule scope for AI-generated mapping rules.

Revision ID: 20260227_0056_mapping_rule_scope
Revises: 20260226_0055_mapping_ai_and_rules
"""
import os

from alembic import op
import sqlalchemy as sa

revision = '20260227_0056_mapping_rule_scope'
down_revision = '20260226_0055_mapping_ai_and_rules'
branch_labels = None
depends_on = None


def upgrade() -> None:
    seed_dir = os.path.join(os.path.dirname(__file__), '..', 'seed_data')
    seed_file = os.path.join(seed_dir, '28-seed-mapping-rule-scope.sql')

    if os.path.exists(seed_file):
        with open(seed_file, 'r', encoding='utf-8') as f:
            sql = f.read()
        for statement in sql.split(';'):
            cleaned = statement.strip()
            if cleaned and not cleaned.startswith('--'):
                op.execute(sa.text(cleaned))


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM rule_scopes WHERE scope_code = 'MAP_GLOBAL'")
    )
