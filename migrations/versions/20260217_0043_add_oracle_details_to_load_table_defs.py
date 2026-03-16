"""Add oracle_object_name, oracle_api_name, required_fields,
reference_data_requirements to load_table_definitions.

These columns exist in the model but were never migrated to the database.
They support the scoring pipeline: oracle details are extracted from the
endpoint, required_fields and reference_data_requirements are checked
against source columns to verify completeness.

Revision ID: 20260217_0043_add_oracle_details_to_load_table_defs
Revises: 20260211_0042_align_ai_tables_with_models
Create Date: 2026-02-17
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers
revision = '20260217_0043_add_oracle_details_to_load_table_defs'
down_revision = '20260211_0042_align_ai_tables_with_models'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Oracle Fusion details — object name and API name for the load target
    op.add_column(
        'load_table_definitions',
        sa.Column('oracle_object_name', sa.String(200), nullable=True)
    )
    op.add_column(
        'load_table_definitions',
        sa.Column('oracle_api_name', sa.String(200), nullable=True)
    )

    # Required fields (JSONB) — replaces the old required_columns ARRAY
    op.add_column(
        'load_table_definitions',
        sa.Column('required_fields', postgresql.JSONB(), nullable=True)
    )

    # Reference data dependencies (JSONB) — maps fields to reference tables
    op.add_column(
        'load_table_definitions',
        sa.Column('reference_data_requirements', postgresql.JSONB(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('load_table_definitions', 'reference_data_requirements')
    op.drop_column('load_table_definitions', 'required_fields')
    op.drop_column('load_table_definitions', 'oracle_api_name')
    op.drop_column('load_table_definitions', 'oracle_object_name')
