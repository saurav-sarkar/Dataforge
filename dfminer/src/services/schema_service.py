"""
DFMiner — Schema Service
Oracle Fusion schema introspection using curated catalog + BIP column discovery.

Fusion Cloud SaaS restricts DBMS_XMLGEN from accessing data dictionary views
(USER_TABLES, ALL_TAB_COLUMNS), so we use:
  - Curated catalog for table listing (fusion_catalog.py)
  - SELECT * FROM table WHERE ROWNUM <= 10 for column discovery via BIP
"""
import logging
import re

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.core.encryption import decrypt_value
from src.models.connection import DFMinerConnection
from src.schemas.schema import (
    SchemaTableInfo,
    SchemaColumnInfo,
    SchemaTablesResponse,
    SchemaColumnsResponse,
    SchemaIndexInfo,
    SchemaIndexResponse,
    SchemaPackageInfo,
    SchemaPackagesResponse,
    AutocompleteItem,
    AutocompleteResponse,
)
from src.services.bip_adapter import (
    execute_sql,
    get_session_or_authenticate,
    BIPAuthError,
    BIPAdapterError,
)
from src.services.bip_session import session_manager
from src.services.schema_cache import schema_cache
from src.services.fusion_catalog import (
    get_catalog_tables,
    search_catalog,
    detect_module,
)

logger = logging.getLogger(__name__)


# ─── Module Detection (re-exported from catalog for backward compat) ─────────
# detect_module is imported from fusion_catalog above


# ─── Column Discovery SQL ────────────────────────────────────────────────────
# Since USER_TAB_COLUMNS is inaccessible via DBMS_XMLGEN in Fusion Cloud,
# we discover columns by sampling rows from the table.  DBMS_XMLGEN omits
# NULL columns per-row, so we sample several rows to collect the full set.

_SQL_DISCOVER_COLUMNS = "SELECT * FROM {table_name} WHERE ROWNUM <= 10"

# Index discovery — requires access to data dictionary views
# Works on on-prem Oracle; blocked on Fusion Cloud SaaS via DBMS_XMLGEN
_SQL_TABLE_INDEXES = (
    "SELECT i.INDEX_NAME, i.INDEX_TYPE, i.UNIQUENESS, ic.COLUMN_NAME, ic.COLUMN_POSITION "
    "FROM ALL_INDEXES i "
    "JOIN ALL_IND_COLUMNS ic ON i.INDEX_NAME = ic.INDEX_NAME AND i.TABLE_OWNER = ic.INDEX_OWNER "
    "WHERE i.TABLE_NAME = '{table_name}' "
    "ORDER BY i.INDEX_NAME, ic.COLUMN_POSITION"
)

# Package/procedure/function discovery
_SQL_PACKAGES = (
    "SELECT OBJECT_NAME, OBJECT_TYPE, STATUS "
    "FROM ALL_OBJECTS "
    "WHERE OBJECT_TYPE IN ('PACKAGE', 'PROCEDURE', 'FUNCTION') "
    "AND OWNER = SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA') "
    "ORDER BY OBJECT_TYPE, OBJECT_NAME"
)


