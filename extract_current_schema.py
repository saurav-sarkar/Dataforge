"""
Extract Current Database Schemas - DataForge AI
Fixed for Windows host - uses localhost instead of container hostnames
"""
import psycopg2
from psycopg2 import sql
import json
from datetime import datetime
from pathlib import Path

# Database connection parameters (UPDATED FOR LOCALHOST)
PLATFORM_DB = {
    'host': 'localhost',  # Changed from 'postgres'
    'port': 5432,
    'database': 'dataforge_platform',
    'user': 'dataforge',
    'password': 'dataforge_secure_password_change_me'
}

CLIENTDATA_DB = {
    'host': 'localhost',  # Changed from 'postgres-clientdata'
    'port': 5433,  # Different port for clientdata
    'database': 'dataforge_clientdata',
    'user': 'dataforge_client',
    'password': 'client_secure_password_change_me'
}


def get_connection(db_config):
    """Create database connection"""
    try:
        return psycopg2.connect(**db_config)
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return None


def get_tables(conn, schema='public'):
    """Get all tables in schema"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = %s 
        AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """, (schema,))
    return [row[0] for row in cursor.fetchall()]


def get_table_columns(conn, table_name, schema='public'):
    """Get all columns for a table"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            column_name,
            data_type,
            character_maximum_length,
            column_default,
            is_nullable,
            udt_name
        FROM information_schema.columns
        WHERE table_schema = %s 
        AND table_name = %s
        ORDER BY ordinal_position
    """, (schema, table_name))
    
    columns = []
    for row in cursor.fetchall():
        col = {
            'name': row[0],
            'type': row[1],
            'max_length': row[2],
            'default': row[3],
            'nullable': row[4] == 'YES',
            'udt_name': row[5]
        }
        columns.append(col)
    return columns


def get_table_constraints(conn, table_name, schema='public'):
    """Get all constraints for a table"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            con.conname as constraint_name,
            con.contype as constraint_type,
            CASE con.contype
                WHEN 'p' THEN 'PRIMARY KEY'
                WHEN 'f' THEN 'FOREIGN KEY'
                WHEN 'u' THEN 'UNIQUE'
                WHEN 'c' THEN 'CHECK'
            END as constraint_type_desc,
            pg_get_constraintdef(con.oid) as definition
        FROM pg_constraint con
        JOIN pg_class rel ON rel.oid = con.conrelid
        JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
        WHERE nsp.nspname = %s
        AND rel.relname = %s
    """, (schema, table_name))
    
    constraints = []
    for row in cursor.fetchall():
        constraint = {
            'name': row[0],
            'type': row[2],
            'definition': row[3]
        }
        constraints.append(constraint)
    return constraints


def get_table_indexes(conn, table_name, schema='public'):
    """Get all indexes for a table"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            indexname,
            indexdef
        FROM pg_indexes
        WHERE schemaname = %s
        AND tablename = %s
    """, (schema, table_name))
    
    indexes = []
    for row in cursor.fetchall():
        index = {
            'name': row[0],
            'definition': row[1]
        }
        indexes.append(index)
    return indexes


def get_table_row_count(conn, table_name, schema='public'):
    """Get approximate row count for a table"""
    cursor = conn.cursor()
    try:
        cursor.execute(sql.SQL("""
            SELECT COUNT(*) FROM {}.{}
        """).format(
            sql.Identifier(schema),
            sql.Identifier(table_name)
        ))
        return cursor.fetchone()[0]
    except:
        return 0


def get_foreign_key_relationships(conn, table_name, schema='public'):
    """Get foreign key relationships"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            tc.constraint_name,
            tc.table_name,
            kcu.column_name,
            ccu.table_name AS foreign_table_name,
            ccu.column_name AS foreign_column_name
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
        JOIN information_schema.constraint_column_usage AS ccu
            ON ccu.constraint_name = tc.constraint_name
            AND ccu.table_schema = tc.table_schema
        WHERE tc.constraint_type = 'FOREIGN KEY'
        AND tc.table_schema = %s
        AND tc.table_name = %s
    """, (schema, table_name))
    
    fks = []
    for row in cursor.fetchall():
        fk = {
            'constraint_name': row[0],
            'table': row[1],
            'column': row[2],
            'references_table': row[3],
            'references_column': row[4]
        }
        fks.append(fk)
    return fks


