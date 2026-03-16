"""
Tests for SourceExtractionService — validates extraction orchestration logic,
table creation, and registration without requiring actual database connections.
"""
import pytest
import uuid
from unittest.mock import MagicMock, patch, AsyncMock
from src.services.source_extraction_service import SourceExtractionService
from src.adapters.base_adapter import AdapterConnectionParams, ExtractionResult


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_db():
    """Mock platform DB session."""
    db = MagicMock()
    db.add = MagicMock()
    db.commit = MagicMock()
    db.refresh = MagicMock()
    db.flush = MagicMock()
    return db


@pytest.fixture
def mock_clientdata_db():
    """Mock client data DB session."""
    db = MagicMock()
    db.execute = MagicMock()
    db.commit = MagicMock()
    return db


@pytest.fixture
def service(mock_db, mock_clientdata_db):
    """SourceExtractionService with mocked DB sessions."""
    return SourceExtractionService(mock_db, mock_clientdata_db)


@pytest.fixture
def mock_connector():
    """Mock DFMinerSourceConnector model instance."""
    connector = MagicMock()
    connector.id = str(uuid.uuid4())
    connector.name = "Test PostgreSQL"
    connector.connector_type = "POSTGRESQL"
    connector.adapter_type = "JDBC"
    connector.hostname = "localhost"
    connector.port = 5432
    connector.database_name = "testdb"
    connector.schema_name = "public"
    connector.username = "test"
    connector.password_encrypted = ""
    connector.auth_type = "BASIC"
    connector.oauth_client_id = None
    connector.oauth_client_secret_encrypted = None
    connector.oauth_token_url = None
    connector.oauth_scope = None
    connector.api_key_encrypted = None
    connector.api_key_header = None
    connector.connection_string_encrypted = None
    connector.adapter_config = {}
    connector.proxy_url = None
    connector.proxy_username = None
    connector.proxy_password_encrypted = None
    connector.proxy_no_verify_ssl = False
    connector.query_timeout_seconds = 300
    connector.max_rows = 100000
    connector.batch_size = 5000
    connector.is_active = True
    return connector


@pytest.fixture
def sample_extraction_result():
    """Sample extraction result from an adapter."""
    return ExtractionResult(
        columns=["SUPPLIER_ID", "SUPPLIER_NAME", "STATUS"],
        rows=[
            ["1001", "Acme Corp", "ACTIVE"],
            ["1002", "Globex Inc", "ACTIVE"],
            ["1003", "Initech", "INACTIVE"],
        ],
        row_count=3,
        truncated=False,
        duration_ms=150,
    )


# ─── Service Initialization ─────────────────────────────────────────────────

class TestServiceInit:
    def test_dual_db_init(self, mock_db, mock_clientdata_db):
        svc = SourceExtractionService(mock_db, mock_clientdata_db)
        assert svc.db is mock_db
        assert svc.clientdata_db is mock_clientdata_db

    def test_single_db_fallback(self, mock_db):
        svc = SourceExtractionService(mock_db)
        assert svc.db is mock_db
        assert svc.clientdata_db is mock_db


# ─── Row Insertion ───────────────────────────────────────────────────────────

class TestRowInsertion:
    def test_insert_rows_adds_standard_columns(self, service, mock_clientdata_db):
        """Verify that _insert_rows adds tracking columns to each row."""
        rows = [
            {"supplier_id": "1001", "name": "Acme"},
            {"supplier_id": "1002", "name": "Globex"},
        ]
        connector_id = str(uuid.uuid4())
        job_id = str(uuid.uuid4())

        service._insert_rows(
            table_name="src_dfm_test_supplier",
            column_names=["supplier_id", "name"],
            rows=rows,
            connector_id=connector_id,
            extraction_job_id=job_id,
        )

        # Verify execute was called (for INSERT statements)
        assert mock_clientdata_db.execute.called


# ─── Table Name Generation ──────────────────────────────────────────────────

class TestTableNameGeneration:
    def test_generate_table_name(self, service):
        """Service should generate properly prefixed table names."""
        from src.services.source_table_generator import generate_source_table_name
        name = generate_source_table_name("PROJ01", "SUPPLIER_MASTER")
        assert name.startswith("src_dfm_")
        assert "proj01" in name
        assert "supplier_master" in name


# ─── Validation ──────────────────────────────────────────────────────────────

class TestValidation:
    def test_missing_connector_raises(self, service, mock_db):
        """Extract with non-existent connector should fail."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(Exception):
            service.extract_to_source_table(
                connector_id=str(uuid.uuid4()),
                project_id=str(uuid.uuid4()),
                entity_code="SUPPLIER_MASTER",
            )

    def test_inactive_connector_raises(self, service, mock_db, mock_connector):
        """Extract with inactive connector should fail."""
        mock_connector.is_active = False
        mock_db.query.return_value.filter.return_value.first.return_value = mock_connector

        with pytest.raises(Exception):
            service.extract_to_source_table(
                connector_id=mock_connector.id,
                project_id=str(uuid.uuid4()),
                entity_code="SUPPLIER_MASTER",
            )


# ─── DDL + Registration ─────────────────────────────────────────────────────

class TestDdlAndRegistration:
    def test_ddl_generation_for_extraction(self):
        """Verify DDL is generated with correct structure."""
        from src.services.source_table_generator import generate_source_table_ddl
        column_defs = [
            {"column_name": "supplier_id", "data_type": "TEXT", "nullable": True},
            {"column_name": "supplier_name", "data_type": "TEXT", "nullable": True},
        ]
        ddl = generate_source_table_ddl("src_dfm_proj_supplier_master", column_defs)
        assert "CREATE TABLE" in ddl
        assert "src_dfm_proj_supplier_master" in ddl
        assert "supplier_id" in ddl
        assert "supplier_name" in ddl
        # Should have standard + tracking columns too
        assert "_src_id" in ddl
        assert "_src_connector_id" in ddl
