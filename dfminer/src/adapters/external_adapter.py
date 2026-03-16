"""
DFMiner -- External Adapter HTTP Proxy (Wave 2+)
Routes adapter calls via httpx to an external microservice container.
Used for adapters requiring specialized dependencies (e.g. pyrfc + SAP NW RFC SDK).

Container pattern:
  df-dasm-adapter-{name}  (port 8010+N)
  POST /api/adapter/test, /query, /extract
  GET  /api/adapter/schema/tables, /schema/columns/{table}
  Auth: X-Service-Token header
"""
from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from src.adapters.base_adapter import (
    AdapterConnectionParams,
    BaseSourceAdapter,
    ColumnInfo,
    ConnectionTestResult,
    ExtractionResult,
    SchemaInfo,
)

logger = logging.getLogger(__name__)


class ExternalAdapterProxy(BaseSourceAdapter):
    """
    HTTP proxy that delegates all adapter calls to an external microservice.

    Instantiate with ``adapter_config.external_url`` pointing to the service.
    """

    ADAPTER_TYPE = "EXTERNAL"
    CONNECTOR_TYPES: list[str] = []  # Registered dynamically per deployment

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        cfg = params.adapter_config or {}
        self._base_url = cfg.get("external_url", "http://localhost:8010")
        self._service_token = cfg.get("service_token", "")
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client
        self._client = httpx.Client(
            base_url=self._base_url,
            headers={
                "X-Service-Token": self._service_token,
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(self.params.query_timeout_seconds),
        )
        return self._client

    def _connection_payload(self) -> dict[str, Any]:
        """Build the connection config payload sent to the external service."""
        return {
            "connector_type": self.params.connector_type,
            "hostname": self.params.hostname,
            "port": self.params.port,
            "database_name": self.params.database_name,
            "schema_name": self.params.schema_name,
            "auth_type": self.params.auth_type,
            "username": self.params.username,
            "password": self.params.password,
            "adapter_config": self.params.adapter_config,
        }

    def test_connection(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            client = self._get_client()
            resp = client.post("/api/adapter/test", json=self._connection_payload())
            latency = int((time.monotonic() - start) * 1000)
            data = resp.json()
            return ConnectionTestResult(
                success=data.get("success", False),
                message=data.get("message", ""),
                server_version=data.get("server_version"),
                latency_ms=latency,
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(success=False, message=str(e), latency_ms=latency)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        start = time.monotonic()
        client = self._get_client()
        payload = {
            **self._connection_payload(),
            "query": query,
            "max_rows": max_rows or self.params.max_rows,
        }
        resp = client.post("/api/adapter/query", json=payload)
        resp.raise_for_status()
        data = resp.json()
        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=data.get("columns", []),
            rows=data.get("rows", []),
            row_count=data.get("row_count", 0),
            truncated=data.get("truncated", False),
            duration_ms=duration_ms,
        )

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        start = time.monotonic()
        client = self._get_client()
        payload = {
            **self._connection_payload(),
            "table_name": table_name,
            "columns": columns,
            "filters": filters,
            "max_rows": max_rows or self.params.max_rows,
        }
        resp = client.post("/api/adapter/extract", json=payload)
        resp.raise_for_status()
        data = resp.json()
        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=data.get("columns", []),
            rows=data.get("rows", []),
            row_count=data.get("row_count", 0),
            truncated=data.get("truncated", False),
            duration_ms=duration_ms,
        )

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        client = self._get_client()
        params = {}
        if search:
            params["search"] = search
        resp = client.get("/api/adapter/schema/tables", params=params)
        resp.raise_for_status()
        data = resp.json()
        return SchemaInfo(
            tables=data.get("tables", []),
            total_count=data.get("total_count", 0),
        )

    def get_columns(self, table_name: str) -> ColumnInfo:
        client = self._get_client()
        resp = client.get(f"/api/adapter/schema/columns/{table_name}")
        resp.raise_for_status()
        data = resp.json()
        return ColumnInfo(
            table_name=table_name,
            columns=data.get("columns", []),
        )

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
