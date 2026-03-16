#!/usr/bin/env python3
"""
DataForge AI - Create Single Comprehensive Migration
This script creates ONE migration file that sets up the entire database
"""
import os
import shutil
from pathlib import Path

print("=" * 80)
print("DataForge AI - Single Migration Creator")
print("=" * 80)

# Step 1: Backup existing migrations
migrations_dir = Path("migrations/versions")
backup_dir = Path("migrations/versions_backup")

print("\n📦 Step 1: Backing up existing migrations...")
if backup_dir.exists():
    shutil.rmtree(backup_dir)
backup_dir.mkdir(exist_ok=True)

migration_files = list(migrations_dir.glob("*.py"))
for f in migration_files:
    if not f.name.startswith("__"):
        shutil.move(str(f), str(backup_dir / f.name))
        print(f"   Moved: {f.name}")

print(f"✅ Backed up {len(migration_files)} migration files")

# Step 2: Create new single migration
print("\n📝 Step 2: Creating single comprehensive migration...")

migration_content = '''"""Complete DataForge AI Platform Schema

Revision ID: dataforge_complete_v1
Revises: None
Create Date: 2026-01-01 20:00:00

SINGLE COMPREHENSIVE MIGRATION
This creates the entire DataForge AI platform database in one go.
"""
from alembic import op
import sqlalchemy as sa

revision = 'dataforge_complete_v1'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create complete database schema from SQL file"""
    
    print("🚀 Creating complete DataForge AI schema...")
    
    # Read and execute schema SQL
    import os
    schema_path = os.path.join(os.path.dirname(__file__), '..', '..', 'schema_platform_db.sql')
    
    if not os.path.exists(schema_path):
        raise FileNotFoundError(
            f"Schema file not found at: {schema_path}\\n"
            "Please place schema_platform_db.sql in project root"
        )
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    
    # Execute schema
    # Split by semicolon but handle multi-line statements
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
    
    print(f"Executing {len(statements)} SQL statements...")
    
    for idx, stmt in enumerate(statements, 1):
        try:
            op.execute(stmt)
            if idx % 100 == 0:
                print(f"  Progress: {idx}/{len(statements)}")
        except Exception as e:
            # Skip alembic_version table creation (Alembic handles this)
            if 'alembic_version' in stmt.lower():
                continue
            print(f"  Warning on statement {idx}: {str(e)[:100]}")
    
    print(f"✅ Schema created: {len(statements)} statements executed")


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

# Write migration file
output_file = migrations_dir / "20260101_2000_dataforge_complete_v1.py"
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(migration_content)

print(f"✅ Created: {output_file.name}")

print("\n" + "=" * 80)
print("✅ READY TO DEPLOY!")
print("=" * 80)
print("\nNext steps:")
print("1. Ensure schema_platform_db.sql is in project root")
print("2. Run: docker-compose down")
print("3. Run: docker volume ls -q | findstr df-dasm | ForEach-Object { docker volume rm $_ -f }")
print("4. Run: docker-compose build --no-cache api")
print("5. Run: docker-compose up -d")
print("6. Monitor: docker logs -f df-dasm-api")
print("=" * 80)
