#!/usr/bin/env python3
"""
DataForge AI - Generate Organized Migrations
Breaks schema into 5 logical migration files
"""
import re
from pathlib import Path
from collections import defaultdict

print("=" * 80)
print("DataForge AI - Organized Migration Generator")
print("=" * 80)

# Read schema
schema_path = Path("schema_platform_db.sql")
with open(schema_path, 'r', encoding='utf-8') as f:
    schema_sql = f.read()

print(f"✅ Loaded schema SQL")

# ============================================================================
# LOGICAL TABLE GROUPING
# ============================================================================

table_groups = {
    "01_core_platform": [
        "erp_systems",
        "erp_modules", 
        "entity_types",
        "projects",
        "waves",
        "operating_companies"
    ],
    
    "02_data_management": [
        "batches",
        "datasets",
        "dataset_versions",
        "files",
        "version_columns",
        "version_rows",
        "version_column_tags",
        "cell_overrides",
        "column_profiles",
        "column_tags",
        "row_anomalies"
    ],
    
    "03_rules_governance": [
        "rule_categories",
        "rule_scopes",
        "rule_templates",
        "rules",
        "rulesets",
        "ruleset_rules",
        "rule_dependencies",
        "rule_executions",
        "rule_execution_details",
        "project_rules",
        "issues",
        "issue_comments",
        "issue_history",
        "decisions",
        "decision_comments",
        "decision_history",
        "audit_logs"
    ],
    
    "04_oracle_integration": [
        "oracle_api_configs",
        "oracle_fusion_endpoints",
        "oracle_fusion_endpoint_templates",
        "oracle_fusion_endpoint_tests",
        "oracle_fusion_schemas",
        "oracle_fusion_validation_issues",
        "oracle_fusion_reference_data",
        "oracle_load_jobs",
        "oracle_load_results",
        "oracle_payload_templates",
        "oracle_fusion_load_executions",
        "oracle_fusion_load_details"
    ],
    
    "05_workflow_reporting": [
        "entity_relationships",
        "transform_templates",
        "transform_sets",
        "transform_operations",
        "reconciliations",
        "reconciliation_discrepancies",
        "readiness_checks",
        "workflow_sign_offs",
        "report_schedules",
        "notifications",
        "users",
        "roles",
        "user_roles"
    ]
}

# ============================================================================
# PARSE SCHEMA COMPONENTS
# ============================================================================

print("\n📋 Parsing schema components...")

# Extract all ENUMs
enums = {}
enum_pattern = r"CREATE TYPE (\w+) AS ENUM \((.*?)\);"
for match in re.finditer(enum_pattern, schema_sql, re.DOTALL):
    enum_name = match.group(1)
    values = re.findall(r"'(\w+)'", match.group(2))
    enums[enum_name] = values

print(f"  Found {len(enums)} ENUMs")

# Extract table definitions
tables = {}
table_pattern = r"-- Table: (\w+).*?CREATE TABLE (\w+) \((.*?)\);.*?(?=-- Table:|$)"
for match in re.finditer(table_pattern, schema_sql, re.DOTALL):
    table_name = match.group(2)
    if table_name != 'alembic_version':
        tables[table_name] = {
            'definition': match.group(0),
            'columns': match.group(3)
        }

print(f"  Found {len(tables)} tables")

# Extract indexes
indexes = defaultdict(list)
index_pattern = r"CREATE (?:UNIQUE )?INDEX (\w+) ON (?:\w+\.)?(\w+).*?;"
for match in re.finditer(index_pattern, schema_sql):
    index_name = match.group(1)
    table_name = match.group(2)
    if table_name in tables:
        indexes[table_name].append(match.group(0))

print(f"  Found {sum(len(v) for v in indexes.values())} indexes")

# ============================================================================
# GENERATE MIGRATIONS
# ============================================================================

migrations_dir = Path("migrations/versions")
output_dir = Path("generated_migrations")
output_dir.mkdir(exist_ok=True)

