"""file_promotions table and promotion columns on file_catalog

Revision ID: 20260218_0046_file_promotions
Revises: 20260217_0045_drop_table_registry_from_platform
Create Date: 2026-02-18
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20260218_0046_file_promotions'
down_revision: Union[str, None] = '20260217_0045_drop_table_registry_from_platform'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create file_promotions table ──────────────────────────────────
    op.create_table(
        'file_promotions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('file_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('project_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('projects.id', ondelete='CASCADE'),
                  nullable=False, index=True),
        sa.Column('entity_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('qualification_score_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('readiness_score', sa.Numeric(7, 4), nullable=True),
        sa.Column('qualification_decision', sa.String(30), nullable=True),
        # Cross-DB reference to source_table_definitions.id in Client Data DB
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('source_table_name', sa.String(200), nullable=True),
        sa.Column('schema_name', sa.String(100), server_default='public'),
        sa.Column('original_filename', sa.String(255), nullable=True),
        sa.Column('file_size_bytes', sa.BigInteger, nullable=True),
        sa.Column('row_count', sa.Integer, nullable=True),
        sa.Column('column_count', sa.Integer, nullable=True),
        sa.Column('promotion_status', sa.String(30), nullable=False,
                  server_default='pending', index=True),
        sa.Column('promotion_trigger', sa.String(30), server_default='manual'),
        sa.Column('promoted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('promotion_duration_secs', sa.Integer, nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('error_details', postgresql.JSONB, nullable=True),
        sa.Column('celery_task_id', sa.String(255), nullable=True),
        sa.Column('promoted_by', sa.String(255), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True),
                  server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True),
                  server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )

    # ── 2. Add promotion columns to file_catalog ─────────────────────────
    op.add_column('file_catalog',
                  sa.Column('promotion_status', sa.String(30), nullable=True))
    op.add_column('file_catalog',
                  sa.Column('promotion_source_table_name', sa.String(200), nullable=True))
    op.add_column('file_catalog',
                  sa.Column('promoted_at', sa.TIMESTAMP(timezone=True), nullable=True))

    # ── 3. Seed PROMOTION_THRESHOLD system setting ───────────────────────
    op.execute("""
        INSERT INTO system_settings (
            category, setting_key, setting_value, value_type,
            display_name, description,
            is_secret, is_readonly, display_order,
            created_at, updated_at
        )
        SELECT
            'file_processing', 'PROMOTION_THRESHOLD', '60.0', 'number',
            'Promotion Threshold (%)',
            'Minimum readiness score for file promotion recommendation',
            false, false, 10,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        WHERE NOT EXISTS (
            SELECT 1 FROM system_settings
            WHERE setting_key = 'PROMOTION_THRESHOLD'
        )
    """)


def downgrade() -> None:
    op.drop_column('file_catalog', 'promoted_at')
    op.drop_column('file_catalog', 'promotion_source_table_name')
    op.drop_column('file_catalog', 'promotion_status')
    op.drop_table('file_promotions')
    op.execute("DELETE FROM system_settings WHERE setting_key = 'PROMOTION_THRESHOLD'")
