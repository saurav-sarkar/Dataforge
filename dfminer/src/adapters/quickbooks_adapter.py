"""
DFMiner -- QuickBooks Adapter (Wave 2)
Uses QuickBooks Online REST API with OAuth2 authentication.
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

# Common QBO entity names
_QBO_ENTITIES = [
    "Account", "Bill", "BillPayment", "CompanyInfo", "Customer",
    "Department", "Employee", "Estimate", "Invoice", "Item",
    "JournalEntry", "Payment", "PaymentMethod", "Purchase",
    "PurchaseOrder", "SalesReceipt", "TaxCode", "TaxRate",
    "Term", "TimeActivity", "Vendor", "VendorCredit",
]


class QuickBooksAdapter(BaseSourceAdapter):
    """QuickBooks Online adapter using REST API with OAuth2."""

    ADAPTER_TYPE = "REST_API"
    CONNECTOR_TYPES = ["QUICKBOOKS"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        self._client: httpx.Client | None = None
        self._access_token: str | None = None

    def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token

        token_url = self.params.oauth_token_url or "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
        resp = httpx.post(
            token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.params.oauth_client_id or "",
                "client_secret": self.params.oauth_client_secret or "",
            },
        )
        resp.raise_for_status()
        self._access_token = resp.json()["access_token"]
        return self._access_token

    def _get_client(self) -> httpx.Client:
        if self._client is not None:
            return self._client

        cfg = self.params.adapter_config or {}
        company_id = cfg.get("company_id", "")
        base_url = f"https://{self.params.hostname}/v3/company/{company_id}"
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
            resp = client.get("/companyinfo/0")
            latency = int((time.monotonic() - start) * 1000)
            if resp.status_code < 400:
                return ConnectionTestResult(
                    success=True, message="Connected to QuickBooks Online", latency_ms=latency,
                )
            return ConnectionTestResult(
                success=False, message=f"HTTP {resp.status_code}", latency_ms=latency,
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(success=False, message=str(e), latency_ms=latency)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        """QBO query (SQL-like syntax supported by QBO API)."""
        start = time.monotonic()
        client = self._get_client()
        effective_max = max_rows or self.params.max_rows

        resp = client.get("/query", params={"query": query, "minorversion": "75"})
        resp.raise_for_status()
        data = resp.json()

        qr = data.get("QueryResponse", {})
        columns: list[str] = []
        rows: list[list[Any]] = []

        # QBO returns entities under their type name
        for key, records in qr.items():
            if isinstance(records, list) and records:
                columns = list(records[0].keys())
                for rec in records[:effective_max]:
                    rows.append([rec.get(c) for c in columns])
                break

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=columns, rows=rows, row_count=len(rows),
            truncated=len(rows) >= effective_max, duration_ms=duration_ms,
        )

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        cols = ", ".join(columns) if columns else "*"
        query = f"SELECT {cols} FROM {table_name}"
        if filters:
            clauses = []
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                clauses.append(f"{col} {op} '{val}'")
            if clauses:
                query += " WHERE " + " AND ".join(clauses)
        limit = max_rows or self.params.max_rows
        query += f" MAXRESULTS {limit}"
        return self.execute_query(query, max_rows=max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        tables = []
        for name in _QBO_ENTITIES:
            if search and search.upper() not in name.upper():
                continue
            tables.append({"name": name, "type": "QBO_ENTITY", "schema": None})
        return SchemaInfo(tables=tables, total_count=len(tables))

    def get_columns(self, table_name: str) -> ColumnInfo:
        # Fetch one record to infer columns
        try:
            result = self.execute_query(f"SELECT * FROM {table_name} MAXRESULTS 1", max_rows=1)
            cols = [{"name": c, "data_type": "string", "nullable": True} for c in result.columns]
            return ColumnInfo(table_name=table_name, columns=cols)
        except Exception:
            return ColumnInfo(table_name=table_name, columns=[])

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
        self._access_token = None


for ct in QuickBooksAdapter.CONNECTOR_TYPES:
    register_adapter(ct, QuickBooksAdapter)
