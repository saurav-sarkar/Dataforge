"""
DFMiner -- GoldMine Adapter (Wave 2)
ODBC wrapper around DirectDBAdapter for GoldMine CRM databases.
GoldMine typically uses SQL Server or Firebird as its backend.
"""
from __future__ import annotations

import logging
from typing import Any

from src.adapters.base_adapter import (
    AdapterConnectionParams,
    BaseSourceAdapter,
    ColumnInfo,
    ConnectionTestResult,
    ExtractionResult,
    SchemaInfo,
)
from src.adapters.direct_db_adapter import DirectDBAdapter
from src.adapters.registry import register_adapter

logger = logging.getLogger(__name__)


class GoldMineAdapter(BaseSourceAdapter):
    """GoldMine adapter -- ODBC connection to GoldMine's backend database."""

    ADAPTER_TYPE = "ODBC"
    CONNECTOR_TYPES = ["GOLDMINE"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        cfg = params.adapter_config or {}
        db_type = cfg.get("db_type", "MSSQL")

        db_params = AdapterConnectionParams(
            connector_type=db_type,
            adapter_type="JDBC",
            hostname=params.hostname,
            port=params.port,
            database_name=params.database_name or "GoldMine",
            schema_name=params.schema_name or "dbo",
            auth_type=params.auth_type,
            username=params.username,
            password=params.password,
            connection_string=params.connection_string,
            adapter_config=cfg,
            proxy_url=params.proxy_url,
            proxy_username=params.proxy_username,
            proxy_password=params.proxy_password,
            proxy_no_verify_ssl=params.proxy_no_verify_ssl,
            query_timeout_seconds=params.query_timeout_seconds,
            max_rows=params.max_rows,
            batch_size=params.batch_size,
        )
        self._db = DirectDBAdapter(db_params)

    def test_connection(self) -> ConnectionTestResult:
        result = self._db.test_connection()
        if result.success:
            result.message = "Connected to GoldMine"
        return result

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        return self._db.execute_query(query, max_rows=max_rows)

    def extract_table(
        self, table_name: str, columns: list[str] | None = None,
        filters: list[dict] | None = None, max_rows: int | None = None,
    ) -> ExtractionResult:
        return self._db.extract_table(table_name, columns, filters, max_rows)

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        return self._db.get_tables(search)

    def get_columns(self, table_name: str) -> ColumnInfo:
        return self._db.get_columns(table_name)

    def close(self) -> None:
        self._db.close()


for ct in GoldMineAdapter.CONNECTOR_TYPES:
    register_adapter(ct, GoldMineAdapter)
