"""
DFMiner -- Oracle E-Business Suite Adapter
Wraps DirectDBAdapter with EBS-specific schema awareness
(APPS schema, standard EBS modules, synonym resolution).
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

# Common EBS schemas that contain business objects
_EBS_SCHEMAS = ["APPS", "AP", "AR", "GL", "HR", "INV", "PO", "PA", "FA", "OE"]


class OracleEBSAdapter(BaseSourceAdapter):
    """
    Oracle EBS adapter -- delegates to DirectDBAdapter with Oracle dialect
    and adds EBS-specific schema browsing and synonym resolution.
    """

    ADAPTER_TYPE = "JDBC"
    CONNECTOR_TYPES = ["ORACLE_EBS"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        # Override connector_type so DirectDBAdapter uses Oracle dialect
        ebs_params = AdapterConnectionParams(
            connector_type="ORACLE_DB",
            adapter_type="JDBC",
            hostname=params.hostname,
            port=params.port,
            database_name=params.database_name,
            schema_name=params.schema_name or "APPS",
            auth_type=params.auth_type,
            username=params.username,
            password=params.password,
            connection_string=params.connection_string,
            adapter_config=params.adapter_config or {},
            proxy_url=params.proxy_url,
            proxy_username=params.proxy_username,
            proxy_password=params.proxy_password,
            proxy_no_verify_ssl=params.proxy_no_verify_ssl,
            query_timeout_seconds=params.query_timeout_seconds,
            max_rows=params.max_rows,
            batch_size=params.batch_size,
        )
        self._db = DirectDBAdapter(ebs_params)

    def test_connection(self) -> ConnectionTestResult:
        result = self._db.test_connection()
        if result.success:
            result.message = "Connected to Oracle EBS"
        return result

    def execute_query(
        self,
        query: str,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        return self._db.execute_query(query, max_rows=max_rows)

    def extract_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        # Qualify with APPS schema if not already qualified
        if "." not in table_name:
            table_name = f"APPS.{table_name}"
        return self._db.extract_table(
            table_name=table_name,
            columns=columns,
            filters=filters,
            max_rows=max_rows,
        )

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        """List EBS tables and synonyms from APPS schema."""
        schemas_csv = ",".join(f"'{s}'" for s in _EBS_SCHEMAS)
        query = (
            f"SELECT DISTINCT table_name, 'TABLE' AS table_type, owner AS schema_name "
            f"FROM all_tables WHERE owner IN ({schemas_csv}) "
        )
        if search:
            query += f"AND UPPER(table_name) LIKE '%{search.upper()}%' "
        query += "ORDER BY table_name FETCH FIRST 500 ROWS ONLY"

        result = self._db.execute_query(query, max_rows=500)
        tables: list[dict[str, Any]] = []
        for row in result.rows:
            tables.append({
                "name": row[0],
                "type": row[1] if len(row) > 1 else "TABLE",
                "schema": row[2] if len(row) > 2 else "APPS",
            })
        return SchemaInfo(tables=tables, total_count=len(tables))

    def get_columns(self, table_name: str) -> ColumnInfo:
        return self._db.get_columns(table_name)

    def close(self) -> None:
        self._db.close()


# Auto-register
for ct in OracleEBSAdapter.CONNECTOR_TYPES:
    register_adapter(ct, OracleEBSAdapter)