migration_templates = {
    "01_core_platform": {
        "revision": "core_platform_v1",
        "title": "Core Platform and Configuration",
        "description": "ERP systems, modules, entity types, projects, waves, operating companies"
    },
    "02_data_management": {
        "revision": "data_management_v1", 
        "down_revision": "core_platform_v1",
        "title": "Data Management and Versioning",
        "description": "Batches, datasets, files, versions, profiles, anomalies"
    },
    "03_rules_governance": {
        "revision": "rules_governance_v1",
        "down_revision": "data_management_v1",
        "title": "Rules Engine and Governance",
        "description": "Rules, rulesets, issues, decisions, audit logs"
    },
    "04_oracle_integration": {
        "revision": "oracle_integration_v1",
        "down_revision": "rules_governance_v1",
        "title": "Oracle Fusion Integration",
        "description": "Oracle endpoints, schemas, validations, load jobs"
    },
    "05_workflow_reporting": {
        "revision": "workflow_reporting_v1",
        "down_revision": "oracle_integration_v1",
        "title": "Workflow and Reporting",
        "description": "Transforms, reconciliation, workflows, users, notifications"
    }
}

print("\n📝 Generating migration files...")

for group_name, table_list in table_groups.items():
    template = migration_templates[group_name]
    
    # Collect SQL for this group
    group_sql = []
    group_enums = set()
    
    # Add table creation statements
    for table_name in table_list:
        if table_name in tables:
            table_def = tables[table_name]['definition']
            
            # Find ENUMs used in this table
            for enum_name in enums.keys():
                if enum_name in table_def:
                    group_enums.add(enum_name)
            
            # Extract just the CREATE TABLE and indexes
            create_match = re.search(r"(CREATE TABLE.*?;)", table_def, re.DOTALL)
            if create_match:
                group_sql.append(create_match.group(1))
            
            # Add indexes
            if table_name in indexes:
                group_sql.extend(indexes[table_name])
    
    # Generate migration file
    revision = template['revision']
    down_revision = template.get('down_revision', 'None')
    title = template['title']
    description = template['description']
    
    migration_content = f'''"""DataForge AI - {title}

Revision ID: {revision}
Revises: {down_revision}
Create Date: 2026-01-02 00:00:00

{description}
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '{revision}'
down_revision = {'None' if down_revision == 'None' else f"'{down_revision}'"}
branch_labels = None
depends_on = None


def upgrade():
    """Create {title.lower()}"""
    
    print("=" * 80)
    print("🚀 DataForge AI - {title}")
    print("=" * 80)
    
'''

    # Add ENUM creation
    if group_enums:
        migration_content += '''    # ========================================================================
    # Create ENUM types
    # ========================================================================
    
'''
        for enum_name in sorted(group_enums):
            values = enums[enum_name]
            values_str = "', '".join(values)
            migration_content += f'''    op.execute("""
        DO $$ BEGIN
            CREATE TYPE {enum_name} AS ENUM ('{values_str}');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
'''

    # Add table and index creation
    migration_content += '''    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
'''
    
    for sql_stmt in group_sql:
        # Clean up the SQL
        sql_clean = sql_stmt.strip()
        sql_clean = sql_clean.replace('\\', '\\\\').replace('"""', '\\"\\"\\"')
        
        migration_content += f'''    op.execute("""
{sql_clean}
    """)
    
'''

    # Add success message
    migration_content += f'''    print("✅ {title} created successfully")
    print(f"   Tables: {len(table_list)}")
    print(f"   ENUMs: {len(group_enums)}")


def downgrade():
    """Drop {title.lower()}"""
    
'''
    
    # Add table drops in reverse order
    for table_name in reversed(table_list):
        migration_content += f'''    op.execute("DROP TABLE IF EXISTS {table_name} CASCADE")
'''
    
    # Add ENUM drops
    if group_enums:
        migration_content += '''    
'''
        for enum_name in group_enums:
            migration_content += f'''    op.execute("DROP TYPE IF EXISTS {enum_name} CASCADE")
'''

    # Write file
    filename = f"20260102_00{group_name[:2]}_{revision}.py"
    output_file = output_dir / filename
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(migration_content)
    
    print(f"  ✅ {filename}")
    print(f"     - {len(table_list)} tables")
    print(f"     - {len(group_enums)} ENUMs")
    print(f"     - {sum(len(indexes[t]) for t in table_list if t in indexes)} indexes")

print("\n" + "=" * 80)
print("✅ MIGRATION FILES GENERATED!")
print("=" * 80)
print(f"\nGenerated files in: {output_dir}/")
print("\nNext steps:")
print("1. Review generated migration files")
print("2. Move to migrations/versions/")
print("3. Clean rebuild and test")
print("=" * 80)
