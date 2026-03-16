---
name: alembic-migration
description: Create Alembic database migrations for DataForge AI. Use when adding tables, columns, indexes, constraints, or modifying database schema. Triggers on "create migration", "add column", "new table", "database change", "schema update", or "alter table".
---

# Alembic Migration — DataForge AI

## Running Migrations
```bash
# Inside Docker (preferred)
docker exec -it df-dasm-api alembic upgrade head
docker exec -it df-dasm-api alembic revision --autogenerate -m "description_here"
docker exec -it df-dasm-api alembic downgrade -1
docker exec -it df-dasm-api alembic current
docker exec -it df-dasm-api alembic history --verbose

# Check migration status
docker exec -it df-dasm-api alembic heads
```

## Migration File Template
File location: `migrations/versions/YYYYMMDD_XXXX_description.py`

```python
"""description of migration

Revision ID: auto-generated
Revises: previous-revision
Create Date: auto-generated
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'xxxx'
down_revision = 'yyyy'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Create new table
    op.create_table(
        'my_new_table',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['parent_id'], ['parent_table.id'], name='fk_my_new_table_parent'),
        sa.UniqueConstraint('name', name='uq_my_new_table_name'),
    )
    # Create indexes
    op.create_index('ix_my_new_table_parent_id', 'my_new_table', ['parent_id'])
    op.create_index('ix_my_new_table_is_active', 'my_new_table', ['is_active'])

def downgrade() -> None:
    op.drop_index('ix_my_new_table_is_active', table_name='my_new_table')
    op.drop_index('ix_my_new_table_parent_id', table_name='my_new_table')
    op.drop_table('my_new_table')
```

## Common Operations
```python
# Add column to existing table
op.add_column('existing_table', sa.Column('new_col', postgresql.UUID(as_uuid=True), nullable=True))
op.create_foreign_key('fk_existing_new_col', 'existing_table', 'ref_table', ['new_col'], ['id'])
op.create_index('ix_existing_new_col', 'existing_table', ['new_col'])

# Add unique constraint
op.create_unique_constraint('uq_table_col1_col2', 'table_name', ['col1', 'col2'])

# Modify column
op.alter_column('table_name', 'column_name', nullable=False, server_default='default_value')
```

## Dual Database Awareness
- Platform DB tables: projects, waves, batches, users, roles, rules, entity_types, operating_companies, wave_opco_assignments, wave_entity_assignments, file_catalog, etc.
- Client Data DB tables: customer data, vendor data, HCM data — separate connection
- Migrations only run against the Platform DB by default
- If you need client data migrations, check `alembic.ini` for the correct database URL

## Seed Data
Seed data files go in `migrations/seed_data/` as JSON files.
Load seed data in migration using:
```python
import json
from pathlib import Path

def upgrade() -> None:
    # ... create table first ...
    seed_file = Path(__file__).parent.parent / 'seed_data' / 'my_data.json'
    if seed_file.exists():
        data = json.loads(seed_file.read_text())
        for item in data:
            op.execute(
                sa.text("INSERT INTO my_table (id, name) VALUES (:id, :name)"),
                item
            )
```

## Critical Rules
- ALWAYS make new columns nullable OR provide a server_default for backward compatibility
- ALWAYS include both upgrade() and downgrade() functions
- ALWAYS create indexes on foreign key columns
- NEVER drop columns or tables without a downgrade path
- Test migration: `alembic upgrade head` then `alembic downgrade -1` then `alembic upgrade head`
- UUID PKs always use `server_default=sa.text('gen_random_uuid()')`
- DateTime columns always use `timezone=True`
