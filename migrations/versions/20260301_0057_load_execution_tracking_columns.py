"""Add load_table_id, mapping_id, record_filter to oracle_fusion_load_executions.

Revision ID: 20260301_0057_load_execution_tracking_columns
Revises: 20260227_0056_mapping_rule_scope
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260301_0057_load_execution_tracking_columns'
down_revision = '20260227_0056_mapping_rule_scope'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'oracle_fusion_load_executions',
        sa.Column('load_table_id', sa.String(255), nullable=True),
    )
    op.add_column(
        'oracle_fusion_load_executions',
        sa.Column('mapping_id', postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        'oracle_fusion_load_executions',
        sa.Column('record_filter', postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('oracle_fusion_load_executions', 'record_filter')
    op.drop_column('oracle_fusion_load_executions', 'mapping_id')
    op.drop_column('oracle_fusion_load_executions', 'load_table_id')