def extract_database_schema(db_config, db_name):
    """Extract complete schema from database"""
    print(f"\n{'='*70}")
    print(f"Extracting Schema: {db_name}")
    print(f"Host: {db_config['host']}:{db_config['port']}")
    print(f"{'='*70}")
    
    conn = get_connection(db_config)
    if not conn:
        return None
    
    schema_data = {
        'database_name': db_name,
        'extracted_at': datetime.now().isoformat(),
        'tables': []
    }
    
    tables = get_tables(conn)
    print(f"\n✓ Found {len(tables)} tables")
    
    for table in tables:
        print(f"\n  Processing: {table}...", end='')
        
        table_data = {
            'name': table,
            'columns': get_table_columns(conn, table),
            'constraints': get_table_constraints(conn, table),
            'indexes': get_table_indexes(conn, table),
            'foreign_keys': get_foreign_key_relationships(conn, table),
            'row_count': get_table_row_count(conn, table)
        }
        
        schema_data['tables'].append(table_data)
        print(f" ✓ ({table_data['row_count']} rows)")
    
    conn.close()
    return schema_data


def generate_markdown(schema_data, output_file):
    """Generate markdown documentation from schema data"""
    md = []
    
    # Header
    md.append(f"# Database Schema: {schema_data['database_name']}")
    md.append(f"\n**Extracted:** {schema_data['extracted_at']}")
    md.append(f"\n**Total Tables:** {len(schema_data['tables'])}")
    
    total_rows = sum(t['row_count'] for t in schema_data['tables'])
    md.append(f"\n**Total Records:** {total_rows:,}")
    
    # Table of Contents
    md.append("\n---\n")
    md.append("## Table of Contents\n")
    for i, table in enumerate(schema_data['tables'], 1):
        md.append(f"{i}. [{table['name']}](#{table['name'].replace('_', '-')}) ({table['row_count']:,} rows)")
    
    # Tables Detail
    md.append("\n---\n")
    for table in schema_data['tables']:
        md.append(f"\n## {table['name']}")
        md.append(f"\n**Row Count:** {table['row_count']:,}")
        
        # Columns
        md.append("\n### Columns\n")
        md.append("| Column | Type | Nullable | Default | Max Length |")
        md.append("|--------|------|----------|---------|------------|")
        
        for col in table['columns']:
            type_str = col['type']
            if col['max_length']:
                type_str = f"{type_str}({col['max_length']})"
            elif col['udt_name'] and col['udt_name'] != col['type']:
                type_str = col['udt_name']
            
            default_str = col['default'] if col['default'] else '-'
            if default_str and len(default_str) > 30:
                default_str = default_str[:27] + '...'
            
            md.append(f"| {col['name']} | {type_str} | "
                     f"{'Yes' if col['nullable'] else 'No'} | "
                     f"{default_str} | "
                     f"{col['max_length'] if col['max_length'] else '-'} |")
        
        # Constraints
        if table['constraints']:
            md.append("\n### Constraints\n")
            md.append("| Name | Type | Definition |")
            md.append("|------|------|------------|")
            for constraint in table['constraints']:
                definition = constraint['definition']
                if len(definition) > 60:
                    definition = definition[:57] + '...'
                md.append(f"| {constraint['name']} | {constraint['type']} | `{definition}` |")
        
        # Foreign Keys
        if table['foreign_keys']:
            md.append("\n### Foreign Keys\n")
            md.append("| Column | References | Constraint |")
            md.append("|--------|------------|------------|")
            for fk in table['foreign_keys']:
                md.append(f"| {fk['column']} | "
                         f"{fk['references_table']}.{fk['references_column']} | "
                         f"{fk['constraint_name']} |")
        
        # Indexes
        if table['indexes']:
            md.append("\n### Indexes\n")
            md.append("| Name | Definition |")
            md.append("|------|------------|")
            for idx in table['indexes']:
                definition = idx['definition']
                if len(definition) > 80:
                    definition = definition[:77] + '...'
                md.append(f"| {idx['name']} | `{definition}` |")
        
        md.append("\n---\n")
    
    # Write to file
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
    
    print(f"\n✓ Markdown generated: {output_file}")


