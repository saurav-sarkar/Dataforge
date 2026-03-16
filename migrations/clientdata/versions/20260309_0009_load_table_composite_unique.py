"""Replace table_name unique constraint with (project_id, table_name) composite.

The same physical load table can be referenced by multiple projects,
so the old single-column unique constraint on table_name must be replaced
with a composite unique on (project_id, table_name).

Revision ID: 20260309_0009_load_table_composite_unique
Revises: 20260309_0008_load_table_project_id
"""

from alembic import op

revision = "20260309_0009_load_table_composite_unique"
down_revision = "20260309_0008_load_table_project_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the old single-column unique constraint on table_name.
    # SQLAlchemy auto-generates the constraint name as
    # "load_table_definitions_table_name_key" for unique=True columns.
    op.drop_constraint(
        "load_table_definitions_table_name_key",
        "load_table_definitions",
        type_="unique",
    )

    # Add composite unique constraint (project_id, table_name)
    op.create_unique_constraint(
        "uq_load_table_project_name",
        "load_table_definitions",
        ["project_id", "table_name"],
    )

    # Add composite index for fast lookups
    op.create_index(
        "ix_load_table_project_name",
        "load_table_definitions",
        ["project_id", "table_name"],
    )


def downgrade() -> None:
    op.drop_index("ix_load_table_project_name", table_name="load_table_definitions")
    op.drop_constraint(
        "uq_load_table_project_name",
        "load_table_definitions",
        type_="unique",
    )
    op.create_unique_constraint(
        "load_table_definitions_table_name_key",
        "load_table_definitions",
        ["table_name"],
    )
