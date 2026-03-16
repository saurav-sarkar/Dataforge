"""Add rule_execution_runs table + run_id/group_code on rule_executions

Revision ID: 20260219_0048_rule_execution_runs
Revises: 20260219_0047_rule_status_paused_review
Create Date: 2026-02-19

Adds:
  - rule_execution_runs table (parent for each execution attempt)
  - run_id FK on rule_executions (links to parent run)
  - group_code on rule_executions (tracks which category group)

This enables:
  - Group-level checkpoint/resume on failure
  - User-initiated retry of failed runs
  - Proper execution history with run context
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260219_0048_rule_execution_runs'
down_revision: Union[str, None] = '20260219_0047_rule_status_paused_review'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create rule_execution_runs table
    op.create_table(
        'rule_execution_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False, server_default='CUSTOMER'),
        sa.Column('rule_codes', postgresql.JSONB, nullable=True),
        sa.Column('executed_by', sa.String(255), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='RUNNING'),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('total_groups', sa.Integer, server_default='0'),
        sa.Column('groups_completed', sa.Integer, server_default='0'),
        sa.Column('total_rules', sa.Integer, server_default='0'),
        sa.Column('total_rows', sa.Integer, server_default='0'),
        sa.Column('duration_ms', sa.Integer, nullable=True),
        sa.Column('celery_task_id', sa.String(255), nullable=True),
        sa.Column('retry_count', sa.Integer, server_default='0'),
        sa.Column('retry_of_run_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()')),
    )

    # Indexes for common queries
    op.create_index('ix_rule_execution_runs_source_table_id', 'rule_execution_runs', ['source_table_id'])
    op.create_index('ix_rule_execution_runs_project_id', 'rule_execution_runs', ['project_id'])
    op.create_index('ix_rule_execution_runs_status', 'rule_execution_runs', ['status'])
    op.create_index('ix_rule_execution_runs_celery_task_id', 'rule_execution_runs', ['celery_task_id'])

    # 2. Add run_id FK to rule_executions
    op.add_column(
        'rule_executions',
        sa.Column('run_id', postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        'fk_rule_executions_run_id',
        'rule_executions', 'rule_execution_runs',
        ['run_id'], ['id'],
        ondelete='CASCADE',
    )
    op.create_index('ix_rule_executions_run_id', 'rule_executions', ['run_id'])

    # 3. Add group_code to rule_executions (for checkpoint tracking)
    op.add_column(
        'rule_executions',
        sa.Column('group_code', sa.String(100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('rule_executions', 'group_code')
    op.drop_constraint('fk_rule_executions_run_id', 'rule_executions', type_='foreignkey')
    op.drop_index('ix_rule_executions_run_id', table_name='rule_executions')
    op.drop_column('rule_executions', 'run_id')
    op.drop_index('ix_rule_execution_runs_celery_task_id', table_name='rule_execution_runs')
    op.drop_index('ix_rule_execution_runs_status', table_name='rule_execution_runs')
    op.drop_index('ix_rule_execution_runs_project_id', table_name='rule_execution_runs')
    op.drop_index('ix_rule_execution_runs_source_table_id', table_name='rule_execution_runs')
    op.drop_table('rule_execution_runs')