class SchemaService:
    def __init__(self, db: Session):
        self.db = db

    def _get_connection(self, connection_id: str, user_id: str) -> DFMinerConnection:
        """Get and validate a connection."""
        conn = (
            self.db.query(DFMinerConnection)
            .filter(DFMinerConnection.id == connection_id)
            .filter(DFMinerConnection.created_by == user_id)
            .filter(DFMinerConnection.is_active.is_(True))
            .first()
        )
        if not conn:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found or inactive",
            )
        return conn

    def _require_bip(self, conn: DFMinerConnection) -> None:
        """Ensure BIP SQL passthrough is available on this connection."""
        if conn.bip_setup_status != "available":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Schema browsing requires BIP SQL Passthrough. "
                    "Open Connection Settings and click 'Setup BIP' first."
                ),
            )

    def _get_token(self, conn: DFMinerConnection) -> str:
        """Get auth token for a connection (cached or fresh)."""
        password = decrypt_value(conn.password_encrypted)
        try:
            return get_session_or_authenticate(
                conn.id, conn.pod_url, conn.username, password
            )
        except BIPAuthError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Authentication failed: {e}",
            )

    def _execute_metadata_query(
        self, conn: DFMinerConnection, token: str, sql: str
    ) -> tuple[list[str], list[list]]:
        """Execute a metadata query with auth retry."""
        report_path = conn.bip_report_path or "/Custom/DFMiner/DFMiner_SQL.xdo"
        try:
            columns, rows, _ = execute_sql(
                pod_url=conn.pod_url,
                session_token=token,
                sql=sql,
                max_rows=15000,
                timeout=conn.query_timeout_seconds,
                api_base_path=conn.api_base_path,
                rest_api_version=conn.rest_api_version,
                report_path=report_path,
            )
            return columns, rows
        except BIPAuthError:
            # Retry with fresh token
            session_manager.invalidate(conn.id)
            password = decrypt_value(conn.password_encrypted)
            try:
                token = get_session_or_authenticate(
                    conn.id, conn.pod_url, conn.username, password
                )
                columns, rows, _ = execute_sql(
                    pod_url=conn.pod_url,
                    session_token=token,
                    sql=sql,
                    max_rows=15000,
                    timeout=conn.query_timeout_seconds,
                    api_base_path=conn.api_base_path,
                    rest_api_version=conn.rest_api_version,
                    report_path=report_path,
                )
                return columns, rows
            except BIPAdapterError as e:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Schema query failed: {e}",
                )
        except BIPAdapterError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Schema query failed: {e}",
            )

    # ─── List Tables ─────────────────────────────────────────────────────────

    def list_tables(
        self,
        connection_id: str,
        user_id: str,
        search: str | None = None,
        include_views: bool = False,
        force_refresh: bool = False,
    ) -> SchemaTablesResponse:
        """
        List tables from the curated Fusion Cloud catalog.

        Dictionary views (USER_TABLES) are not accessible via DBMS_XMLGEN in
        Fusion Cloud SaaS, so we use a curated catalog of known tables.
        Users can still query any table by name in the SQL editor.
        """
        conn = self._get_connection(connection_id, user_id)

        # Check cache first (only for full list, not searches)
        if not search and not force_refresh:
            cached, age = schema_cache.get_tables(connection_id)
            if cached is not None:
                tables = cached
                result = [SchemaTableInfo(**t) for t in tables]
                if not include_views:
                    result = [t for t in result if t.table_type == "TABLE"]
                return SchemaTablesResponse(
                    tables=result,
                    total=len(result),
                    cached=True,
                    cache_age_seconds=age,
                )

        # Use curated catalog (no BIP query needed for table listing)
        if search:
            safe_search = re.sub(r"[^A-Za-z0-9_%]", "", search).upper()
            catalog = search_catalog(safe_search)
        else:
            catalog = get_catalog_tables()

        tables: list[dict] = []
        for entry in catalog:
            tables.append({
                "table_name": entry["table_name"],
                "table_type": entry["table_type"],
                "num_rows": entry.get("num_rows"),
                "module": entry.get("module"),
            })

        # Cache the full result (not search results)
        if not search:
            schema_cache.put_tables(connection_id, tables)

        result = [SchemaTableInfo(**t) for t in tables]
        return SchemaTablesResponse(
            tables=result,
            total=len(result),
            cached=False,
        )

    # ─── List Columns ────────────────────────────────────────────────────────

    def list_columns(
        self,
        connection_id: str,
        user_id: str,
        table_name: str,
    ) -> SchemaColumnsResponse:
        """
        Discover columns for a table by sampling rows via BIP.

        Since USER_TAB_COLUMNS is inaccessible via DBMS_XMLGEN, we run
        SELECT * FROM table WHERE ROWNUM <= 10 and extract column names
        from the DBMS_XMLGEN XML output.  NULL columns are omitted per-row,
        so we sample multiple rows to collect the full column set.
        """
        conn = self._get_connection(connection_id, user_id)
        self._require_bip(conn)

        # Sanitize table name
        safe_name = re.sub(r"[^A-Za-z0-9_$#]", "", table_name).upper()
        if not safe_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid table name",
            )

        # Check cache
        cached = schema_cache.get_columns(connection_id, safe_name)
        if cached is not None:
            cols = [SchemaColumnInfo(**c) for c in cached]
            return SchemaColumnsResponse(
                table_name=safe_name,
                columns=cols,
                total=len(cols),
                cached=True,
            )

        token = self._get_token(conn)
        sql = _SQL_DISCOVER_COLUMNS.format(table_name=safe_name)

        try:
            columns, rows = self._execute_metadata_query(conn, token, sql)
        except HTTPException as e:
            # If the table doesn't exist, return empty columns
            if "ORA-00942" in str(e.detail):
                logger.warning("Table %s not accessible: %s", safe_name, e.detail)
                return SchemaColumnsResponse(
                    table_name=safe_name,
                    columns=[],
                    total=0,
                    cached=False,
                )
            raise

        # Build column info from discovered column names
        # We don't have data types from this approach — infer from sample data
        result_cols: list[dict] = []
        for idx, col_name in enumerate(columns):
            data_type = _infer_data_type(rows, idx)
            result_cols.append({
                "column_name": col_name,
                "data_type": data_type,
                "data_length": None,
                "data_precision": None,
                "data_scale": None,
                "nullable": "Y",  # Unknown — assume nullable
                "column_id": idx + 1,
            })

        # Cache columns
        schema_cache.put_columns(connection_id, safe_name, result_cols)

        parsed = [SchemaColumnInfo(**c) for c in result_cols]
        return SchemaColumnsResponse(
            table_name=safe_name,
            columns=parsed,
            total=len(parsed),
            cached=False,
        )

    # ─── List Indexes ─────────────────────────────────────────────────────────

    def list_indexes(
        self,
        connection_id: str,
        user_id: str,
        table_name: str,
    ) -> SchemaIndexResponse:
        """
        Discover indexes for a table via data dictionary views.

        This queries ALL_INDEXES + ALL_IND_COLUMNS. On Fusion Cloud SaaS,
        DBMS_XMLGEN cannot access these views, so this gracefully returns
        an empty list. On on-prem Oracle, full index metadata is returned.
        """
        conn = self._get_connection(connection_id, user_id)
        self._require_bip(conn)

        safe_name = re.sub(r"[^A-Za-z0-9_$#]", "", table_name).upper()
        if not safe_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid table name",
            )

        # Check cache
        cached = schema_cache.get_indexes(connection_id, safe_name)
        if cached is not None:
            indexes = [SchemaIndexInfo(**idx) for idx in cached]
            return SchemaIndexResponse(
                table_name=safe_name,
                indexes=indexes,
                total=len(indexes),
                cached=True,
            )

        token = self._get_token(conn)
        sql = _SQL_TABLE_INDEXES.format(table_name=safe_name)

        try:
            columns, rows = self._execute_metadata_query(conn, token, sql)
        except HTTPException:
            # Data dictionary views blocked — return empty (Fusion Cloud SaaS)
            logger.info("Index query blocked for %s (expected on Fusion Cloud)", safe_name)
            schema_cache.put_indexes(connection_id, safe_name, [])
            return SchemaIndexResponse(
                table_name=safe_name, indexes=[], total=0, cached=False
            )

        # Parse rows into index groups
        col_map = {c.upper(): i for i, c in enumerate(columns)}
        idx_name_i = col_map.get("INDEX_NAME", 0)
        idx_type_i = col_map.get("INDEX_TYPE", 1)
        uniq_i = col_map.get("UNIQUENESS", 2)
        col_name_i = col_map.get("COLUMN_NAME", 3)

        index_map: dict[str, dict] = {}
        for row in rows:
            name = str(row[idx_name_i]) if idx_name_i < len(row) else None
            if not name:
                continue
            if name not in index_map:
                index_map[name] = {
                    "index_name": name,
                    "index_type": str(row[idx_type_i]) if idx_type_i < len(row) else "NORMAL",
                    "uniqueness": str(row[uniq_i]) if uniq_i < len(row) else "NONUNIQUE",
                    "columns": [],
                }
            col = str(row[col_name_i]) if col_name_i < len(row) else None
            if col:
                index_map[name]["columns"].append(col)

        result = list(index_map.values())
        schema_cache.put_indexes(connection_id, safe_name, result)

        indexes = [SchemaIndexInfo(**idx) for idx in result]
        return SchemaIndexResponse(
            table_name=safe_name, indexes=indexes, total=len(indexes), cached=False
        )

    # ─── List Packages / Procedures / Functions ───────────────────────────────

    def list_packages(
        self,
        connection_id: str,
        user_id: str,
        search: str | None = None,
        force_refresh: bool = False,
    ) -> SchemaPackagesResponse:
        """
        List packages, procedures, and functions from the schema.

        Queries ALL_OBJECTS for the current schema owner. On Fusion Cloud SaaS,
        DBMS_XMLGEN cannot access ALL_OBJECTS, so this gracefully returns
        an empty list.
        """
        conn = self._get_connection(connection_id, user_id)
        self._require_bip(conn)

        # Check cache (only for full list, not searches)
        if not search and not force_refresh:
            cached, age = schema_cache.get_packages(connection_id)
            if cached is not None:
                objects = [SchemaPackageInfo(**p) for p in cached]
                return SchemaPackagesResponse(
                    objects=objects,
                    total=len(objects),
                    cached=True,
                    cache_age_seconds=age,
                )

        token = self._get_token(conn)

        try:
            columns, rows = self._execute_metadata_query(conn, token, _SQL_PACKAGES)
        except HTTPException:
            # Data dictionary views blocked — return empty (Fusion Cloud SaaS)
            logger.info("Package query blocked (expected on Fusion Cloud)")
            if not search:
                schema_cache.put_packages(connection_id, [])
            return SchemaPackagesResponse(objects=[], total=0, cached=False)

        # Parse rows
        col_map = {c.upper(): i for i, c in enumerate(columns)}
        name_i = col_map.get("OBJECT_NAME", 0)
        type_i = col_map.get("OBJECT_TYPE", 1)
        status_i = col_map.get("STATUS", 2)

        result: list[dict] = []
        for row in rows:
            obj_name = str(row[name_i]) if name_i < len(row) else None
            if not obj_name:
                continue
            result.append({
                "object_name": obj_name,
                "object_type": str(row[type_i]) if type_i < len(row) else "PACKAGE",
                "status": str(row[status_i]) if status_i < len(row) else "VALID",
            })

        # Apply search filter
        if search:
            safe_search = search.upper()
            result = [p for p in result if safe_search in p["object_name"]]
        else:
            schema_cache.put_packages(connection_id, result)

        objects = [SchemaPackageInfo(**p) for p in result]
        return SchemaPackagesResponse(
            objects=objects, total=len(objects), cached=False
        )

    # ─── Autocomplete ────────────────────────────────────────────────────────

    def autocomplete(
        self,
        connection_id: str,
        user_id: str,
        query: str,
        table_context: str | None = None,
    ) -> AutocompleteResponse:
        """
        Get autocomplete suggestions.
        - If table_context is provided, return columns for that table.
        - Otherwise, return matching table names.
        """
        items: list[AutocompleteItem] = []
        q = query.upper().strip()

        if table_context:
            # Return columns for the specified table
            try:
                col_resp = self.list_columns(connection_id, user_id, table_context)
                for col in col_resp.columns:
                    if q and not col.column_name.upper().startswith(q):
                        continue
                    detail_parts = [col.data_type]
                    if col.data_length:
                        detail_parts.append(f"({col.data_length})")
                    if col.nullable == "N":
                        detail_parts.append("NOT NULL")
                    items.append(AutocompleteItem(
                        label=col.column_name,
                        kind="column",
                        detail=" ".join(detail_parts),
                        insert_text=col.column_name,
                    ))
            except HTTPException:
                pass
        else:
            # Return matching table names from cache or catalog
            cached, _ = schema_cache.get_tables(connection_id)
            source = cached if cached else get_catalog_tables()
            if source:
                for t in source:
                    name = t["table_name"]
                    if q and not name.upper().startswith(q):
                        continue
                    module = t.get("module") or ""
                    num = t.get("num_rows")
                    detail = t.get("table_type", "TABLE")
                    if module:
                        detail += f" · {module}"
                    if num:
                        detail += f" · {_format_row_count(num)}"
                    items.append(AutocompleteItem(
                        label=name,
                        kind="table" if t.get("table_type") == "TABLE" else "view",
                        detail=detail,
                        insert_text=name,
                    ))
                # Limit results
                items = items[:200]

        return AutocompleteResponse(items=items, total=len(items))

    # ─── Refresh Cache ───────────────────────────────────────────────────────

    def refresh_cache(self, connection_id: str, user_id: str) -> SchemaTablesResponse:
        """Force refresh the schema cache for a connection."""
        schema_cache.invalidate(connection_id)
        return self.list_tables(
            connection_id, user_id, include_views=True, force_refresh=True
        )


