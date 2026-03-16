"""
DFMiner -- Workday Adapter (Wave 2)
Uses Workday REST API (RaaS reports) via httpx.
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
from src.adapters.registry import register_adapter

logger = logging.getLogger(__name__)


class WorkdayAdapter(BaseSourceAdapter):
    """Workday adapter using REST API (RaaS reports)."""

    ADAPTER_TYPE = "REST_API"
    CONNECTOR_TYPES = ["WORKDAY"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client

        cfg = self.params.adapter_config or {}
        base_url = cfg.get("base_url") or f"https://{self.params.hostname}"
        timeout = httpx.Timeout(self.params.query_timeout_seconds)

        auth: httpx.Auth | None = None
        if self.params.auth_type == "BASIC":
            auth = httpx.BasicAuth(self.params.username or "", self.params.password or "")

        self._client = httpx.Client(
            base_url=base_url,
            auth=auth,
            timeout=timeout,
            verify=not self.params.proxy_no_verify_ssl,
        )
        return self._client

    def test_connection(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            client = self._get_client()
            # Hit a lightweight endpoint to test connectivity
            resp = client.get("/ccx/api/v1/status")
            latency = int((time.monotonic() - start) * 1000)
            if resp.status_code < 400:
                return ConnectionTestResult(
                    success=True, message="Connected to Workday", latency_ms=latency,
                )
            return ConnectionTestResult(
                success=False, message=f"HTTP {resp.status_code}: {resp.text[:200]}",
                latency_ms=latency,
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(success=False, message=str(e), latency_ms=latency)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        """
        Workday doesn't support arbitrary SQL.
        ``query`` is interpreted as a RaaS report URL path.
        """
        start = time.monotonic()
        client = self._get_client()

        params = {"format": "json"}
        effective_max = max_rows or self.params.max_rows
        params["count"] = str(effective_max)

        resp = client.get(query, params=params)
        resp.raise_for_status()
        data = resp.json()

        report_entry = data.get("Report_Entry", [])
        columns: list[str] = []
        rows: list[list[Any]] = []
        if report_entry:
            columns = list(report_entry[0].keys())
            for entry in report_entry[:effective_max]:
                rows.append([entry.get(c) for c in columns])

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns, rows=rows, row_count=len(rows),
            truncated=len(report_entry) >= effective_max, duration_ms=duration_ms,
        )

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        return self.execute_query(table_name, max_rows=max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        return SchemaInfo(
            tables=[{"name": "Use RaaS report URL as query", "type": "INFO"}],
            total_count=0,
        )

    def get_columns(self, table_name: str) -> ColumnInfo:
        return ColumnInfo(table_name=table_name, columns=[])

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None


for ct in WorkdayAdapter.CONNECTOR_TYPES:
    register_adapter(ct, WorkdayAdapter)