def generate_json(schema_data, output_file):
    """Generate JSON export of schema"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(schema_data, f, indent=2, default=str)
    
    print(f"✓ JSON generated: {output_file}")


def generate_sql_create_script(schema_data, output_file):
    """Generate SQL CREATE script from schema"""
    sql_lines = []
    
    sql_lines.append(f"-- Database: {schema_data['database_name']}")
    sql_lines.append(f"-- Extracted: {schema_data['extracted_at']}")
    sql_lines.append(f"-- Total Tables: {len(schema_data['tables'])}\n")
    
    for table in schema_data['tables']:
        sql_lines.append(f"\n-- Table: {table['name']}")
        sql_lines.append(f"-- Rows: {table['row_count']:,}\n")
        
        sql_lines.append(f"CREATE TABLE {table['name']} (")
        
        # Columns
        col_defs = []
        for col in table['columns']:
            col_def = f"    {col['name']} {col['udt_name']}"
            if col['max_length']:
                col_def = f"    {col['name']} {col['type']}({col['max_length']})"
            
            if not col['nullable']:
                col_def += " NOT NULL"
            
            if col['default']:
                col_def += f" DEFAULT {col['default']}"
            
            col_defs.append(col_def)
        
        sql_lines.append(',\n'.join(col_defs))
        sql_lines.append(");\n")
        
        # Indexes
        for idx in table['indexes']:
            if 'pkey' not in idx['name']:
                sql_lines.append(f"{idx['definition']};")
        
        sql_lines.append("")
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sql_lines))
    
    print(f"✓ SQL script generated: {output_file}")


def main():
    """Main execution"""
    print("\n" + "="*70)
    print("DataForge AI - Database Schema Extraction Tool")
    print("Running on Windows Host (localhost)")
    print("="*70)
    
    # Create output directory
    output_dir = Path("docs/generated")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Extract Platform DB
    platform_schema = extract_database_schema(PLATFORM_DB, 'dataforge_platform')
    if platform_schema:
        generate_markdown(platform_schema, 'docs/generated/schema_platform_db.md')
        generate_json(platform_schema, 'docs/generated/schema_platform_db.json')
        generate_sql_create_script(platform_schema, 'docs/generated/schema_platform_db.sql')
    
    # Extract ClientData DB
    clientdata_schema = extract_database_schema(CLIENTDATA_DB, 'dataforge_clientdata')
    if clientdata_schema:
        generate_markdown(clientdata_schema, 'docs/generated/schema_clientdata_db.md')
        generate_json(clientdata_schema, 'docs/generated/schema_clientdata_db.json')
        generate_sql_create_script(clientdata_schema, 'docs/generated/schema_clientdata_db.sql')
    
    # Generate comparison summary
    if platform_schema and clientdata_schema:
        summary = []
        summary.append("# Database Schema Summary\n")
        summary.append(f"**Extracted:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        summary.append("---\n")
        
        summary.append("## Platform Database (dataforge_platform)\n")
        summary.append(f"- **Tables:** {len(platform_schema['tables'])}")
        summary.append(f"- **Total Records:** {sum(t['row_count'] for t in platform_schema['tables']):,}")
        summary.append("\n**Tables:**")
        for table in platform_schema['tables']:
            summary.append(f"- `{table['name']}` ({table['row_count']:,} rows, {len(table['columns'])} columns)")
        
        summary.append("\n---\n")
        
        summary.append("## ClientData Database (dataforge_clientdata)\n")
        summary.append(f"- **Tables:** {len(clientdata_schema['tables'])}")
        summary.append(f"- **Total Records:** {sum(t['row_count'] for t in clientdata_schema['tables']):,}")
        summary.append("\n**Tables:**")
        for table in clientdata_schema['tables']:
            summary.append(f"- `{table['name']}` ({table['row_count']:,} rows, {len(table['columns'])} columns)")
        
        with open('docs/generated/schema_summary.md', 'w') as f:
            f.write('\n'.join(summary))
        
        print(f"\n✓ Summary generated: docs/generated/schema_summary.md")
    
    print("\n" + "="*70)
    print("✓ Schema extraction complete!")
    print("="*70)
    print("\nGenerated files in: docs/generated/")
    print("  • schema_platform_db.md (Human-readable)")
    print("  • schema_platform_db.json (Machine-readable)")
    print("  • schema_platform_db.sql (SQL script)")
    print("  • schema_clientdata_db.md (Human-readable)")
    print("  • schema_clientdata_db.json (Machine-readable)")
    print("  • schema_clientdata_db.sql (SQL script)")
    print("  • schema_summary.md (Comparison)")
    print("\nNext steps:")
    print("  1. Review current schema in docs/generated/")
    print("  2. Plan Oracle Fusion tables addition")
    print("  3. Create migration script")
    print("  4. Run migrations")


if __name__ == "__main__":
    main()
