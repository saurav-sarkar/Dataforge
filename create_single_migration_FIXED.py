#!/usr/bin/env python3
"""
DataForge AI - Create Single Comprehensive Migration (FIXED)
This embeds the SQL directly in the migration file - no external files needed
"""
import os
import shutil
from pathlib import Path

print("=" * 80)
print("DataForge AI - Single Migration Creator (FIXED)")
print("=" * 80)

# Step 1: Read schema SQL
print("\n📖 Step 1: Reading schema SQL file...")
schema_path = Path("schema_platform_db.sql")

if not schema_path.exists():
    print(f"❌ ERROR: schema_platform_db.sql not found in current directory!")
    print(f"   Please ensure the file is at: {schema_path.absolute()}")
    exit(1)

with open(schema_path, 'r', encoding='utf-8') as f:
    schema_sql = f.read()

# Escape for Python string
schema_sql_escaped = schema_sql.replace('\\', '\\\\').replace('"""', '\\"\\"\\"')

print(f"✅ Loaded schema: {len(schema_sql)} characters, {len(schema_sql.splitlines())} lines")

# Step 2: Backup existing migrations
migrations_dir = Path("migrations/versions")
backup_dir = Path("migrations/versions_backup")

print("\n📦 Step 2: Backing up existing migrations...")
if backup_dir.exists():
    shutil.rmtree(backup_dir)
backup_dir.mkdir(exist_ok=True)

migration_files = [f for f in migrations_dir.glob("*.py") if not f.name.startswith("__")]
for f in migration_files:
    shutil.move(str(f), str(backup_dir / f.name))
    print(f"   Moved: {f.name}")

print(f"✅ Backed up {len(migration_files)} migration files")

# Step 3: Create new single migration with embedded SQL
print("\n📝 Step 3: Creating single comprehensive migration with embedded SQL...")

migration_content = f'''"""Complete DataForge AI Platform Schema

Revision ID: dataforge_complete_v1
Revises: None
Create Date: 2026-01-01 20:00:00

SINGLE COMPREHENSIVE MIGRATION
SQL schema is embedded directly in this file - no external dependencies
"""
from alembic import op
import sqlalchemy as sa

revision = 'dataforge_complete_v1'
down_revision = None
branch_labels = None
depends_on = None

# Embedded SQL Schema
SCHEMA_SQL = """{schema_sql_escaped}"""


def upgrade():
    """Create complete database schema"""
    
    print("=" * 80)
    print("🚀 Creating complete DataForge AI schema...")
    print("=" * 80)
    
    # Split SQL into statements
    statements = []
    current = []
    
    for line in SCHEMA_SQL.split('\\n'):
        line = line.strip()
        # Skip comments and empty lines
        if not line or line.startswith('--'):
            continue
        current.append(line)
        if line.endswith(';'):
            stmt = ' '.join(current)
            if stmt and not stmt.startswith('--'):
                statements.append(stmt)
            current = []
    
    print(f"📊 Executing {{len(statements)}} SQL statements...")
    print()
    
    executed = 0
    skipped = 0
    
    for idx, stmt in enumerate(statements, 1):
        try:
            # Skip alembic_version table (Alembic manages this)
            if 'alembic_version' in stmt.lower():
                skipped += 1
                continue
                
            op.execute(stmt)
            executed += 1
            
            if executed % 100 == 0:
                print(f"  ✓ Progress: {{executed}}/{{len(statements)}} statements executed")
                
        except Exception as e:
            error_msg = str(e)[:150]
            print(f"  ⚠ Warning on statement {{idx}}: {{error_msg}}")
            skipped += 1
            continue
    
    print()
    print("=" * 80)
    print(f"✅ Schema creation complete!")
    print(f"   Executed: {{executed}} statements")
    print(f"   Skipped:  {{skipped}} statements")
    print("=" * 80)


def downgrade():
    """Drop all database objects"""
    print("🗑️  Dropping all database objects...")
    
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
    
    print("✅ All database objects dropped")
'''

# Write migration file
output_file = migrations_dir / "20260101_2000_dataforge_complete_v1.py"
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(migration_content)

print(f"✅ Created: {output_file.name}")
print(f"   File size: {output_file.stat().st_size / 1024:.1f} KB")

print("\n" + "=" * 80)
print("✅ READY TO DEPLOY!")
print("=" * 80)
print("\nNext steps:")
print("1. Run: docker-compose down")
print("2. Run: docker volume ls -q | findstr df-dasm | ForEach-Object { docker volume rm $_ -f }")
print("3. Run: docker rmi dasm-api:latest")
print("4. Run: docker-compose build --no-cache api")
print("5. Run: docker-compose up -d")
print("6. Monitor: docker logs -f df-dasm-api")
print("=" * 80)
print("\n⚠️  IMPORTANT: The schema SQL is now EMBEDDED in the migration file!")
print("   No external files needed - everything is self-contained.")
print("=" * 80)
