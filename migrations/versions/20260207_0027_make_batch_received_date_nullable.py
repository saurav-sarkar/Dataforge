"""Make batch received_date nullable

Modifies:
  - batches: Changes received_date from NOT NULL to nullable
    (Batch is a label/grouping — dates are optional)

Revision ID: 20260207_0027_make_batch_received_date_nullable
Revises: 20260207_0026_add_notification_severity
Create Date: 2026-02-07
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260207_0027_make_batch_received_date_nullable'
down_revision = '20260207_0026_add_notification_severity'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('batches', 'received_date',
                    existing_type=sa.Date(),
                    nullable=True)


def downgrade() -> None:
    # Set any NULLs to today before making NOT NULL again
    op.execute("UPDATE batches SET received_date = CURRENT_DATE WHERE received_date IS NULL")
    op.alter_column('batches', 'received_date',
                    existing_type=sa.Date(),
                    nullable=False)
