"""
Tests for DirectDBAdapter — validates dialect mapping, connection string
building, and query execution logic using mocked SQLAlchemy engines.
"""
import pytest
from unittest.mock import patch, MagicMock
from src.adapters.base_adapter import AdapterConnectionParams, ExtractionResult
from src.adapters.direct_db_adapter import DirectDBAdapter


# ─── Dialect Mapping ─────────────────────────────────────────────────────────

class TestDialectMapping:
    def test_postgresql_dialect(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="mydb",
            username="user",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "postgresql+psycopg2"

    def test_mssql_dialect(self):
        params = AdapterConnectionParams(
            connector_type="MSSQL",
            hostname="sql.local",
            port=1433,
            database_name="master",
            username="sa",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "mssql+pyodbc"

    def test_oracle_dialect(self):
        params = AdapterConnectionParams(
            connector_type="ORACLE_DB",
            hostname="ora.local",
            port=1521,
            database_name="ORCL",
            username="system",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "oracle+cx_oracle"

    def test_mysql_dialect(self):
        params = AdapterConnectionParams(
            connector_type="MYSQL",
            hostname="mysql.local",
            port=3306,
            database_name="app",
            username="root",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "mysql+pymysql"

    def test_db2_dialect(self):
        params = AdapterConnectionParams(
            connector_type="DB2",
            hostname="db2.local",
            port=50000,
            database_name="sample",
            username="db2inst",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "ibm_db_sa"

    def test_unknown_connector_type_raises(self):
        params = AdapterConnectionParams(
            connector_type="UNKNOWN_DB",
            hostname="localhost",
        )
        with pytest.raises(ValueError, match="Unsupported connector type"):
            DirectDBAdapter(params)


# ─── Default Ports ───────────────────────────────────────────────────────────

class TestDefaultPorts:
    def test_default_port_postgresql(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            database_name="test",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._port == 5432

    def test_default_port_mssql(self):
        params = AdapterConnectionParams(
            connector_type="MSSQL",
            hostname="localhost",
            database_name="test",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._port == 1433

    def test_custom_port_overrides_default(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5433,
            database_name="test",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._port == 5433


# ─── Connection String Building ──────────────────────────────────────────────

class TestConnectionString:
    def test_explicit_connection_string_override(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            connection_string="postgresql://user:pass@custom:5432/db",
        )
        adapter = DirectDBAdapter(params)
        assert adapter._connection_url == "postgresql://user:pass@custom:5432/db"

    def test_adapter_config_dialect_override(self):
        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="test",
            username="user",
            password="pass",
            adapter_config={"dialect": "postgresql+asyncpg"},
        )
        adapter = DirectDBAdapter(params)
        assert adapter._dialect == "postgresql+asyncpg"


# ─── Test Connection ─────────────────────────────────────────────────────────

class TestTestConnection:
    @patch("src.adapters.direct_db_adapter.create_engine")
    def test_successful_connection(self, mock_create_engine):
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        mock_conn.execute.return_value = MagicMock()
        mock_create_engine.return_value = mock_engine

        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="test",
            username="user",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        result = adapter.test_connection()
        assert result.success
        assert result.latency_ms is not None

    @patch("src.adapters.direct_db_adapter.create_engine")
    def test_failed_connection(self, mock_create_engine):
        mock_engine = MagicMock()
        mock_engine.connect.side_effect = Exception("Connection refused")
        mock_create_engine.return_value = mock_engine

        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="test",
        )
        adapter = DirectDBAdapter(params)
        result = adapter.test_connection()
        assert not result.success
        assert "Connection refused" in result.message


# ─── Execute Query ───────────────────────────────────────────────────────────

class TestExecuteQuery:
    @patch("src.adapters.direct_db_adapter.create_engine")
    def test_query_returns_results(self, mock_create_engine):
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_result.keys.return_value = ["id", "name"]
        mock_result.fetchmany.side_effect = [
            [(1, "Alice"), (2, "Bob")],
            [],
        ]
        mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        mock_conn.execute.return_value = mock_result
        mock_create_engine.return_value = mock_engine

        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="test",
            username="user",
            password="pass",
        )
        adapter = DirectDBAdapter(params)
        result = adapter.execute_query("SELECT id, name FROM users")
        assert result.columns == ["id", "name"]
        assert result.row_count == 2
        assert not result.truncated

    @patch("src.adapters.direct_db_adapter.create_engine")
    def test_query_with_max_rows(self, mock_create_engine):
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_result.keys.return_value = ["id"]
        # Return more than max_rows
        mock_result.fetchmany.side_effect = [
            [(i,) for i in range(10)],
            [(i,) for i in range(10, 15)],
            [],
        ]
        mock_engine.connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        mock_conn.execute.return_value = mock_result
        mock_create_engine.return_value = mock_engine

        params = AdapterConnectionParams(
            connector_type="POSTGRESQL",
            hostname="localhost",
            port=5432,
            database_name="test",
        )
        adapter = DirectDBAdapter(params)
        result = adapter.execute_query("SELECT id FROM t", max_rows=10)
        assert result.row_count == 10
        assert result.truncated


# ─── Class Attributes ────────────────────────────────────────────────────────

class TestClassAttributes:
    def test_adapter_type(self):
        assert DirectDBAdapter.ADAPTER_TYPE == "JDBC"

    def test_connector_types(self):
        expected = {"ORACLE_DB", "MSSQL", "POSTGRESQL", "MYSQL", "DB2"}
        assert set(DirectDBAdapter.CONNECTOR_TYPES) == expected
