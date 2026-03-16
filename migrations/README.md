# DataForge AI DASM - Database Migrations

This directory contains Alembic migrations for the DASM module's dual database architecture.

## Dual Database Architecture

DataForge AI uses a **dual database strategy** for security and data isolation:

### 1. **Platform Database** (`dataforge_platform`)
Stores metadata, governance, and configuration:
- Projects, Waves, Batches, Files
- Datasets, Dataset Versions, Column schemas
- Transform Sets, Operations, Templates
- Issues, Decisions, Rulesets, Rules
- Sign-offs, Audit logs

### 2. **Client Data Database** (`dataforge_client_data`)
Stores actual customer data in isolation:
- Version Rows (JSONB data)
- Cell Overrides
- Row Anomalies
- Column Profiles

## Migration Commands

### Run Migrations on Both Databases

```bash
# Upgrade both databases to latest
./scripts/migrate_all.sh upgrade head

# Or manually:
alembic -x db=platform upgrade head
alembic -x db=client_data upgrade head
```

### Run Migrations on Specific Database

```bash
# Platform database only
alembic -x db=platform upgrade head
alembic -x db=platform downgrade -1

# Client data database only
alembic -x db=client_data upgrade head
alembic -x db=client_data downgrade -1
```

### Create New Migration

```bash
# Auto-generate migration for all changes
alembic revision --autogenerate -m "description of changes"

# This will detect changes in both databases
# The env.py will automatically filter tables based on target database
```

### View Migration History

```bash
# Platform database
alembic -x db=platform history

# Client data database
alembic -x db=client_data history

# Current version
alembic -x db=platform current
alembic -x db=client_data current
```

## Environment Variables

You can override database URLs using environment variables:

```bash
export PLATFORM_DATABASE_URL="postgresql://user:pass@host:port/dbname"
export CLIENT_DATA_DATABASE_URL="postgresql://user:pass@host:port/dbname"
```

## Directory Structure

```
migrations/
├── env.py              # Migration environment (dual-DB aware)
├── script.py.mako      # Migration template
├── README              # This file
└── versions/           # Migration scripts
    ├── 001_initial_platform_schema.py
    └── 002_initial_client_data_schema.py
```

## Important Notes

1. **Always run migrations on BOTH databases** to keep them in sync
2. **Platform DB migrations** should run first (they contain metadata)
3. **Client Data DB** tables reference Platform DB IDs (but no FK constraints cross databases)
4. **Test migrations** on development environment before production
5. **Backup databases** before running migrations on production

## Table Distribution

### Platform DB Tables:
- projects
- waves
- batches
- files
- datasets
- dataset_versions
- version_columns
- column_tags
- version_column_tags
- transform_sets
- transform_operations
- transform_templates
- readiness_checks
- issues
- decisions
- rulesets
- rules
- sign_offs
- audit_logs

### Client Data DB Tables:
- version_rows
- cell_overrides
- row_anomalies
- column_profiles

## Troubleshooting

### Migration fails with "relation already exists"
```bash
# Mark current schema as migrated
alembic -x db=platform stamp head
alembic -x db=client_data stamp head
```

### Reset migrations (DANGER - loses all data!)
```bash
# Drop all tables
alembic -x db=platform downgrade base
alembic -x db=client_data downgrade base

# Recreate from scratch
alembic -x db=platform upgrade head
alembic -x db=client_data upgrade head
```

### View SQL without executing
```bash
alembic -x db=platform upgrade head --sql
alembic -x db=client_data upgrade head --sql
```
