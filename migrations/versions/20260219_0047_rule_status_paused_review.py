"""rule status PAUSED/REVIEW + source_table_id on rule_executions

Revision ID: 20260219_0047_rule_status_paused_review
Revises: 20260218_0046_file_promotions
Create Date: 2026-02-19

Expands rule status CHECK constraint to include PAUSED and REVIEW.
Adds source_table_id column to rule_executions for source table tracking.

NOTE: The original migration (0003) created the rules table via raw SQL,
so the CHECK constraint may not exist or may have a Postgres-generated name.
We dynamically find and drop it before recreating with the expanded values.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260219_0047_rule_status_paused_review'
down_revision: Union[str, None] = '20260218_0046_file_promotions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_status_check_constraints():
    """
    Dynamically find and drop ALL check constraints on rules.status.
    Handles both named (chk_rule_status) and Postgres-generated names.
    """
    conn = op.get_bind()
    rows = conn.execute(sa.text("""
        SELECT con.conname
        FROM pg_constraint con
        JOIN pg_class rel ON rel.oid = con.conrelid
        JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
        WHERE rel.relname = 'rules'
          AND nsp.nspname = 'public'
          AND con.contype = 'c'
          AND pg_get_constraintdef(con.oid) LIKE '%status%'
    """)).fetchall()

    for (conname,) in rows:
        print(f"  Dropping CHECK constraint: {conname}")
        op.drop_constraint(conname, 'rules', type_='check')


def upgrade() -> None:
    # 1. Drop any existing CHECK constraint on rules.status
    _drop_status_check_constraints()

    # Recreate with expanded values (PAUSED, REVIEW added)
    op.create_check_constraint(
        'chk_rule_status',
        'rules',
        "status IN ('DRAFT', 'ACTIVE', 'PAUSED', 'INACTIVE', 'REVIEW', 'DEPRECATED')"
    )

    # 2. Add source_table_id column to rule_executions (if not already present)
    conn = op.get_bind()
    col_exists = conn.execute(sa.text("""
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'rule_executions'
          AND column_name = 'source_table_id'
    """)).fetchone()

    if not col_exists:
        op.add_column(
            'rule_executions',
            sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=True)
        )
        op.create_index(
            'ix_rule_executions_source_table_id',
            'rule_executions',
            ['source_table_id']
        )


def downgrade() -> None:
    # Remove source_table_id index and column
    op.drop_index('ix_rule_executions_source_table_id', table_name='rule_executions')
    op.drop_column('rule_executions', 'source_table_id')

    # Revert CHECK constraint
    _drop_status_check_constraints()
    op.create_check_constraint(
        'chk_rule_status',
        'rules',
        "status IN ('DRAFT', 'ACTIVE', 'INACTIVE', 'DEPRECATED')"
    )