def _infer_data_type(rows: list[list], col_idx: int) -> str:
    """
    Infer Oracle data type from sample data values.

    DBMS_XMLGEN returns all values as strings, so we check patterns:
    - All digits (with optional decimal) → NUMBER
    - ISO date/timestamp pattern → DATE
    - Otherwise → VARCHAR2
    """
    if not rows or col_idx >= len(rows[0]) if rows else True:
        return "VARCHAR2"

    samples = [row[col_idx] for row in rows if col_idx < len(row) and row[col_idx] is not None]
    if not samples:
        return "VARCHAR2"

    # Check if all non-null values are numeric
    all_numeric = True
    has_decimal = False
    for val in samples[:10]:
        stripped = str(val).strip()
        if stripped.startswith("-"):
            stripped = stripped[1:]
        if "." in stripped:
            parts = stripped.split(".", 1)
            if not (parts[0].isdigit() and parts[1].isdigit()):
                all_numeric = False
                break
            has_decimal = True
        elif not stripped.isdigit():
            all_numeric = False
            break

    if all_numeric and samples:
        return "NUMBER"

    # Check for date/timestamp patterns
    import re as _re
    date_pattern = _re.compile(r"^\d{4}-\d{2}-\d{2}")
    all_dates = all(date_pattern.match(str(v)) for v in samples[:10])
    if all_dates:
        if any("T" in str(v) or " " in str(v).strip() for v in samples[:10]):
            return "TIMESTAMP"
        return "DATE"

    return "VARCHAR2"


def _safe_int(row: list, idx: int) -> int | None:
    """Safely extract an integer from a row."""
    if idx >= len(row) or row[idx] is None:
        return None
    try:
        return int(row[idx])
    except (ValueError, TypeError):
        return None


def _format_row_count(n: int) -> str:
    """Format row count for display (e.g. 1.2K, 50K, 1.5M)."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(n)
