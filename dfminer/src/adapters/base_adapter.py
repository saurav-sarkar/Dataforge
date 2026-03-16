"""
DFMiner -- Base Source Adapter ABC + supporting dataclasses.
All concrete adapters must implement this interface.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Generator

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Transfer Objects
# ---------------------------------------------------------------------------

@dataclass
class AdapterConnectionParams:
    """Everything an adapter needs to connect to a source system."""

    connector_type: str
    adapter_type: str
    hostname: str
    port: int | None = None
    database_name: str | None = None
    schema_name: str | None = None

    # Auth
    auth_type: str = "BASIC"
    username: str | None = None
    password: str | None = None  # decrypted plaintext

    # OAuth2
    oauth_client_id: str | None = None
    oauth_client_secret: str | None = None
    oauth_token_url: str | None = None
    oauth_scope: str | None = None

    # API Key
    api_key: str | None = None
    api_key_header: str = "X-API-Key"

    # Connection string override
    connection_string: str | None = None

    # Adapter-specific config (driver, dialect, SSL, SAP client, etc.)
    adapter_config: dict[str, Any] = field(default_factory=dict)

    # Proxy
    proxy_url: str | None = None
    proxy_username: str | None = None
    proxy_password: str | None = None
    proxy_no_verify_ssl: bool = False

    # Timeouts and limits
    query_timeout_seconds: int = 300
    max_rows: int = 100000
    batch_size: int = 5000


@dataclass
class ConnectionTestResult:
    """Result of a connection test."""

    success: bool
    message: str
    server_version: str | None = None
    latency_ms: int | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionResult:
    """Result of a query or table extraction."""

    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool = False
    duration_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SchemaInfo:
    """List of tables/objects in a source system."""

    tables: list[dict[str, Any]]  # [{name, type, schema, row_estimate, comment}, ...]
    total_count: int = 0


@dataclass
class ColumnInfo:
    """List of columns for a specific table/object."""

    table_name: str
    columns: list[dict[str, Any]]  # [{name, data_type, nullable, max_length, comment}, ...]


# ---------------------------------------------------------------------------
# Abstract Base Class
# ---------------------------------------------------------------------------

class BaseSourceAdapter(ABC):
    """
    Abstract base for all DFMiner source adapters.

    Subclasses MUST set class-level ADAPTER_TYPE and CONNECTOR_TYPES
    and implement the four abstract methods.
    """

    ADAPTER_TYPE: str = ""  # e.g. "JDBC", "REST_API", "BIP_SOAP"
    CONNECTOR_TYPES: list[str] = []  # e.g. ["ORACLE_DB", "MSSQL", ...]

    def __init__(self, params: AdapterConnectionParams) -> None:
        self.params = params

    # -- Required ----------------------------------------------------------

    @abstractmethod
    def test_connection(self) -> ConnectionTestResult:
        """Test connectivity and return a result."""
        ...

    @abstractmethod
    def execute_query(
        self,
        query: str,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        """Execute a SQL/SOQL query and return results."""
        ...

    @abstractmethod
    def extract_table(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
    ) -> ExtractionResult:
        """Extract data from a named table/object."""
        ...

    @abstractmethod
    def get_tables(self, search: str | None = None) -> SchemaInfo:
        """List available tables/objects."""
        ...

    @abstractmethod
    def get_columns(self, table_name: str) -> ColumnInfo:
        """Get column metadata for a specific table/object."""
        ...

    # -- Optional (default implementations) --------------------------------

    def extract_table_streaming(
        self,
        table_name: str,
        columns: list[str] | None = None,
        filters: list[dict] | None = None,
        max_rows: int | None = None,
        batch_size: int = 5000,
    ) -> Generator[ExtractionResult, None, None]:
        """
        Streaming extraction -- yields batches of ExtractionResult.

        Default implementation delegates to extract_table() as a single batch.
        Adapters that support server-side cursors should override.
        """
        result = self.extract_table(
            table_name=table_name,
            columns=columns,
            filters=filters,
            max_rows=max_rows,
        )
        yield result

    def close(self) -> None:
        """Release resources. Override if the adapter holds connections."""
        pass

    def __enter__(self) -> BaseSourceAdapter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
