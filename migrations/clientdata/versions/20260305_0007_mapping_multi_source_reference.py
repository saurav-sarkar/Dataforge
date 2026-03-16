"""Add multi-source and multi-reference JSONB columns to source_to_load_mappings.

Supports:
- additional_source_table_ids: list of extra source table UUIDs beyond the primary
- reference_table_ids: list of reference table UUIDs explicitly associated with this mapping

Revision ID: 20260305_0007_mapping_multi_source_reference
Revises: 20260303_0006_fusion_enterprise_structure_tables
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260305_0007_mapping_multi_source_reference"
down_revision = "20260303_0006_fusion_enterprise_structure_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "source_to_load_mappings",
        sa.Column(
            "additional_source_table_ids",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=True,
            comment="List of additional source_table_definition UUIDs for multi-source mappings",
        ),
    )
    op.add_column(
        "source_to_load_mappings",
        sa.Column(
            "reference_table_ids",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=True,
            comment="List of reference_table_definition UUIDs explicitly associated with this mapping",
        ),
    )


def downgrade() -> None:
    op.drop_column("source_to_load_mappings", "reference_table_ids")
    op.drop_column("source_to_load_mappings", "additional_source_table_ids")
