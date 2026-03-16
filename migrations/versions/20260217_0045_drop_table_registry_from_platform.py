"""Drop table registry tables and cross-DB FK constraints from Platform DB

Revision ID: 20260217_0045_drop_table_registry_from_platform
Revises: 20260217_0044_align_source_table_defs_with_model
Create Date: 2026-02-17

After data has been migrated to Client Data DB (via scripts/migrate_table_registry_data.py),
this migration:
1. Drops FK constraints from governance/execution tables that pointed to the 5 moved tables
2. Drops the 5 table registry tables from Platform DB

Prerequisites:
  - Client Data DB migration 0001 has been applied
  - scripts/migrate_table_registry_data.py has been run
"""
from alembic import op
import sqlalchemy as sa

revision = '20260217_0045_drop_table_registry_from_platform'
down_revision = '20260217_0044_align_source_table_defs_with_model'
branch_labels = None
depends_on = None


def _table_exists(table_name: str) -> bool:
    """Check if a table exists (for idempotency)."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT EXISTS("
            "  SELECT 1 FROM information_schema.tables"
            "  WHERE table_schema = 'public' AND table_name = :name"
            ")"
        ),
        {"name": table_name},
    )
    return result.scalar()


def _fk_exists(constraint_name: str) -> bool:
    """Check if a FK constraint exists."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT EXISTS("
            "  SELECT 1 FROM information_schema.table_constraints"
            "  WHERE constraint_name = :name AND constraint_type = 'FOREIGN KEY'"
            ")"
        ),
        {"name": constraint_name},
    )
    return result.scalar()


def _drop_fk_if_exists(table_name: str, constraint_name: str):
    if _fk_exists(constraint_name):
        op.drop_constraint(constraint_name, table_name, type_='foreignkey')


def _drop_all_fks_referencing(referenced_table: str):
    """Drop ALL foreign key constraints that reference a given table.

    Queries pg_catalog to find every FK pointing at `referenced_table`,
    regardless of constraint naming convention.
    """
    conn = op.get_bind()
    rows = conn.execute(
        sa.text("""
            SELECT
                tc.table_name   AS source_table,
                tc.constraint_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.constraint_column_usage ccu
                ON tc.constraint_name = ccu.constraint_name
                AND tc.constraint_schema = ccu.constraint_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND ccu.table_schema = 'public'
              AND ccu.table_name  = :ref_table
        """),
        {"ref_table": referenced_table},
    ).fetchall()

    for source_table, constraint_name in rows:
        print(f"  Dropping FK {constraint_name} on {source_table} → {referenced_table}")
        op.drop_constraint(constraint_name, source_table, type_='foreignkey')


def upgrade():
    # ── Step 1: Drop ALL FK constraints referencing the 5 tables being moved ──
    #
    # Instead of guessing constraint names, dynamically discover every FK
    # pointing at each table and drop it. This handles non-standard names
    # like "fk_ai_usage_mapping" vs "ai_usage_logs_mapping_id_fkey".

    tables_to_drop = [
        'field_mapping_details',
        'source_to_load_mappings',
        'reference_table_definitions',
        'load_table_definitions',
        'source_table_definitions',
    ]

    for table in tables_to_drop:
        if _table_exists(table):
            _drop_all_fks_referencing(table)

    # Also drop FKs FROM the tables being dropped (pointing to Platform tables
    # that remain, e.g. source_to_load_mappings.current_version_id → mapping_versions.id)
    _drop_fk_if_exists('source_to_load_mappings', 'fk_source_to_load_mappings_current_version_id_mapping_versions')

    # ── Step 2: Drop the 5 table registry tables (child tables first) ──
    for table in tables_to_drop:
        if _table_exists(table):
            op.drop_table(table)


def downgrade():
    # Downgrade is not supported for this migration.
    # To restore, re-run the original migrations that created these tables.
    raise NotImplementedError(
        "Cannot downgrade: table registry tables have been moved to Client Data DB. "
        "Restore from backup or re-run original Platform DB migrations."
    )
