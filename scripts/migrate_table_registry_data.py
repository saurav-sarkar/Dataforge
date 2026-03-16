"""
Data Migration Script: Table Registry → Client Data DB

Copies rows from Platform DB to Client Data DB for the 5 table registry tables.
Run this AFTER:
  1. Client Data DB migration has created the target tables
  2. BEFORE the Platform DB migration drops the source tables

Usage (inside Docker):
  python scripts/migrate_table_registry_data.py

Usage (from host):
  docker exec -it df-dasm-api python scripts/migrate_table_registry_data.py

Environment variables:
  PLATFORM_DATABASE_URL   — Platform DB connection string
  CLIENT_DATA_DATABASE_URL — Client Data DB connection string
"""
import os
import sys

from sqlalchemy import create_engine, text, inspect

# Tables to migrate, in dependency order (parents first)
TABLES = [
    "source_table_definitions",
    "load_table_definitions",
    "reference_table_definitions",
    "source_to_load_mappings",
    "field_mapping_details",
]


def get_engine(env_var: str, default: str):
    url = os.getenv(env_var, default)
    return create_engine(url, pool_pre_ping=True)


def table_exists(engine, table_name: str) -> bool:
    insp = inspect(engine)
    return table_name in insp.get_table_names()


def row_count(engine, table_name: str) -> int:
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        return result.scalar()


def migrate_table(platform_engine, clientdata_engine, table_name: str) -> int:
    """Copy all rows from Platform DB to Client Data DB for one table.

    Returns the number of rows copied.
    """
    # Check source exists
    if not table_exists(platform_engine, table_name):
        print(f"  SKIP {table_name} — not found in Platform DB")
        return 0

    # Check target exists
    if not table_exists(clientdata_engine, table_name):
        print(f"  ERROR {table_name} — not found in Client Data DB (run migration first)")
        return -1

    # Count existing rows in target
    target_count = row_count(clientdata_engine, table_name)
    if target_count > 0:
        print(f"  SKIP {table_name} — target already has {target_count} rows (already migrated?)")
        return 0

    # Read all rows from source
    with platform_engine.connect() as src_conn:
        result = src_conn.execute(text(f"SELECT * FROM {table_name}"))
        columns = list(result.keys())
        rows = result.fetchall()

    if not rows:
        print(f"  SKIP {table_name} — no rows in Platform DB")
        return 0

    # Insert into target
    col_list = ", ".join(columns)
    param_list = ", ".join(f":{c}" for c in columns)
    insert_sql = text(f"INSERT INTO {table_name} ({col_list}) VALUES ({param_list})")

    with clientdata_engine.begin() as tgt_conn:
        for row in rows:
            tgt_conn.execute(insert_sql, dict(zip(columns, row)))

    copied = len(rows)
    print(f"  OK   {table_name} — {copied} rows copied")
    return copied


def main():
    platform_engine = get_engine(
        "PLATFORM_DATABASE_URL",
        "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform",
    )
    clientdata_engine = get_engine(
        "CLIENT_DATA_DATABASE_URL",
        "postgresql://dataforge_client:client_secure_password_change_me@localhost:5433/dataforge_clientdata",
    )

    print("=" * 60)
    print("Table Registry Data Migration: Platform DB → Client Data DB")
    print("=" * 60)

    total = 0
    errors = 0
    for table in TABLES:
        count = migrate_table(platform_engine, clientdata_engine, table)
        if count < 0:
            errors += 1
        else:
            total += count

    print()
    print(f"Migration complete: {total} total rows copied, {errors} errors")

    # Validate row counts match
    print()
    print("Validation — row counts:")
    for table in TABLES:
        src = row_count(platform_engine, table) if table_exists(platform_engine, table) else "N/A"
        tgt = row_count(clientdata_engine, table) if table_exists(clientdata_engine, table) else "N/A"
        match = "OK" if src == tgt else "MISMATCH"
        print(f"  {table}: Platform={src}, ClientData={tgt} [{match}]")

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
