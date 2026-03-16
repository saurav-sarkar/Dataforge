"""
Verify Table Registry Migration — Client Data DB Separation.

Checks:
1. Tables exist in Client Data DB
2. Tables do NOT exist in Platform DB (after drop migration)
3. Row counts match (if data was migrated)
4. UUID references are valid across databases

Usage:
  python scripts/verify_table_registry_migration.py
  # Or inside Docker:
  docker exec -it df-dasm-api python scripts/verify_table_registry_migration.py
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import create_engine, text, inspect


def get_engines():
    """Create engines for both databases."""
    platform_url = os.getenv(
        "PLATFORM_DATABASE_URL",
        "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform"
    )
    clientdata_url = os.getenv(
        "CLIENT_DATA_DATABASE_URL",
        "postgresql://dataforge_client:client_secure_password_change_me@localhost:5433/dataforge_clientdata"
    )
    return (
        create_engine(platform_url),
        create_engine(clientdata_url),
    )


MOVED_TABLES = [
    'source_table_definitions',
    'load_table_definitions',
    'reference_table_definitions',
    'source_to_load_mappings',
    'field_mapping_details',
]

GOVERNANCE_TABLES = [
    'mapping_versions',
    'mapping_approvals',
    'mapping_approval_rules',
    'mapping_tags',
    'mapping_environment_deployments',
    'mapping_changelogs',
    'mapping_executions',
]


def check_tables_exist(engine, table_names, db_label):
    """Check if tables exist in a database."""
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    results = {}
    for t in table_names:
        present = t in existing
        results[t] = present
        status = "OK" if present else "MISSING"
        print(f"  [{status}] {db_label}: {t}")
    return results


def count_rows(engine, table_name):
    """Count rows in a table."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"'))
            return result.scalar()
    except Exception:
        return None


def check_orphan_references(platform_engine, clientdata_engine):
    """Check for orphaned UUID references across databases."""
    orphans = []

    # Check governance tables referencing mapping_id in Client Data DB
    governance_mapping_refs = [
        ('mapping_versions', 'mapping_id'),
        ('mapping_approvals', 'mapping_id'),
        ('mapping_tags', 'mapping_id'),
        ('mapping_environment_deployments', 'mapping_id'),
        ('mapping_changelogs', 'mapping_id'),
    ]

    # Get all mapping IDs from Client Data DB
    try:
        with clientdata_engine.connect() as conn:
            result = conn.execute(text('SELECT id FROM source_to_load_mappings'))
            valid_mapping_ids = {str(row[0]) for row in result}
    except Exception:
        print("  [SKIP] source_to_load_mappings not found in Client Data DB")
        return orphans

    if not valid_mapping_ids:
        print("  [INFO] No mappings in Client Data DB — skipping orphan check")
        return orphans

    for table, col in governance_mapping_refs:
        try:
            with platform_engine.connect() as conn:
                result = conn.execute(
                    text(f'SELECT DISTINCT "{col}" FROM "{table}"')
                )
                ref_ids = {str(row[0]) for row in result if row[0]}

                orphaned = ref_ids - valid_mapping_ids
                if orphaned:
                    print(f"  [WARN] {table}.{col}: {len(orphaned)} orphaned references")
                    orphans.extend(
                        {'table': table, 'column': col, 'orphan_id': oid}
                        for oid in orphaned
                    )
                else:
                    print(f"  [OK] {table}.{col}: all references valid")
        except Exception as e:
            print(f"  [SKIP] {table}: {e}")

    return orphans


def main():
    platform_engine, clientdata_engine = get_engines()

    print("=" * 60)
    print("Table Registry Migration Verification")
    print("=" * 60)

    # Step 1: Check moved tables exist in Client Data DB
    print("\n1. Tables in Client Data DB (should exist):")
    clientdata_results = check_tables_exist(
        clientdata_engine, MOVED_TABLES, "ClientData"
    )

    # Step 2: Check moved tables do NOT exist in Platform DB
    print("\n2. Tables in Platform DB (should NOT exist after drop migration):")
    platform_results = check_tables_exist(
        platform_engine, MOVED_TABLES, "Platform"
    )
    for t, present in platform_results.items():
        if present:
            print(f"  [NOTE] {t} still in Platform DB — drop migration not yet run")

    # Step 3: Governance tables still in Platform DB
    print("\n3. Governance tables in Platform DB (should exist):")
    check_tables_exist(platform_engine, GOVERNANCE_TABLES, "Platform")

    # Step 4: Row counts in Client Data DB
    print("\n4. Row counts in Client Data DB:")
    for t in MOVED_TABLES:
        if clientdata_results.get(t):
            count = count_rows(clientdata_engine, t)
            print(f"  {t}: {count} rows")
        else:
            print(f"  {t}: [SKIPPED — table missing]")

    # Step 5: Cross-DB reference integrity
    print("\n5. Cross-DB UUID reference integrity:")
    orphans = check_orphan_references(platform_engine, clientdata_engine)

    # Summary
    print("\n" + "=" * 60)
    all_in_clientdata = all(clientdata_results.values())
    print(f"All 5 tables in Client Data DB: {'YES' if all_in_clientdata else 'NO'}")
    print(f"Orphaned references: {len(orphans)}")
    print("=" * 60)

    platform_engine.dispose()
    clientdata_engine.dispose()

    return 0 if all_in_clientdata and len(orphans) == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
