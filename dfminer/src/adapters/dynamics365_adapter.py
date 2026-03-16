"""
DFMiner -- Dynamics 365 Adapter (Wave 2)
Uses OData v4 REST API via httpx with OAuth2 authentication.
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


class Dynamics365Adapter(BaseSourceAdapter):
    """Dynamics 365 adapter using OData v4 REST API."""

    ADAPTER_TYPE = "ODATA"
    CONNECTOR_TYPES = ["DYNAMICS365"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._client: httpx.Client | None = None
        self._access_token: str | None = None

    def _get_access_token(self) -> str:
        """Acquire OAuth2 token via client credentials flow."""
        if self._access_token:
            return self._access_token

        token_url = self.params.oauth_token_url or ""
        resp = httpx.post(
            token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.params.oauth_client_id or "",
                "client_secret": self.params.oauth_client_secret or "",
                "scope": self.params.oauth_scope or f"https://{self.params.hostname}/.default",
            },
        )
        resp.raise_for_status()
        self._access_token = resp.json()["access_token"]
        return self._access_token

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client

        cfg = self.params.adapter_config or {}
        base_url = cfg.get("base_url") or f"https://{self.params.hostname}/data"
        token = self._get_access_token()

        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=httpx.Timeout(self.params.query_timeout_seconds),
        )
        return self._client

    def test_connection(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            client = self._get_client()
            resp = client.get("/")
            latency = int((time.monotonic() - start) * 1000)
            if resp.status_code < 400:
                return ConnectionTestResult(
                    success=True, message="Connected to Dynamics 365", latency_ms=latency,
                )
            return ConnectionTestResult(
                success=False, message=f"HTTP {resp.status_code}", latency_ms=latency,
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(success=False, message=str(e), latency_ms=latency)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        """``query`` is an OData entity set path or $filter expression."""
        start = time.monotonic()
        client = self._get_client()
        effective_max = max_rows or self.params.max_rows

        url = query
        if "?" not in url:
            url += f"?$top={effective_max}"
        resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()

        values = data.get("value", [])
        columns: list[str] = []
        rows: list[list[Any]] = []
        if values:
            columns = [k for k in values[0].keys() if not k.startswith("@")]
            for v in values[:effective_max]:
                rows.append([v.get(c) for c in columns])

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns, rows=rows, row_count=len(rows),
            truncated=len(values) >= effective_max, duration_ms=duration_ms,
        )

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        effective_max = max_rows or self.params.max_rows
        url = f"/{table_name}?$top={effective_max}"
        if columns:
            url += f"&$select={','.join(columns)}"
        if filters:
            clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "eq")
                val = f.get("value", "")
                clauses.append(f"{col} {op} '{val}'")
            if clauses:
                url += f"&$filter={' and '.join(clauses)}"
        return self.execute_query(url, max_rows=max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        client = self._get_client()
        resp = client.get("/")
        resp.raise_for_status()
        data = resp.json()
        entities = data.get("value", [])
        tables = []
        for e in entities:
            name = e.get("name", "")
            if search and search.upper() not in name.upper():
                continue
            tables.append({"name": name, "type": "ODATA_ENTITY", "schema": None, "comment": e.get("url")})
        return SchemaInfo(tables=tables[:500], total_count=len(entities))

    def get_columns(self, table_name: str) -> ColumnInfo:
        client = self._get_client()
        resp = client.get(f"/{table_name}?$top=1")
        resp.raise_for_status()
        data = resp.json()
        values = data.get("value", [])
        cols = []
        if values:
            for k in values[0].keys():
                if not k.startswith("@"):
                    cols.append({"name": k, "data_type": "string", "nullable": True})
        return ColumnInfo(table_name=table_name, columns=cols)

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
        self._access_token = None


for ct in Dynamics365Adapter.CONNECTOR_TYPES:
    register_adapter(ct, Dynamics365Adapter)
