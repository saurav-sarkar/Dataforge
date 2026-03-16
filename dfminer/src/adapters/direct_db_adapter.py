"""
DFMiner -- Direct Database Adapter
Connects to databases via SQLAlchemy + appropriate driver.
Supports: Oracle DB, PostgreSQL, SQL Server, MySQL, IBM Db2.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Generator

from src.adapters.base_adapter import (
    AdapterConnectionParams,
    BaseSourceAdapter,
    ColumnInfo,
    ConnectionTestResult,
    ExtractionResult,
    SchemaInfo,
)
from src.adapters.registry import register_adapter

logger = logging.getLogger(__name__)

# Dialect mapping: connector_type -> SQLAlchemy dialect
_DIALECT_MAP: dict[str, str] = {
    "ORACLE_DB": "oracle+cx_oracle",
    "MSSQL": "mssql+pyodbc",
    "POSTGRESQL": "postgresql+psycopg2",
    "MYSQL": "mysql+pymysql",
    "DB2": "ibm_db_sa",
}

# Default ports
_DEFAULT_PORTS: dict[str, int] = {
    "ORACLE_DB": 1521,
    "MSSQL": 1433,
    "POSTGRESQL": 5432,
    "MYSQL": 3306,
    "DB2": 50000,
}


class DirectDBAdapter(BaseSourceAdapter):
    """
    Direct database adapter using SQLAlchemy create_engine.

    Builds a connection URL from params or uses connection_string override.
    """

    ADAPTER_TYPE = "JDBC"
    CONNECTOR_TYPES = ["ORACLE_DB", "MSSQL", "POSTGRESQL", "MYSQL", "DB2"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._engine = None

    def _get_engine(self):
        if self._engine is not None:
            return self._engine

        from sqlalchemy import create_engine

        url = self._build_connection_url()
        connect_args = self._build_connect_args()

        self._engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_size=2,
            max_overflow=3,
            connect_args=connect_args,
        )
        return self._engine

    def test_connection(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            engine = self._get_engine()
            with engine.connect() as conn:
                # Simple connectivity test
                row = conn.execute(
                    __import__("sqlalchemy").text("SELECT 1")
                ).fetchone()
                latency = int((time.monotonic() - start) * 1000)

                # Try to get server version
                version = self._get_server_version(conn)

                return ConnectionTestResult(
                    success=True,
                    message=f"Connected to {self.params.connector_type}",
                    server_version=version,
                    latency_ms=latency,
                )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(
                success=False,
                message=str(e),
                latency_ms=latency,
            )

    def execute_query(
        self,
        query: str,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        from sqlalchemy import text

        start = time.monotonic()
        effective_max = max_rows or self.params.max_rows
        engine = self._get_engine()

        with engine.connect() as conn:
            result = conn.execute(text(query))
            columns = list(result.keys())
            rows: list[list[Any]] = []
            truncated = False
            for row in result:
                if len(rows) >= effective_max:
                    truncated = True
                    break
                rows.append(list(row))

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            truncated=truncated,
            duration_ms=duration_ms,
        )

    def extract_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        cols = ", ".join(f'"{c}"' for c in columns) if columns else "*"
        query = f"SELECT {cols} FROM {table_name}"
        if filters:
            where_clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                where_clauses.append(f'"{col}" {op} \'{val}\'')
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
        return self.execute_query(query, max_rows=max_rows)

    def extract_table_streaming(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
        batch_size: int = 5000,
    ) -> Generator[ExtractionResult, None, None]:
        """Streaming extraction using server-side cursor."""
        from sqlalchemy import text

        cols = ", ".join(f'"{c}"' for c in columns) if columns else "*"
        query = f"SELECT {cols} FROM {table_name}"
        if filters:
            where_clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                where_clauses.append(f'"{col}" {op} \'{val}\'')
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)

        effective_max = max_rows or self.params.max_rows
        engine = self._get_engine()
        total_yielded = 0

        with engine.connect() as conn:
            result = conn.execution_options(
                stream_results=True,
            ).execute(text(query))
            col_names = list(result.keys())

            batch: list[list[Any]] = []
            for row in result:
                if total_yielded >= effective_max:
                    break
                batch.append(list(row))
                if len(batch) >= batch_size:
                    total_yielded += len(batch)
                    yield ExtractionResult(
                        columns=col_names,
                        rows=batch,
                        row_count=len(batch),
                        truncated=False,
                    )
                    batch = []

            if batch:
                total_yielded += len(batch)
                yield ExtractionResult(
                    columns=col_names,
                    rows=batch,
                    row_count=len(batch),
                    truncated=total_yielded >= effective_max,
                )

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        from sqlalchemy import text, inspect

        engine = self._get_engine()
        inspector = inspect(engine)
        schema = self.params.schema_name or inspector.default_schema_name

        all_tables = inspector.get_table_names(schema=schema)
        if search:
            upper_search = search.upper()
            all_tables = [t for t in all_tables if upper_search in t.upper()]

        tables = [
            {"name": t, "type": "TABLE", "schema": schema}
            for t in sorted(all_tables)[:500]
        ]
        return SchemaInfo(tables=tables, total_count=len(all_tables))

    def get_columns(self, table_name: str) -> ColumnInfo:
        from sqlalchemy import inspect

        engine = self._get_engine()
        inspector = inspect(engine)
        schema = self.params.schema_name or inspector.default_schema_name

        raw_cols = inspector.get_columns(table_name, schema=schema)
        cols: list[dict[str, Any]] = []
        for c in raw_cols:
            cols.append({
                "name": c["name"],
                "data_type": str(c["type"]),
                "nullable": c.get("nullable", True),
                "max_length": getattr(c.get("type"), "length", None),
                "comment": c.get("comment"),
            })
        return ColumnInfo(table_name=table_name, columns=cols)

    def close(self) -> None:
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None

    # -- Internal -----------------------------------------------------------

    def _build_connection_url(self) -> str:
        """Build a SQLAlchemy connection URL from params."""
        if self.params.connection_string:
            return self.params.connection_string

        cfg = self.params.adapter_config or {}
        dialect = cfg.get("dialect") or _DIALECT_MAP.get(
            self.params.connector_type, "postgresql+psycopg2"
        )
        user = self.params.username or ""
        pwd = self.params.password or ""
        host = self.params.hostname
        port = self.params.port or _DEFAULT_PORTS.get(self.params.connector_type, 5432)
        db = self.params.database_name or ""

        ct = self.params.connector_type

        if ct == "ORACLE_DB":
            service = cfg.get("service_name") or db
            return f"{dialect}://{user}:{pwd}@{host}:{port}/?service_name={service}"

        if ct == "MSSQL":
            driver = cfg.get("odbc_driver", "ODBC Driver 18 for SQL Server")
            driver_encoded = driver.replace(" ", "+")
            return (
                f"{dialect}://{user}:{pwd}@{host}:{port}/{db}"
                f"?driver={driver_encoded}&TrustServerCertificate=yes"
            )

        # PostgreSQL, MySQL, Db2 -- standard URL
        return f"{dialect}://{user}:{pwd}@{host}:{port}/{db}"

    def _build_connect_args(self) -> dict[str, Any]:
        """Build driver-specific connect_args."""
        cfg = self.params.adapter_config or {}
        args: dict[str, Any] = {}

        ssl_mode = cfg.get("ssl_mode")
        if ssl_mode and self.params.connector_type == "POSTGRESQL":
            args["sslmode"] = ssl_mode

        timeout = self.params.query_timeout_seconds
        ct = self.params.connector_type
        if ct == "POSTGRESQL":
            args["options"] = f"-c statement_timeout={timeout * 1000}"
        elif ct == "MYSQL":
            args["connect_timeout"] = timeout
            args["read_timeout"] = timeout

        return args

    def _get_server_version(self, conn) -> str | None:
        """Best-effort server version detection."""
        from sqlalchemy import text

        queries = {
            "ORACLE_DB": "SELECT banner FROM v$version WHERE ROWNUM = 1",
            "MSSQL": "SELECT @@VERSION",
            "POSTGRESQL": "SELECT version()",
            "MYSQL": "SELECT version()",
            "DB2": "SELECT service_level FROM sysibmadm.env_inst_info FETCH FIRST 1 ROW ONLY",
        }
        q = queries.get(self.params.connector_type)
        if not q:
            return None
        try:
            row = conn.execute(text(q)).fetchone()
            return str(row[0]) if row else None
        except Exception:
            return None


# Auto-register
for ct in DirectDBAdapter.CONNECTOR_TYPES:
    register_adapter(ct, DirectDBAdapter)
