"""
ResponseTableService — Dynamic Response Table Creation from Oracle Responses
═══════════════════════════════════════════════════════════════════════════════

Replaces the fixed-schema approach (hardcoded oracle_supplier_id, oracle_customer_id)
with dynamically created response tables whose schema is inferred from actual
Oracle Fusion POST responses.

Flow:
1. First response for an endpoint+execution → infer schema from JSON keys
2. Generate DDL with standard columns + response-specific columns
3. Create physical table `resp_{endpoint_code}_{exec_short_id}` in Client Data DB
4. Register in `reference_table_definitions` with reference_type='oracle_response'
5. Insert response row
6. Subsequent responses → append rows (ALTER TABLE ADD COLUMN if new fields appear)

Standard columns (every resp_* table):
    _resp_id              UUID PK (auto-generated)
    _src_id               UUID          — links to source table record
    _load_id              UUID          — links to load table record
    _load_execution_id    UUID          — which load execution produced this
    _response_received_at TIMESTAMP     — when response arrived
    _http_status_code     INTEGER       — HTTP status from Oracle
    _oracle_environment   VARCHAR(50)   — e.g., TEST, PROD
    _is_active            BOOLEAN       — active flag

Entity-agnostic: works for Suppliers, Customers, Items, any Oracle entity.
"""

import re
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List, Set
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.table_registry_clientdata_models import ReferenceTableDefinition

logger = logging.getLogger(__name__)

# Safe SQL identifier
_IDENT_RE = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$')

# Standard columns for every resp_* table
_STANDARD_COLUMNS = [
    ("_resp_id", "UUID PRIMARY KEY DEFAULT gen_random_uuid()"),
    ("_src_id", "UUID"),
    ("_load_id", "UUID"),
    ("_load_execution_id", "UUID"),
    ("_response_received_at", "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP"),
    ("_http_status_code", "INTEGER"),
    ("_oracle_environment", "VARCHAR(50)"),
    ("_is_active", "BOOLEAN NOT NULL DEFAULT true"),
]

_STANDARD_COL_NAMES = {name for name, _ in _STANDARD_COLUMNS}

# Oracle response keys that should NOT become columns (nested objects/arrays)
_SKIP_KEYS = {"links", "Links"}


