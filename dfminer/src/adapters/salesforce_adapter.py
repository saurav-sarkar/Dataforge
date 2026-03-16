"""
DFMiner -- Salesforce Adapter (Wave 2)
Uses simple-salesforce library for SOQL queries and Bulk API.
Requires: pip install simple-salesforce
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

try:
    from simple_salesforce import Salesforce as SFClient
    HAS_SIMPLE_SF = True
except ImportError:
    HAS_SIMPLE_SF = False


class SalesforceAdapter(BaseSourceAdapter):
    """Salesforce adapter using simple-salesforce (SOQL + Bulk API)."""

    ADAPTER_TYPE = "REST_API"
    CONNECTOR_TYPES = ["SALESFORCE"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._sf: SFClient | None = None

    def _get_client(self) -> SFClient:
        if self._sf is not None:
            return self._sf
        if not HAS_SIMPLE_SF:
            raise ImportError("simple-salesforce is required: pip install simple-salesforce")

        cfg = self.params.adapter_config or {}
        api_version = cfg.get("api_version", "v59.0").lstrip("v")
        instance_url = cfg.get("instance_url") or f"https://{self.params.hostname}"
        is_sandbox = cfg.get("sandbox", False)

        if self.params.auth_type == "OAUTH":
            self._sf = SFClient(
                instance_url=instance_url,
                session_id=self.params.api_key or "",
                version=api_version,
                domain="test" if is_sandbox else None,
            )
        else:
            self._sf = SFClient(
                username=self.params.username or "",
                password=self.params.password or "",
                security_token=self.params.api_key or "",
                version=api_version,
                domain="test" if is_sandbox else None,
            )
        return self._sf

    def test_connection(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            sf = self._get_client()
            info = sf.describe()
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(
                success=True,
                message=f"Connected to Salesforce ({info.get('encoding', 'UTF-8')})",
                latency_ms=latency,
                details={"max_batch_size": info.get("maxBatchSize")},
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(success=False, message=str(e), latency_ms=latency)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        start = time.monotonic()
        sf = self._get_client()
        result = sf.query_all(query)

        records = result.get("records", [])
        effective_max = max_rows or self.params.max_rows
        truncated = len(records) > effective_max
        records = records[:effective_max]

        columns: list[str] = []
        rows: list[list[Any]] = []
        if records:
            columns = [k for k in records[0].keys() if k != "attributes"]
            for rec in records:
                rows.append([rec.get(c) for c in columns])

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns, rows=rows, row_count=len(rows),
            truncated=truncated, duration_ms=duration_ms,
        )

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        cols = ", ".join(columns) if columns else "FIELDS(ALL)"
        soql = f"SELECT {cols} FROM {table_name}"
        if filters:
            clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                clauses.append(f"{col} {op} '{val}'")
            if clauses:
                soql += " WHERE " + " AND ".join(clauses)
        limit = max_rows or self.params.max_rows
        soql += f" LIMIT {limit}"
        return self.execute_query(soql, max_rows=max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        sf = self._get_client()
        desc = sf.describe()
        sobjects = desc.get("sobjects", [])
        tables = []
        for obj in sobjects:
            name = obj.get("name", "")
            if search and search.upper() not in name.upper():
                continue
            tables.append({
                "name": name,
                "type": "SOQL_OBJECT",
                "schema": None,
                "comment": obj.get("label"),
            })
        return SchemaInfo(tables=tables[:500], total_count=len(tables))

    def get_columns(self, table_name: str) -> ColumnInfo:
        sf = self._get_client()
        desc = getattr(sf, table_name).describe()
        fields = desc.get("fields", [])
        cols = [
            {
                "name": f["name"],
                "data_type": f.get("type", "string"),
                "nullable": f.get("nillable", True),
                "max_length": f.get("length"),
                "comment": f.get("label"),
            }
            for f in fields
        ]
        return ColumnInfo(table_name=table_name, columns=cols)

    def close(self) -> None:
        self._sf = None


for ct in SalesforceAdapter.CONNECTOR_TYPES:
    register_adapter(ct, SalesforceAdapter)
