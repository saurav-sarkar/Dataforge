"""Add project_id column to load_table_definitions.

Load tables in Client Data DB must be project-scoped.
Previously the listing endpoint accepted project_id but never
filtered by it — load tables were returned globally.

Revision ID: 20260309_0008_load_table_project_id
Revises: 20260305_0007_mapping_multi_source_reference
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID as PGUUID

revision = "20260309_0008_load_table_project_id"
down_revision = "20260305_0007_mapping_multi_source_reference"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "load_table_definitions",
        sa.Column("project_id", PGUUID(as_uuid=True), nullable=True),
    )
    op.create_index(
        "ix_load_table_project_id",
        "load_table_definitions",
        ["project_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_load_table_project_id", table_name="load_table_definitions")
    op.drop_column("load_table_definitions", "project_id")
