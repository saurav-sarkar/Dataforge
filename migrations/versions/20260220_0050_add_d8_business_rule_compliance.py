"""Add d8_business_rule_compliance column to qualification_scores

Revision ID: 20260220_0050_add_d8_business_rule
Revises: 20260220_0049_seed_field_thesaurus
Create Date: 2026-02-20

"""

import sqlalchemy as sa
from alembic import op

revision = '20260220_0050_add_d8_business_rule'
down_revision = '20260220_0049_seed_field_thesaurus'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'qualification_scores',
        sa.Column('d8_business_rule_compliance', sa.Numeric(7, 4), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('qualification_scores', 'd8_business_rule_compliance')