class ResponseTableService:
    """
    Dynamically create and populate response tables from Oracle Fusion
    POST responses. Schema is inferred from the actual JSON response data.
    """

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        # Cache of tables we know exist (avoids repeated information_schema checks)
        self._known_tables: Set[str] = set()
        self._known_columns: Dict[str, Set[str]] = {}

    # ═══════════════════════════════════════════════════════════════════════
    # Public API
    # ═══════════════════════════════════════════════════════════════════════

    def capture_response(
        self,
        endpoint_code: str,
        execution_id: str,
        response_data: Dict[str, Any],
        src_id: Optional[str] = None,
        load_id: Optional[str] = None,
        http_status_code: Optional[int] = None,
        oracle_environment: Optional[str] = None,
        project_id: Optional[str] = None,
        endpoint_name: Optional[str] = None,
    ) -> str:
        """
        Capture an Oracle POST response into a dynamic response table.

        On first call for an endpoint+execution: creates the physical table
        and registers it in reference_table_definitions.
        On subsequent calls: appends rows (with ALTER TABLE if new fields appear).

        Args:
            endpoint_code: Oracle endpoint code (e.g., 'suppliers')
            execution_id: Load execution UUID
            response_data: Full JSON response from Oracle POST
            src_id: Source record UUID
            load_id: Load table record UUID
            http_status_code: HTTP status code from Oracle
            oracle_environment: Environment name (TEST, PROD)
            project_id: Project UUID (for registry)
            endpoint_name: Human-readable endpoint name (for registry display_name)

        Returns:
            The response table name
        """
        # Build table name: resp_{endpoint_code}_{exec_short_id}
        exec_short = str(execution_id).replace("-", "")[:12]
        table_name = f"resp_{endpoint_code}_{exec_short}".lower()

        # Sanitize table name
        table_name = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)[:63]
        if not _IDENT_RE.match(table_name):
            logger.error(f"Invalid response table name: {table_name}")
            return table_name

        # Infer columns from response data (flat scalar fields only)
        response_columns = self._infer_columns(response_data)

        # Ensure table exists (create if needed)
        if table_name not in self._known_tables:
            self._ensure_table(
                table_name, response_columns,
                endpoint_code=endpoint_code,
                execution_id=execution_id,
                project_id=project_id,
                endpoint_name=endpoint_name,
            )

        # Check for new columns (ALTER TABLE ADD COLUMN)
        self._ensure_columns(table_name, response_columns)

        # Insert the response row
        self._insert_response_row(
            table_name=table_name,
            response_data=response_data,
            response_columns=response_columns,
            src_id=src_id,
            load_id=load_id,
            execution_id=execution_id,
            http_status_code=http_status_code,
            oracle_environment=oracle_environment,
        )

        return table_name

    def get_response_table_name(
        self, endpoint_code: str, execution_id: str,
    ) -> str:
        """Get the expected response table name for an endpoint+execution."""
        exec_short = str(execution_id).replace("-", "")[:12]
        table_name = f"resp_{endpoint_code}_{exec_short}".lower()
        return re.sub(r'[^a-zA-Z0-9_]', '_', table_name)[:63]

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Schema Inference
    # ═══════════════════════════════════════════════════════════════════════

    def _infer_columns(
        self, response_data: Dict[str, Any],
    ) -> Dict[str, str]:
        """
        Infer PostgreSQL column definitions from a JSON response.
        Only processes flat scalar values (strings, numbers, booleans).
        Nested objects/arrays are stored as JSONB.
        """
        columns: Dict[str, str] = {}

        for key, value in response_data.items():
            if key in _SKIP_KEYS:
                continue

            # Sanitize column name
            col_name = re.sub(r'[^a-zA-Z0-9_]', '_', key)
            if not col_name or col_name in _STANDARD_COL_NAMES:
                continue

            pg_type = self._infer_pg_type(value)
            columns[col_name] = pg_type

        return columns

    @staticmethod
    def _infer_pg_type(value: Any) -> str:
        """Infer PostgreSQL type from a Python value."""
        if value is None:
            return "TEXT"  # Unknown — default to TEXT
        if isinstance(value, bool):
            return "BOOLEAN"
        if isinstance(value, int):
            if abs(value) > 2_147_483_647:
                return "BIGINT"
            return "INTEGER"
        if isinstance(value, float):
            return "NUMERIC"
        if isinstance(value, (dict, list)):
            return "JSONB"
        # Default: TEXT for strings and anything else
        return "TEXT"

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Table Creation
    # ═══════════════════════════════════════════════════════════════════════

    def _ensure_table(
        self,
        table_name: str,
        response_columns: Dict[str, str],
        endpoint_code: str,
        execution_id: str,
        project_id: Optional[str] = None,
        endpoint_name: Optional[str] = None,
    ):
        """Create the response table if it doesn't exist."""
        # Check if physical table exists
        check_sql = text(
            "SELECT EXISTS ("
            "  SELECT 1 FROM information_schema.tables "
            "  WHERE table_schema = 'public' AND table_name = :table_name"
            ")"
        )
        exists = self.clientdata_db.execute(
            check_sql, {"table_name": table_name}
        ).scalar()

        if exists:
            # Load existing columns into cache
            self._load_existing_columns(table_name)
            self._known_tables.add(table_name)
            return

        # Generate DDL
        all_cols = [f'"{name}" {dtype}' for name, dtype in _STANDARD_COLUMNS]
        for col_name, pg_type in response_columns.items():
            all_cols.append(f'"{col_name}" {pg_type}')

        ddl = f'CREATE TABLE "public"."{table_name}" (\n    ' + ",\n    ".join(all_cols) + "\n);"

        logger.info(f"Creating response table: {table_name} ({len(response_columns)} response columns)")
        self.clientdata_db.execute(text(ddl))

        # Add index on _src_id and _load_execution_id
        idx_src = f"ix_{table_name}_src_id"
        idx_exec = f"ix_{table_name}_exec_id"
        self.clientdata_db.execute(text(
            f'CREATE INDEX IF NOT EXISTS "{idx_src}" ON "public"."{table_name}" ("_src_id")'
        ))
        self.clientdata_db.execute(text(
            f'CREATE INDEX IF NOT EXISTS "{idx_exec}" ON "public"."{table_name}" ("_load_execution_id")'
        ))
        self.clientdata_db.commit()

        # Register in reference_table_definitions
        self._register_table(
            table_name, response_columns,
            endpoint_code=endpoint_code,
            execution_id=execution_id,
            project_id=project_id,
            endpoint_name=endpoint_name,
        )

        # Cache
        self._known_tables.add(table_name)
        self._known_columns[table_name] = set(response_columns.keys()) | _STANDARD_COL_NAMES

    def _register_table(
        self,
        table_name: str,
        response_columns: Dict[str, str],
        endpoint_code: str,
        execution_id: str,
        project_id: Optional[str] = None,
        endpoint_name: Optional[str] = None,
    ):
        """Register the response table in reference_table_definitions."""
        col_defs = []
        for col_name, pg_type in response_columns.items():
            col_defs.append({
                "name": col_name,
                "data_type": pg_type,
                "source": "oracle_response",
            })

        display_name = f"Response: {endpoint_name or endpoint_code}"

        ref_def = ReferenceTableDefinition(
            id=uuid4(),
            table_name=table_name,
            display_name=display_name,
            description=(
                f"Dynamic response table for {endpoint_code} "
                f"(execution {execution_id[:8]})"
            ),
            reference_type="oracle_response",
            source_object_name=endpoint_code,
            project_id=UUID(project_id) if project_id else None,
            column_definitions=col_defs,
            key_columns=[],
            column_count=len(response_columns) + len(_STANDARD_COLUMNS),
            row_count=0,
            extraction_status="active",
            is_active=True,
            is_system=True,
            created_by="system",
        )
        self.clientdata_db.add(ref_def)
        self.clientdata_db.commit()
        logger.info(f"Registered response table: {table_name} (reference_type=oracle_response)")

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Dynamic Column Addition
    # ═══════════════════════════════════════════════════════════════════════

    def _load_existing_columns(self, table_name: str):
        """Load existing columns from information_schema into cache."""
        col_sql = text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = :table_name"
        )
        result = self.clientdata_db.execute(col_sql, {"table_name": table_name})
        existing = {row[0] for row in result.fetchall()}
        self._known_columns[table_name] = existing

    def _ensure_columns(self, table_name: str, response_columns: Dict[str, str]):
        """Add any new columns that appeared in this response."""
        if table_name not in self._known_columns:
            self._load_existing_columns(table_name)

        existing = self._known_columns[table_name]
        new_cols = {col: pg_type for col, pg_type in response_columns.items()
                    if col not in existing}

        if not new_cols:
            return

        for col_name, pg_type in new_cols.items():
            if not _IDENT_RE.match(col_name):
                continue
            alter_sql = text(
                f'ALTER TABLE "public"."{table_name}" '
                f'ADD COLUMN IF NOT EXISTS "{col_name}" {pg_type}'
            )
            try:
                self.clientdata_db.execute(alter_sql)
            except Exception as e:
                logger.warning(f"Failed to add column {col_name} to {table_name}: {e}")

        self.clientdata_db.commit()

        # Update cache
        existing.update(new_cols.keys())

        # Update column_count in registry
        ref_def = (
            self.clientdata_db.query(ReferenceTableDefinition)
            .filter(ReferenceTableDefinition.table_name == table_name)
            .first()
        )
        if ref_def:
            ref_def.column_count = len(existing)

            # Append new column definitions
            col_defs = ref_def.column_definitions or []
            existing_names = {c.get("name") for c in col_defs if isinstance(c, dict)}
            for col_name, pg_type in new_cols.items():
                if col_name not in existing_names:
                    col_defs.append({
                        "name": col_name,
                        "data_type": pg_type,
                        "source": "oracle_response",
                        "added_dynamically": True,
                    })
            ref_def.column_definitions = col_defs
            self.clientdata_db.commit()

        logger.info(f"Added {len(new_cols)} new columns to {table_name}: {list(new_cols.keys())}")

    # ═══════════════════════════════════════════════════════════════════════
    # Internal: Row Insertion
    # ═══════════════════════════════════════════════════════════════════════

    def _insert_response_row(
        self,
        table_name: str,
        response_data: Dict[str, Any],
        response_columns: Dict[str, str],
        src_id: Optional[str] = None,
        load_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        http_status_code: Optional[int] = None,
        oracle_environment: Optional[str] = None,
    ):
        """Insert a response row into the response table."""
        cols: List[str] = []
        params: Dict[str, Any] = {}

        # Standard columns
        if src_id:
            cols.append("_src_id")
            params["p_src_id"] = src_id
        if load_id:
            cols.append("_load_id")
            params["p_load_id"] = load_id
        if execution_id:
            cols.append("_load_execution_id")
            params["p_exec_id"] = execution_id
        if http_status_code is not None:
            cols.append("_http_status_code")
            params["p_http_code"] = http_status_code
        if oracle_environment:
            cols.append("_oracle_environment")
            params["p_oracle_env"] = oracle_environment

        # Response data columns
        for col_name in response_columns:
            key = response_data.get(col_name)
            # Also try original key (before sanitization)
            if key is None:
                for orig_key, value in response_data.items():
                    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', orig_key)
                    if sanitized == col_name:
                        key = value
                        break

            if key is not None:
                param_name = f"p_{col_name}"
                cols.append(col_name)
                if isinstance(key, (dict, list)):
                    params[param_name] = json.dumps(key, default=str)
                else:
                    params[param_name] = key

        if not cols:
            return

        # Build parameterized insert
        placeholders = []
        for c in cols:
            if c.startswith("_"):
                # Standard column — param name is different
                std_map = {
                    "_src_id": "p_src_id",
                    "_load_id": "p_load_id",
                    "_load_execution_id": "p_exec_id",
                    "_http_status_code": "p_http_code",
                    "_oracle_environment": "p_oracle_env",
                }
                placeholders.append(f":{std_map[c]}")
            else:
                placeholders.append(f":p_{c}")

        col_str = ", ".join([f'"{c}"' for c in cols])
        val_str = ", ".join(placeholders)

        sql = text(
            f'INSERT INTO "public"."{table_name}" ({col_str}) VALUES ({val_str})'
        )

        try:
            self.clientdata_db.execute(sql, params)
            self.clientdata_db.commit()
        except Exception as e:
            self.clientdata_db.rollback()
            logger.error(f"Failed to insert response row into {table_name}: {e}")
            raise

        # Update row count in registry
        ref_def = (
            self.clientdata_db.query(ReferenceTableDefinition)
            .filter(ReferenceTableDefinition.table_name == table_name)
            .first()
        )
        if ref_def:
            ref_def.row_count = (ref_def.row_count or 0) + 1
            self.clientdata_db.commit()

    # ═══════════════════════════════════════════════════════════════════════
    # Cache Management
    # ═══════════════════════════════════════════════════════════════════════

    def clear_caches(self):
        """Clear internal caches."""
        self._known_tables.clear()
        self._known_columns.clear()
