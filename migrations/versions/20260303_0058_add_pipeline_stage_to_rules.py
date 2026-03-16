"""Add pipeline_stage column to rules table.

Distinguishes which page a rule belongs to:
  CLEANSING      — CleansingPage (formatting, cleanup, validation)
  TRANSFORMATION — TransformationsPage (lookups, calculations, concat)

All existing rules default to CLEANSING (backwards compatible).

Revision ID: 20260303_0058_add_pipeline_stage_to_rules
Revises: 20260301_0057_load_execution_tracking_columns
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '20260303_0058_add_pipeline_stage_to_rules'
down_revision = '20260301_0057_load_execution_tracking_columns'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create the enum type if it doesn't already exist
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'pipeline_stage_enum') THEN
                CREATE TYPE pipeline_stage_enum AS ENUM ('CLEANSING', 'TRANSFORMATION');
            END IF;
        END $$;
    """)

    # Add column with default
    op.add_column(
        'rules',
        sa.Column(
            'pipeline_stage',
            sa.String(20),
            server_default='CLEANSING',
            nullable=False,
        ),
    )

    # Index for fast filtering
    op.create_index(
        'ix_rules_pipeline_stage',
        'rules',
        ['pipeline_stage'],
    )


def downgrade() -> None:
    op.drop_index('ix_rules_pipeline_stage', table_name='rules')
    op.drop_column('rules', 'pipeline_stage')
    op.execute("DROP TYPE IF EXISTS pipeline_stage_enum;")
