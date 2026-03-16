"""
Source Table Management Service

Provides schema editing, data preview, and lifecycle management
for source tables in the Client Data DB.

All DDL operations (ALTER TABLE) run against Client Data DB.
Definition metadata is stored in source_table_definitions (Client Data DB).
File metadata is cross-DB from file_catalog (Platform DB).
"""
import json
import logging
import re
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# Allowed PG types for column creation / type changes
ALLOWED_PG_TYPES = {
    'VARCHAR', 'TEXT', 'INTEGER', 'BIGINT', 'SMALLINT',
    'NUMERIC', 'BOOLEAN', 'TIMESTAMP', 'TIMESTAMPTZ',
    'DATE', 'UUID', 'JSONB', 'DOUBLE PRECISION', 'REAL',
}


class SourceTableManagementService:
    """Service for managing source tables in the Client Data DB."""

    def __init__(self, platform_db: Session, clientdata_db: Session = None):
        self.db = platform_db
        self.clientdata_db = clientdata_db or platform_db

    # ──────────────────────────────────────────────────────────────────────
    # List / Details
    # ──────────────────────────────────────────────────────────────────────

    def list_source_tables(
        self,
        project_id: Optional[str] = None,
        is_active: bool = True,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """List source tables from source_table_definitions."""
        where_clauses = []
        params: Dict[str, Any] = {'skip': skip, 'limit': limit}

        if is_active is not None:
            where_clauses.append("std.is_active = :is_active")
            params['is_active'] = is_active
        if project_id:
            where_clauses.append("std.project_id = :project_id")
            params['project_id'] = project_id

        where_sql = (" WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        count_q = text(f"SELECT COUNT(*) FROM source_table_definitions std{where_sql}")
        total = self.clientdata_db.execute(count_q, params).scalar() or 0

        query = text(f"""
            SELECT std.*
            FROM source_table_definitions std
            {where_sql}
            ORDER BY std.created_at DESC
            OFFSET :skip LIMIT :limit
        """)
        rows = self.clientdata_db.execute(query, params).mappings().all()

        # Enrich with file info from platform DB
        items = []
        for row in rows:
            item = dict(row)
            file_id = item.get('file_catalog_id')
            if file_id:
                file_info = self._get_file_info(file_id)
                item['original_filename'] = file_info.get('original_filename') if file_info else None
            else:
                item['original_filename'] = None
            items.append(item)

        return {'items': items, 'total': total, 'skip': skip, 'limit': limit}

    def get_table_details(self, source_table_id: str) -> Optional[Dict[str, Any]]:
        """Get table details + linked file info."""
        query = text("SELECT * FROM source_table_definitions WHERE id = :id")
        row = self.clientdata_db.execute(query, {'id': source_table_id}).mappings().first()
        if not row:
            return None

        detail = dict(row)
        # Parse column_definitions if stored as string
        if isinstance(detail.get('column_definitions'), str):
            detail['column_definitions'] = json.loads(detail['column_definitions'])

        # Cross-DB: get file info
        file_id = detail.get('file_catalog_id')
        if file_id:
            file_info = self._get_file_info(file_id)
            detail['original_filename'] = file_info.get('original_filename') if file_info else None
        else:
            detail['original_filename'] = None

        return detail

    # ──────────────────────────────────────────────────────────────────────
    # Data Preview
    # ──────────────────────────────────────────────────────────────────────

    def get_table_data(
        self,
        source_table_id: str,
        page: int = 1,
        page_size: int = 100,
        search: Optional[str] = None,
        sort_column: Optional[str] = None,
        sort_dir: str = 'asc',
    ) -> Dict[str, Any]:
        """Paginated SELECT from dynamic source table."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_table = self._safe_identifier(table_name)
        offset = (page - 1) * page_size

        # Count
        count_sql = text(f'SELECT COUNT(*) FROM "{safe_table}"')
        total = self.clientdata_db.execute(count_sql).scalar() or 0

        # Sort
        order_by = '"_src_row_num" ASC'
        if sort_column:
            safe_col = self._safe_identifier(sort_column)
            safe_dir = 'DESC' if sort_dir.lower() == 'desc' else 'ASC'
            order_by = f'"{safe_col}" {safe_dir}'

        # Select
        data_sql = text(f"""
            SELECT * FROM "{safe_table}"
            ORDER BY {order_by}
            OFFSET :offset LIMIT :page_size
        """)
        rows = self.clientdata_db.execute(
            data_sql, {'offset': offset, 'page_size': page_size}
        ).mappings().all()

        # Serialize
        serialized = []
        for r in rows:
            row_dict = {}
            for k, v in dict(r).items():
                if hasattr(v, 'isoformat'):
                    row_dict[k] = v.isoformat()
                elif isinstance(v, UUID):
                    row_dict[k] = str(v)
                else:
                    row_dict[k] = v
            serialized.append(row_dict)

        # Column names — from data rows, or fall back to information_schema for empty tables
        if rows:
            columns = list(dict(rows[0]).keys())
        else:
            col_q = text("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = :table_name
                ORDER BY ordinal_position
            """)
            columns = [r['column_name'] for r in
                       self.clientdata_db.execute(col_q, {'table_name': table_name}).mappings().all()]

        return {
            'table_name': table_name,
            'rows': serialized,
            'total': total,
            'page': page,
            'page_size': page_size,
            'columns': columns,
        }

    # ──────────────────────────────────────────────────────────────────────
    # Row Updates
    # ──────────────────────────────────────────────────────────────────────

    def update_rows(
        self,
        source_table_id: str,
        updates: List[Dict[str, Any]],
    ) -> int:
        """Batch update individual cells in a source table.

        Each update is: { row_id, column, value }
        Returns the number of rows successfully updated.
        """
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_table = self._safe_identifier(table_name)

        # Whitelist columns from information_schema
        col_q = text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :table_name
        """)
        valid_cols = {
            r['column_name']
            for r in self.clientdata_db.execute(col_q, {'table_name': table_name}).mappings().all()
        }

        updated = 0
        for upd in updates:
            row_id = upd.get('row_id')
            col = upd.get('column', '')
            value = upd.get('value')

            if not row_id or not col:
                continue

            # Block meta column edits
            if col.startswith('_src_'):
                logger.warning("Attempted edit of meta column %s — skipped", col)
                continue

            safe_col = self._safe_identifier(col)
            if safe_col not in valid_cols:
                logger.warning("Column %s not found in table %s — skipped", safe_col, table_name)
                continue

            update_sql = text(f"""
                UPDATE "{safe_table}"
                SET "{safe_col}" = :value
                WHERE "_src_id" = :row_id
            """)
            result = self.clientdata_db.execute(update_sql, {
                'value': value,
                'row_id': row_id,
            })
            updated += result.rowcount

        self.clientdata_db.commit()
        logger.info("Updated %d cells in table %s", updated, table_name)
        return updated

    # ──────────────────────────────────────────────────────────────────────
    # Bulk Column Formatting
    # ──────────────────────────────────────────────────────────────────────

    # Supported SQL expressions for each format operation
    FORMAT_OPS = {
        'trim': 'TRIM("{col}")',
        'uppercase': 'UPPER("{col}")',
        'lowercase': 'LOWER("{col}")',
        'titlecase': 'INITCAP("{col}")',
        'snakecase': "LOWER(REGEXP_REPLACE(TRIM(\"{col}\"), '[\\s\\-]+', '_', 'g'))",
        'remove_linebreaks': "REGEXP_REPLACE(\"{col}\", '[\\r\\n]+', ' ', 'g')",
        'remove_special_chars': "REGEXP_REPLACE(\"{col}\", '[^a-zA-Z0-9\\s.,@#\\-_/]', '', 'g')",
    }

    def format_column(
        self,
        source_table_id: str,
        column: str,
        operation: str,
    ) -> int:
        """Apply a formatting operation to ALL rows in a column (server-side).

        Returns number of rows affected.
        """
        if operation not in self.FORMAT_OPS:
            raise ValueError(f"Unsupported format operation: {operation}")

        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_table = self._safe_identifier(table_name)
        safe_col = self._safe_identifier(column)

        if safe_col.startswith('_src_'):
            raise ValueError(f'Cannot format meta column: {column}')

        # Validate column exists
        col_q = text("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :table_name AND column_name = :col
        """)
        exists = self.clientdata_db.execute(col_q, {
            'table_name': table_name, 'col': safe_col,
        }).scalar()
        if not exists:
            raise ValueError(f'Column {column} not found in table {table_name}')

        expr = self.FORMAT_OPS[operation].replace('{col}', safe_col)
        update_sql = text(f"""
            UPDATE "{safe_table}"
            SET "{safe_col}" = {expr}
            WHERE "{safe_col}" IS NOT NULL
        """)
        result = self.clientdata_db.execute(update_sql)
        self.clientdata_db.commit()

        affected = result.rowcount
        logger.info("Formatted column %s in %s with %s — %d rows", safe_col, table_name, operation, affected)
        return affected

    # ──────────────────────────────────────────────────────────────────────
    # Schema Editing
    # ──────────────────────────────────────────────────────────────────────

    def get_table_schema(self, source_table_id: str) -> List[Dict[str, Any]]:
        """Column definitions from source_table_definitions + live introspection."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']

        # Live introspection from information_schema
        query = text("""
            SELECT column_name, data_type, udt_name,
                   character_maximum_length, is_nullable, column_default,
                   ordinal_position
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = :table_name
            ORDER BY ordinal_position
        """)
        cols = self.clientdata_db.execute(query, {'table_name': table_name}).mappings().all()

        result = []
        for c in cols:
            col_dict = dict(c)
            # Build display type
            dt = col_dict['udt_name']
            max_len = col_dict.get('character_maximum_length')
            if max_len:
                dt = f"{dt}({max_len})"
            col_dict['display_type'] = dt.upper()
            result.append(col_dict)

        return result

    def add_column(
        self,
        source_table_id: str,
        name: str,
        data_type: str,
        nullable: bool = True,
        default_value: Optional[str] = None,
    ) -> Dict[str, Any]:
        """ALTER TABLE ADD COLUMN + update source_table_definitions."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_name = self._safe_identifier(name)
        pg_type = self._validate_pg_type(data_type)
        null_clause = '' if nullable else ' NOT NULL'
        default_clause = f" DEFAULT '{default_value}'" if default_value else ''

        ddl = f'ALTER TABLE "{table_name}" ADD COLUMN "{safe_name}" {pg_type}{null_clause}{default_clause}'
        self.clientdata_db.execute(text(ddl))

        # Update column_definitions in source_table_definitions
        self._append_column_definition(source_table_id, {
            'name': safe_name,
            'pg_type': pg_type,
            'is_nullable': nullable,
            'default': default_value,
        })

        self.clientdata_db.commit()
        return {'success': True, 'column': safe_name, 'table': table_name}

    def rename_column(
        self,
        source_table_id: str,
        old_name: str,
        new_name: str,
    ) -> Dict[str, Any]:
        """ALTER TABLE RENAME COLUMN + update definitions."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_old = self._safe_identifier(old_name)
        safe_new = self._safe_identifier(new_name)

        ddl = f'ALTER TABLE "{table_name}" RENAME COLUMN "{safe_old}" TO "{safe_new}"'
        self.clientdata_db.execute(text(ddl))

        # Update definitions
        self._rename_in_definitions(source_table_id, safe_old, safe_new)
        self.clientdata_db.commit()
        return {'success': True, 'old_name': safe_old, 'new_name': safe_new}

    def change_column_type(
        self,
        source_table_id: str,
        column_name: str,
        new_type: str,
    ) -> Dict[str, Any]:
        """ALTER TABLE ALTER COLUMN TYPE + update definitions."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_col = self._safe_identifier(column_name)
        pg_type = self._validate_pg_type(new_type)

        ddl = f'ALTER TABLE "{table_name}" ALTER COLUMN "{safe_col}" TYPE {pg_type} USING "{safe_col}"::{pg_type}'
        self.clientdata_db.execute(text(ddl))

        self._update_type_in_definitions(source_table_id, safe_col, pg_type)
        self.clientdata_db.commit()
        return {'success': True, 'column': safe_col, 'new_type': pg_type}

    def drop_column(
        self,
        source_table_id: str,
        column_name: str,
    ) -> Dict[str, Any]:
        """ALTER TABLE DROP COLUMN + update definitions."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        # Prevent dropping standard columns
        if column_name.startswith('_src_'):
            raise ValueError(f'Cannot drop standard column: {column_name}')

        table_name = detail['table_name']
        safe_col = self._safe_identifier(column_name)

        ddl = f'ALTER TABLE "{table_name}" DROP COLUMN "{safe_col}"'
        self.clientdata_db.execute(text(ddl))

        self._remove_from_definitions(source_table_id, safe_col)
        self.clientdata_db.commit()
        return {'success': True, 'column': safe_col, 'table': table_name}

    def reorder_columns(
        self,
        source_table_id: str,
        ordered_names: List[str],
    ) -> Dict[str, Any]:
        """Update column_definitions order (PG doesn't support physical reorder)."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        col_defs = detail.get('column_definitions', [])
        if isinstance(col_defs, str):
            col_defs = json.loads(col_defs)

        name_map = {c['name']: c for c in col_defs}
        reordered = [name_map[n] for n in ordered_names if n in name_map]
        # Append any missing columns at end
        seen = {n for n in ordered_names}
        for c in col_defs:
            if c['name'] not in seen:
                reordered.append(c)

        update_q = text("""
            UPDATE source_table_definitions
            SET column_definitions = :col_defs,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(update_q, {
            'id': source_table_id,
            'col_defs': json.dumps(reordered),
        })
        self.clientdata_db.commit()
        return {'success': True, 'ordered_count': len(reordered)}

    # ──────────────────────────────────────────────────────────────────────
    # Stats
    # ──────────────────────────────────────────────────────────────────────

    def get_table_stats(self, source_table_id: str) -> Dict[str, Any]:
        """Row count, null counts per column, distinct counts."""
        detail = self.get_table_details(source_table_id)
        if not detail:
            raise ValueError(f'Source table {source_table_id} not found')

        table_name = detail['table_name']
        safe_table = self._safe_identifier(table_name)

        # Row count
        row_count = self.clientdata_db.execute(
            text(f'SELECT COUNT(*) FROM "{safe_table}"')
        ).scalar() or 0

        # Column stats
        schema = self.get_table_schema(source_table_id)
        column_stats = []
        for col in schema:
            col_name = col['column_name']
            if col_name.startswith('_src_'):
                continue
            safe_col = self._safe_identifier(col_name)
            try:
                stats_q = text(f"""
                    SELECT
                        COUNT(*) - COUNT("{safe_col}") AS null_count,
                        COUNT(DISTINCT "{safe_col}") AS distinct_count
                    FROM "{safe_table}"
                """)
                r = self.clientdata_db.execute(stats_q).mappings().first()
                column_stats.append({
                    'column_name': col_name,
                    'null_count': r['null_count'] if r else 0,
                    'distinct_count': r['distinct_count'] if r else 0,
                    'data_type': col.get('display_type', ''),
                })
            except Exception:
                column_stats.append({
                    'column_name': col_name,
                    'null_count': 0,
                    'distinct_count': 0,
                })

        return {
            'table_name': table_name,
            'row_count': row_count,
            'column_count': len(schema),
            'column_stats': column_stats,
        }

    # ──────────────────────────────────────────────────────────────────────
    # Drop Table
    # ──────────────────────────────────────────────────────────────────────

    def drop_table(self, source_table_id: str, force: bool = False) -> Dict[str, Any]:
        """Drop source table and mark definition as inactive."""
        from services.source_table_generation_service import SourceTableGenerationService
        gen_svc = SourceTableGenerationService(
            platform_db=self.db,
            clientdata_db=self.clientdata_db,
        )
        return gen_svc.drop_source_table(UUID(source_table_id), force=force)

    # ──────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────

    def _get_file_info(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Cross-DB: get file info from platform DB."""
        try:
            query = text("""
                SELECT file_id, original_filename, record_count, column_count
                FROM file_catalog
                WHERE file_id = :file_id AND is_deleted = false
            """)
            row = self.db.execute(query, {'file_id': str(file_id)}).mappings().first()
            return dict(row) if row else None
        except Exception:
            return None

    def _safe_identifier(self, name: str) -> str:
        """Sanitize identifier to prevent SQL injection."""
        clean = re.sub(r'[^a-zA-Z0-9_]', '', name)
        if not clean:
            raise ValueError(f'Invalid identifier: {name}')
        return clean

    def _validate_pg_type(self, data_type: str) -> str:
        """Validate and normalize PG type."""
        # Extract base type (e.g., VARCHAR(100) -> VARCHAR)
        base = re.split(r'[(\s]', data_type.upper().strip())[0]
        if base not in ALLOWED_PG_TYPES:
            raise ValueError(f'Unsupported type: {data_type}. Allowed: {", ".join(sorted(ALLOWED_PG_TYPES))}')
        return data_type.strip()

    def _append_column_definition(self, source_table_id: str, col_def: Dict) -> None:
        """Append a column to the JSON column_definitions array."""
        query = text("SELECT column_definitions, total_columns FROM source_table_definitions WHERE id = :id")
        row = self.clientdata_db.execute(query, {'id': source_table_id}).mappings().first()
        if not row:
            return

        defs = row['column_definitions']
        if isinstance(defs, str):
            defs = json.loads(defs)
        defs = defs or []
        defs.append(col_def)

        update_q = text("""
            UPDATE source_table_definitions
            SET column_definitions = :col_defs,
                total_columns = :total,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(update_q, {
            'id': source_table_id,
            'col_defs': json.dumps(defs),
            'total': len(defs),
        })

    def _rename_in_definitions(self, source_table_id: str, old_name: str, new_name: str) -> None:
        query = text("SELECT column_definitions FROM source_table_definitions WHERE id = :id")
        row = self.clientdata_db.execute(query, {'id': source_table_id}).mappings().first()
        if not row:
            return
        defs = row['column_definitions']
        if isinstance(defs, str):
            defs = json.loads(defs)
        for d in (defs or []):
            if d.get('name') == old_name:
                d['name'] = new_name
                break
        update_q = text("""
            UPDATE source_table_definitions
            SET column_definitions = :col_defs, updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(update_q, {'id': source_table_id, 'col_defs': json.dumps(defs)})

    def _update_type_in_definitions(self, source_table_id: str, col_name: str, new_type: str) -> None:
        query = text("SELECT column_definitions FROM source_table_definitions WHERE id = :id")
        row = self.clientdata_db.execute(query, {'id': source_table_id}).mappings().first()
        if not row:
            return
        defs = row['column_definitions']
        if isinstance(defs, str):
            defs = json.loads(defs)
        for d in (defs or []):
            if d.get('name') == col_name:
                d['pg_type'] = new_type
                break
        update_q = text("""
            UPDATE source_table_definitions
            SET column_definitions = :col_defs, updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(update_q, {'id': source_table_id, 'col_defs': json.dumps(defs)})

    def _remove_from_definitions(self, source_table_id: str, col_name: str) -> None:
        query = text("SELECT column_definitions, total_columns FROM source_table_definitions WHERE id = :id")
        row = self.clientdata_db.execute(query, {'id': source_table_id}).mappings().first()
        if not row:
            return
        defs = row['column_definitions']
        if isinstance(defs, str):
            defs = json.loads(defs)
        defs = [d for d in (defs or []) if d.get('name') != col_name]
        update_q = text("""
            UPDATE source_table_definitions
            SET column_definitions = :col_defs,
                total_columns = :total,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(update_q, {
            'id': source_table_id,
            'col_defs': json.dumps(defs),
            'total': len(defs),
        })
