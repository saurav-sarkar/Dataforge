"""
DFMiner -- SAP ECC Adapter
Two modes:
  1. Direct DB -- Oracle/HANA/MSSQL dialect via DirectDBAdapter
  2. RFC -- pyrfc RFC_READ_TABLE (optional, requires SAP NW RFC SDK)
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
from src.adapters.direct_db_adapter import DirectDBAdapter
from src.adapters.registry import register_adapter

logger = logging.getLogger(__name__)


class SAPECCAdapter(BaseSourceAdapter):
    """
    SAP ECC adapter.

    Prefers direct DB access (most performant). Falls back to RFC_READ_TABLE
    if the adapter_config includes ``use_rfc: true`` and pyrfc is installed.
    """

    ADAPTER_TYPE = "RFC_BAPI"
    CONNECTOR_TYPES = ["SAP_ECC"]

    def __init__(self, params: AdapterConnectionParams) -> None:
        super().__init__(params)
        cfg = params.adapter_config or {}
        self._use_rfc = cfg.get("use_rfc", False)
        self._rfc_conn = None

        if not self._use_rfc:
            # Direct DB mode -- map SAP DB platform to connector_type
            db_type = cfg.get("db_type", "ORACLE_DB")
            db_params = AdapterConnectionParams(
                connector_type=db_type,
                adapter_type="JDBC",
                hostname=params.hostname,
                port=params.port,
                database_name=params.database_name,
                schema_name=params.schema_name or "SAPSR3",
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
        else:
            self._db = None

    # -- Connection Test ----------------------------------------------------

    def test_connection(self) -> ConnectionTestResult:
        if self._use_rfc:
            return self._test_rfc()
        result = self._db.test_connection()
        if result.success:
            result.message = "Connected to SAP ECC (Direct DB)"
        return result

    # -- Query Execution ----------------------------------------------------

    def execute_query(
        self,
        query: str,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        if self._use_rfc:
            raise NotImplementedError(
                "RFC mode does not support arbitrary SQL. Use extract_table() instead."
            )
        return self._db.execute_query(query, max_rows=max_rows)

    # -- Table Extraction ---------------------------------------------------

    def extract_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        if self._use_rfc:
            return self._rfc_read_table(
                table_name, columns=columns, filters=filters, max_rows=max_rows,
            )
        return self._db.extract_table(
            table_name=table_name, columns=columns, filters=filters, max_rows=max_rows,
        )

    # -- Schema Browse ------------------------------------------------------

    def get_tables(self, search: str | None = None) -> SchemaInfo:
        if self._use_rfc:
            return self._rfc_get_tables(search)
        return self._db.get_tables(search)

    def get_columns(self, table_name: str) -> ColumnInfo:
        if self._use_rfc:
            return self._rfc_get_columns(table_name)
        return self._db.get_columns(table_name)

    def close(self) -> None:
        if self._db:
            self._db.close()
        if self._rfc_conn:
            try:
                self._rfc_conn.close()
            except Exception:
                pass
            self._rfc_conn = None

    # ======================================================================
    # RFC MODE
    # ======================================================================

    def _get_rfc_connection(self):
        """Lazily create pyrfc connection."""
        if self._rfc_conn is not None:
            return self._rfc_conn

        try:
            import pyrfc  # noqa: F811
        except ImportError:
            raise ImportError(
                "pyrfc is required for RFC mode. Install the SAP NW RFC SDK "
                "and pip install pyrfc."
            )

        cfg = self.params.adapter_config or {}
        self._rfc_conn = pyrfc.Connection(
            ashost=self.params.hostname,
            sysnr=cfg.get("sap_sysnr", "00"),
            client=cfg.get("sap_client", "100"),
            user=self.params.username or "",
            passwd=self.params.password or "",
            lang=cfg.get("sap_language", "EN"),
        )
        return self._rfc_conn

    def _test_rfc(self) -> ConnectionTestResult:
        start = time.monotonic()
        try:
            conn = self._get_rfc_connection()
            result = conn.call("RFC_PING")
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(
                success=True,
                message="Connected to SAP ECC (RFC)",
                latency_ms=latency,
                details={"rfc_ping": str(result)},
            )
        except Exception as e:
            latency = int((time.monotonic() - start) * 1000)
            return ConnectionTestResult(
                success=False,
                message=str(e),
                latency_ms=latency,
            )

    def _rfc_read_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        """Use RFC_READ_TABLE to extract data from SAP."""
        start = time.monotonic()
        conn = self._get_rfc_connection()

        options: list[dict[str, str]] = []
        if filters:
            for f in filters:
                col = f.get("column", "")
                op = f.get("operator", "=")
                val = f.get("value", "")
                options.append({"TEXT": f"{col} {op} '{val}'"})

        fields: list[dict[str, str]] = []
        if columns:
            fields = [{"FIELDNAME": c} for c in columns]

        effective_max = max_rows or self.params.max_rows

        result = conn.call(
            "RFC_READ_TABLE",
            QUERY_TABLE=table_name.upper(),
            DELIMITER="|",
            ROWCOUNT=effective_max,
            FIELDS=fields,
            OPTIONS=options,
        )

        # Parse RFC_READ_TABLE output
        field_names = [f["FIELDNAME"].strip() for f in result.get("FIELDS", [])]
        data_rows = result.get("DATA", [])
        rows: list[list[Any]] = []
        for dr in data_rows:
            wa = dr.get("WA", "")
            vals = [v.strip() for v in wa.split("|")]
            rows.append(vals)

        duration_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            columns=field_names,
            rows=rows,
            row_count=len(rows),
            truncated=len(rows) >= effective_max,
            duration_ms=duration_ms,
        )

    def _rfc_get_tables(self, search: str | None = None) -> SchemaInfo:
        """List SAP tables via RFC_READ_TABLE on DD02L."""
        conn = self._get_rfc_connection()
        options: list[dict[str, str]] = [{"TEXT": "TABCLASS = 'TRANSP'"}]
        if search:
            options.append({"TEXT": f"AND TABNAME LIKE '%{search.upper()}%'"})

        result = conn.call(
            "RFC_READ_TABLE",
            QUERY_TABLE="DD02L",
            DELIMITER="|",
            ROWCOUNT=500,
            FIELDS=[{"FIELDNAME": "TABNAME"}, {"FIELDNAME": "TABCLASS"}],
            OPTIONS=options,
        )

        tables: list[dict[str, Any]] = []
        for dr in result.get("DATA", []):
            vals = [v.strip() for v in dr.get("WA", "").split("|")]
            if vals:
                tables.append({"name": vals[0], "type": "TABLE", "schema": "SAP"})
        return SchemaInfo(tables=tables, total_count=len(tables))

    def _rfc_get_columns(self, table_name: str) -> ColumnInfo:
        """Get SAP table fields via RFC_READ_TABLE on DD03L."""
        conn = self._get_rfc_connection()
        result = conn.call(
            "RFC_READ_TABLE",
            QUERY_TABLE="DD03L",
            DELIMITER="|",
            ROWCOUNT=500,
            FIELDS=[
                {"FIELDNAME": "FIELDNAME"},
                {"FIELDNAME": "DATATYPE"},
                {"FIELDNAME": "LENG"},
            ],
            OPTIONS=[{"TEXT": f"TABNAME = '{table_name.upper()}'"}],
        )

        cols: list[dict[str, Any]] = []
        for dr in result.get("DATA", []):
            vals = [v.strip() for v in dr.get("WA", "").split("|")]
            if len(vals) >= 1 and vals[0]:
                cols.append({
                    "name": vals[0],
                    "data_type": vals[1] if len(vals) > 1 else "CHAR",
                    "nullable": True,
                    "max_length": int(vals[2]) if len(vals) > 2 and vals[2].isdigit() else None,
                })
        return ColumnInfo(table_name=table_name, columns=cols)


# Auto-register
for ct in SAPECCAdapter.CONNECTOR_TYPES:
    register_adapter(ct, SAPECCAdapter)
