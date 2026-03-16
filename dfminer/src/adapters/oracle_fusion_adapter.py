"""
DFMiner -- Oracle Fusion Adapter
Wraps existing bip_adapter.py + rest_query_builder.py into BaseSourceAdapter.
This bridges the current Oracle Fusion flow with the universal adapter framework.
"""
from __future__ import annotations

import logging
import time
from typing import Any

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


class OracleFusionAdapter(BaseSourceAdapter):
    """
    Oracle Fusion Cloud adapter via BIP SOAP and REST API.

    Reuses the existing bip_adapter + rest_query_builder modules.
    """

    ADAPTER_TYPE = "BIP_SOAP"
    CONNECTOR_TYPES = ["ORACLE_FUSION"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._session_token: str | None = None

    def test_connection(self) -> ConnectionTestResult:
        from src.services.bip_adapter import authenticate

        start = time.monotonic()
        try:
            proxy = self._build_proxy()
            token = authenticate(
                pod_url=self.params.hostname,
                username=self.params.username or "",
                password=self.params.password or "",
                proxy=proxy,
            )
            latency = int((time.monotonic() - start) * 1000)
            self._session_token = token
            return ConnectionTestResult(
                success=True,
                message="Connected to Oracle Fusion Cloud",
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
        from src.services.bip_adapter import authenticate, execute_sql

        start = time.monotonic()
        proxy = self._build_proxy()

        if not self._session_token:
            self._session_token = authenticate(
                pod_url=self.params.hostname,
                username=self.params.username or "",
                password=self.params.password or "",
                proxy=proxy,
            )

        effective_max = max_rows or self.params.max_rows
        columns, rows, duration = execute_sql(
            pod_url=self.params.hostname,
            session_token=self._session_token,
            sql=query,
            max_rows=effective_max,
            timeout=self.params.query_timeout_seconds,
            proxy=proxy,
        )

        total_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            truncated=len(rows) >= effective_max,
            duration_ms=total_ms,
        )

    def extract_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        cols = ", ".join(columns) if columns else "*"
        query = f"SELECT {cols} FROM {table_name}"
        if filters:
            where_clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                where_clauses.append(f"{col} {op} '{val}'")
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
        return self.execute_query(query, max_rows=max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        query = (
            "SELECT table_name, 'TABLE' AS table_type "
            "FROM all_tables WHERE owner NOT IN ('SYS','SYSTEM') "
        )
        if search:
            query += f"AND UPPER(table_name) LIKE '%{search.upper()}%' "
        query += "ORDER BY table_name FETCH FIRST 500 ROWS ONLY"
        result = self.execute_query(query, max_rows=500)
        tables = [
            {"name": row[0], "type": row[1] if len(row) > 1 else "TABLE", "schema": None}
            for row in result.rows
        ]
        return SchemaInfo(tables=tables, total_count=len(tables))

    def get_columns(self, table_name: str) -> ColumnInfo:
        parts = table_name.split(".")
        tbl = parts[-1]
        owner_filter = f"AND owner = '{parts[0].upper()}'" if len(parts) > 1 else ""
        query = (
            f"SELECT column_name, data_type, nullable, data_length "
            f"FROM all_tab_columns WHERE table_name = '{tbl.upper()}' {owner_filter} "
            f"ORDER BY column_id"
        )
        result = self.execute_query(query, max_rows=1000)
        cols: list[dict[str, Any]] = []
        for row in result.rows:
            cols.append({
                "name": row[0],
                "data_type": row[1] if len(row) > 1 else "VARCHAR2",
                "nullable": (row[2] == "Y") if len(row) > 2 else True,
                "max_length": row[3] if len(row) > 3 else None,
            })
        return ColumnInfo(table_name=table_name, columns=cols)

    def close(self) -> None:
        self._session_token = None

    # -- Internal -----------------------------------------------------------

    def _build_proxy(self):
        """Build ProxyConfig for bip_adapter if proxy is configured."""
        if not self.params.proxy_url:
            return None
        try:
            from src.services.bip_adapter import ProxyConfig
            return ProxyConfig(
                url=self.params.proxy_url,
                username=self.params.proxy_username,
                password=self.params.proxy_password,
                no_verify_ssl=self.params.proxy_no_verify_ssl,
            )
        except ImportError:
            return None


# Auto-register
for ct in OracleFusionAdapter.CONNECTOR_TYPES:
    register_adapter(ct, OracleFusionAdapter)
