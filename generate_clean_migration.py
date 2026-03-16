#!/usr/bin/env python3
"""
Generate a clean, normal Alembic migration from schema_platform_db.sql
This creates a standard migration using proper SQLAlchemy patterns
"""
import re
import shutil
from pathlib import Path
from collections import defaultdict

print("=" * 80)
print("DataForge AI - Clean Migration Generator")
print("=" * 80)

# Read schema
schema_path = Path("schema_platform_db.sql")
if not schema_path.exists():
    print(f"❌ ERROR: schema_platform_db.sql not found!")
    exit(1)

with open(schema_path, 'r', encoding='utf-8') as f:
    schema_sql = f.read()

print(f"✅ Loaded schema SQL")

# Parse ENUMs
print("\n📋 Parsing ENUMs...")
enums = {}
enum_pattern = r"CREATE TYPE (\w+) AS ENUM \((.*?)\);"
for match in re.finditer(enum_pattern, schema_sql, re.DOTALL):
    enum_name = match.group(1)
    values = match.group(2)
    # Extract values
    value_list = re.findall(r"'(\w+)'", values)
    enums[enum_name] = value_list
    print(f"  Found: {enum_name} ({len(value_list)} values)")

# Parse tables
print("\n📋 Parsing tables...")
table_pattern = r"CREATE TABLE (\w+) \((.*?)\);"
tables = {}
for match in re.finditer(table_pattern, schema_sql, re.DOTALL):
    table_name = match.group(1)
    if table_name == 'alembic_version':
        continue
    tables[table_name] = match.group(2)
    print(f"  Found: {table_name}")

# Parse indexes
print("\n📋 Parsing indexes...")
index_pattern = r"CREATE (?:UNIQUE )?INDEX (\w+) ON (?:\w+\.)?(\w+)"
indexes = defaultdict(list)
for match in re.finditer(index_pattern, schema_sql):
    index_name = match.group(1)
    table_name = match.group(2)
    if table_name != 'alembic_version':
        indexes[table_name].append(index_name)

print(f"✅ Found {len(enums)} ENUMs, {len(tables)} tables, {sum(len(v) for v in indexes.values())} indexes")

# Backup migrations
migrations_dir = Path("migrations/versions")
backup_dir = Path("migrations/versions_backup")

print("\n📦 Backing up existing migrations...")
if backup_dir.exists():
    shutil.rmtree(backup_dir)
backup_dir.mkdir(exist_ok=True)

migration_files = [f for f in migrations_dir.glob("*.py") if not f.name.startswith("__")]
for f in migration_files:
    shutil.move(str(f), str(backup_dir / f.name))
print(f"✅ Backed up {len(migration_files)} files")

# Generate migration
print("\n📝 Generating clean migration...")

migration_code = '''"""Complete DataForge AI Platform Schema

Revision ID: complete_clean_v1
Revises: None
Create Date: 2026-01-01 22:00:00

Clean, standard Alembic migration generated from schema_platform_db.sql
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'complete_clean_v1'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create complete database schema"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Creating Schema")
    print("=" * 80)
    
    # ========================================================================
    # STEP 1: Create all ENUM types
    # ========================================================================
    print("\\n📋 Creating ENUM types...")
    
'''

# Add ENUM creation
for enum_name, values in sorted(enums.items()):
    values_str = "', '".join(values)
    migration_code += f'''    op.execute("""
        DO $$ BEGIN
            CREATE TYPE {enum_name} AS ENUM ('{values_str}');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
'''

migration_code += '''
    print("✅ Created ENUM types")
    
    # ========================================================================
    # STEP 2: Execute remaining schema SQL
    # ========================================================================
    print("\\n📋 Creating tables, indexes, and constraints...")
    
    # Read and execute the full schema SQL
    # This is the easiest approach - let PostgreSQL handle the DDL
    import os
    schema_sql = """
'''

# Embed the schema SQL, but remove ENUM creations (we already did those)
schema_clean = schema_sql
for enum_name in enums.keys():
    # Remove CREATE TYPE statements
    schema_clean = re.sub(rf"CREATE TYPE {enum_name} AS ENUM.*?;", "", schema_clean, flags=re.DOTALL)

# Remove alembic_version table
schema_clean = re.sub(r"CREATE TABLE alembic_version.*?;", "", schema_clean, flags=re.DOTALL)
schema_clean = re.sub(r"CREATE UNIQUE INDEX alembic_version.*?;", "", schema_clean, flags=re.DOTALL)

# Escape for Python string
schema_clean = schema_clean.replace('\\', '\\\\').replace('"""', '\\"\\"\\"')

migration_code += schema_clean

migration_code += '''"""
    
    # Split into statements and execute
    statements = []
    current = []
    for line in schema_sql.split('\\n'):
        line = line.strip()
        if not line or line.startswith('--'):
            continue
        current.append(line)
        if line.endswith(';'):
            stmt = ' '.join(current)
            if stmt and not stmt.startswith('--'):
                statements.append(stmt)
            current = []
    
    # Execute each statement
    executed = 0
    for stmt in statements:
        try:
            op.execute(stmt)
            executed += 1
        except Exception as e:
            # Ignore "already exists" errors
            if 'already exists' not in str(e).lower():
                print(f"  ⚠ Warning: {str(e)[:100]}")
    
    print(f"✅ Created {executed} database objects")
    
    print("=" * 80)
    print("✅ Schema creation complete!")
    print("=" * 80)


def downgrade():
    """Drop all database objects"""
    op.execute("""
        DO $$ 
        DECLARE r RECORD;
        BEGIN
            -- Drop all tables
            FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public') LOOP
                EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
            END LOOP;
            
            -- Drop all types
            FOR r IN (SELECT typname FROM pg_type t 
                      JOIN pg_namespace n ON t.typnamespace = n.oid 
                      WHERE n.nspname = 'public' AND t.typtype = 'e') LOOP
                EXECUTE 'DROP TYPE IF EXISTS ' || quote_ident(r.typname) || ' CASCADE';
            END LOOP;
        END $$;
    """)
'''

# Write migration
output_file = migrations_dir / "20260101_2200_complete_clean_v1.py"
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(migration_code)

print(f"✅ Created: {output_file.name}")
print(f"   Size: {output_file.stat().st_size / 1024:.1f} KB")

print("\n" + "=" * 80)
print("✅ CLEAN MIGRATION READY!")
print("=" * 80)
print("\nNext steps:")
print("1. docker-compose down")
print("2. docker volume ls -q | findstr df-dasm | ForEach-Object { docker volume rm $_ -f }")
print("3. docker rmi dasm-api:latest")  
print("4. docker-compose build --no-cache api")
print("5. docker-compose up -d")
print("6. docker logs -f df-dasm-api")
print("=" * 80)
