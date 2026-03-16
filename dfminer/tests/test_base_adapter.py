"""
Tests for the BaseSourceAdapter ABC and adapter registry.
"""
import pytest
from src.adapters.base_adapter import (
    BaseSourceAdapter,
    AdapterConnectionParams,
    ExtractionResult,
    ConnectionTestResult,
    SchemaInfo,
    ColumnInfo,
)
from src.adapters.registry import (
    register_adapter,
    get_adapter,
    list_adapters,
    _ADAPTER_REGISTRY,
)


# ─── Concrete test adapter ──────────────────────────────────────────────────

class _StubAdapter(BaseSourceAdapter):
    """Minimal concrete adapter for testing the ABC contract."""
    ADAPTER_TYPE = "STUB"
    CONNECTOR_TYPES = ["STUB_DB"]

    def test_connection(self) -> ConnectionTestResult:
        return ConnectionTestResult(success=True, message="OK", latency_ms=1)

    def execute_query(self, query: str, max_rows: int | None = None) -> ExtractionResult:
        return ExtractionResult(
            columns=["id", "name"],
            rows=[[1, "Alice"], [2, "Bob"]],
            row_count=2,
            truncated=False,
            duration_ms=5,
        )

    def extract_table(self, table_name: str, columns=None, filters=None, max_rows=None) -> ExtractionResult:
        return self.execute_query(f"SELECT * FROM {table_name}", max_rows)

    def get_tables(self, search=None) -> SchemaInfo:
        return SchemaInfo(tables=[{"name": "users", "type": "TABLE", "row_count": 100}])

    def get_columns(self, table_name: str) -> ColumnInfo:
        return ColumnInfo(
            table_name=table_name,
            columns=[{"name": "id", "data_type": "INTEGER", "nullable": False}],
        )


# ─── AdapterConnectionParams ────────────────────────────────────────────────

class TestAdapterConnectionParams:
    def test_minimal_params(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
        )
        assert params.connector_type == "POSTGRESQL"
        assert params.hostname == "localhost"
        assert params.port is None
        assert params.adapter_config == {}

    def test_full_params(self):
        params = AdapterConnectionParams(
            connector_type="ORACLE_DB",
            hostname="db.example.com",
            port=1521,
            database_name="ORCL",
            schema_name="HR",
            username="admin",
            password="secret",
            adapter_config={"driver": "cx_Oracle"},
            query_timeout_seconds=60,
            max_rows=5000,
        )
        assert params.port == 1521
        assert params.adapter_config["driver"] == "cx_Oracle"
        assert params.query_timeout_seconds == 60


# ─── ExtractionResult ───────────────────────────────────────────────────────

class TestExtractionResult:
    def test_basic_result(self):
        result = ExtractionResult(
            columns=["a", "b"],
            rows=[[1, 2]],
            row_count=1,
            truncated=False,
            duration_ms=10,
        )
        assert result.row_count == 1
        assert not result.truncated

    def test_truncated_result(self):
        result = ExtractionResult(
            columns=["x"],
            rows=[[i] for i in range(100)],
            row_count=100,
            truncated=True,
            duration_ms=50,
        )
        assert result.truncated
        assert len(result.rows) == 100


# ─── ConnectionTestResult ───────────────────────────────────────────────────

class TestConnectionTestResult:
    def test_success(self):
        r = ConnectionTestResult(success=True, message="Connected", latency_ms=42)
        assert r.success
        assert r.latency_ms == 42

    def test_failure(self):
        r = ConnectionTestResult(success=False, message="Timeout", latency_ms=None)
        assert not r.success
        assert r.latency_ms is None


# ─── Abstract contract ──────────────────────────────────────────────────────

class TestBaseSourceAdapter:
    def test_cannot_instantiate_abc(self):
        with pytest.raises(TypeError):
            BaseSourceAdapter(AdapterConnectionParams(connector_type="X", hostname="h"))  # type: ignore

    def test_stub_adapter_implements_contract(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        assert adapter.params.connector_type == "STUB_DB"

    def test_test_connection(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        result = adapter.test_connection()
        assert result.success

    def test_execute_query(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        result = adapter.execute_query("SELECT 1")
        assert result.row_count == 2
        assert result.columns == ["id", "name"]

    def test_extract_table(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        result = adapter.extract_table("users")
        assert result.row_count == 2

    def test_get_tables(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        info = adapter.get_tables()
        assert len(info.tables) == 1
        assert info.tables[0]["name"] == "users"

    def test_get_columns(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = _StubAdapter(params)
        info = adapter.get_columns("users")
        assert info.table_name == "users"
        assert len(info.columns) == 1

    def test_context_manager(self):
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        with _StubAdapter(params) as adapter:
            result = adapter.execute_query("SELECT 1")
            assert result.row_count == 2


# ─── Adapter Registry ───────────────────────────────────────────────────────

class TestAdapterRegistry:
    def test_register_and_get(self):
        # Register our stub
        register_adapter("STUB_DB", _StubAdapter)
        params = AdapterConnectionParams(connector_type="STUB_DB", hostname="localhost")
        adapter = get_adapter("STUB_DB", params)
        assert isinstance(adapter, _StubAdapter)

    def test_get_unregistered_raises(self):
        with pytest.raises(KeyError, match="No adapter registered"):
            get_adapter(
                "NONEXISTENT_DB",
                AdapterConnectionParams(connector_type="NONEXISTENT_DB", hostname="x"),
            )

    def test_list_adapters(self):
        register_adapter("STUB_DB", _StubAdapter)
        adapters = list_adapters()
        stub_entry = next((a for a in adapters if a["connector_type"] == "STUB_DB"), None)
        assert stub_entry is not None
        assert stub_entry["adapter_type"] == "STUB"

    def test_builtin_adapters_registered(self):
        """Verify that importing the adapters package auto-registers real adapters."""
        import src.adapters  # noqa: F401
        adapters = list_adapters()
        registered_types = [a["connector_type"] for a in adapters]
        # At minimum, direct DB types should be registered
        for ct in ["ORACLE_DB", "MSSQL", "POSTGRESQL", "MYSQL", "DB2"]:
            assert ct in registered_types, f"{ct} not auto-registered"
