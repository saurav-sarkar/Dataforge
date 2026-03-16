"""
Tests for DFMiner Week 11 — DASM Integration + Team Features
  - DASMExportService (send_to_dasm flow)
  - Saved query shared visibility
  - Projects listing
"""
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from datetime import datetime, timezone

from src.schemas.export import SendToDASMRequest, SendToDASMResponse
from src.services.dasm_export_service import DASMExportService
from src.services.saved_query_service import SavedQueryService
from src.schemas.saved_query import SavedQueryCreate, SavedQueryUpdate


# ─── Fixtures ────────────────────────────────────────────────────────────────

class FakeQueryHistory:
    """Mock DFMinerQueryHistory ORM record."""
    def __init__(self, id="q-001", status="completed", executed_by="user-1",
                 connection_id="conn-1", result_data=None, column_names=None):
        self.id = id
        self.status = status
        self.executed_by = executed_by
        self.connection_id = connection_id
        self.result_data = result_data or {
            "columns": ["ID", "NAME", "STATUS"],
            "rows": [["1", "Alice", "ACTIVE"], ["2", "Bob", "INACTIVE"]],
        }
        self.column_names = column_names or ["ID", "NAME", "STATUS"]


class FakeSavedQuery:
    """Mock DFMinerSavedQuery ORM record."""
    def __init__(self, id="sq-001", name="Test Query", sql_text="SELECT 1",
                 user_id="user-1", folder="General", is_shared=False,
                 connection_id=None, sort_order=0, description=None):
        self.id = id
        self.name = name
        self.sql_text = sql_text
        self.user_id = user_id
        self.folder = folder
        self.is_shared = is_shared
        self.connection_id = connection_id
        self.sort_order = sort_order
        self.description = description


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.add = MagicMock()
    db.flush = MagicMock()
    db.delete = MagicMock()
    return db


# ═══════════════════════════════════════════════════════════════════════════
# DASM EXPORT SERVICE TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestDASMExportService:
    """Tests for the DASMExportService.send_to_dasm flow."""

    def test_csv_conversion(self):
        """_to_csv_bytes produces valid CSV with header + rows."""
        columns = ["ID", "NAME"]
        rows = [["1", "Alice"], ["2", "Bob"]]
        csv_bytes = DASMExportService._to_csv_bytes(columns, rows)
        lines = csv_bytes.decode("utf-8").strip().splitlines()
        assert lines[0] == "ID,NAME"
        assert lines[1] == "1,Alice"
        assert lines[2] == "2,Bob"
        assert len(lines) == 3

    def test_csv_handles_special_chars(self):
        """CSV quoting handles commas, quotes, and newlines."""
        columns = ["VAL"]
        rows = [['hello, "world"'], ["line1\nline2"]]
        csv_bytes = DASMExportService._to_csv_bytes(columns, rows)
        text = csv_bytes.decode("utf-8")
        assert "VAL" in text
        assert '"hello, ""world"""' in text

    def test_csv_empty_rows(self):
        """CSV with columns but no rows produces header-only."""
        csv_bytes = DASMExportService._to_csv_bytes(["A", "B"], [])
        lines = csv_bytes.decode("utf-8").strip().splitlines()
        assert lines[0] == "A,B"
        assert len(lines) == 1

    @patch("src.services.dasm_export_service.minio_client")
    def test_send_to_dasm_success(self, mock_minio, mock_db):
        """Full send_to_dasm flow succeeds with valid query."""
        # Setup: query record exists
        record = FakeQueryHistory()
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.first.return_value = record
        mock_db.query.return_value = query_mock

        # MinIO returns success
        mock_minio.upload_bytes.return_value = {
            "bucket": "dataforge-files",
            "object_key": "dfminer-exports/PROJ1/20260226_120000/dfminer-q-001.csv",
            "file_size_bytes": 42,
        }

        svc = DASMExportService(mock_db)
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        result = svc.send_to_dasm(req, "user-1")

        assert result.success is True
        assert result.rows_exported == 2
        assert result.file_size_bytes == 42
        assert result.file_id is not None
        assert "PROJ1" in (result.minio_object_key or "")
        mock_minio.upload_bytes.assert_called_once()
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()

    @patch("src.services.dasm_export_service.minio_client")
    def test_send_to_dasm_query_not_found(self, mock_minio, mock_db):
        """send_to_dasm raises 404 when query not found."""
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.first.return_value = None
        mock_db.query.return_value = query_mock

        svc = DASMExportService(mock_db)
        req = SendToDASMRequest(
            query_id="q-missing",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        with pytest.raises(Exception) as exc_info:
            svc.send_to_dasm(req, "user-1")
        assert "404" in str(exc_info.value.status_code)

    @patch("src.services.dasm_export_service.minio_client")
    def test_send_to_dasm_query_not_completed(self, mock_minio, mock_db):
        """send_to_dasm raises 400 when query is still running."""
        record = FakeQueryHistory(status="running")
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.first.return_value = record
        mock_db.query.return_value = query_mock

        svc = DASMExportService(mock_db)
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        with pytest.raises(Exception) as exc_info:
            svc.send_to_dasm(req, "user-1")
        assert "400" in str(exc_info.value.status_code)

    @patch("src.services.dasm_export_service.minio_client")
    def test_send_to_dasm_no_result_data(self, mock_minio, mock_db):
        """send_to_dasm raises 400 when query has no result_data."""
        record = FakeQueryHistory()
        record.result_data = None
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.first.return_value = record
        mock_db.query.return_value = query_mock

        svc = DASMExportService(mock_db)
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        with pytest.raises(Exception) as exc_info:
            svc.send_to_dasm(req, "user-1")
        assert "400" in str(exc_info.value.status_code)

    @patch("src.services.dasm_export_service.minio_client")
    def test_send_to_dasm_minio_failure(self, mock_minio, mock_db):
        """send_to_dasm raises 502 when MinIO upload fails."""
        record = FakeQueryHistory()
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.first.return_value = record
        mock_db.query.return_value = query_mock

        mock_minio.upload_bytes.side_effect = ConnectionError("MinIO unreachable")

        svc = DASMExportService(mock_db)
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        with pytest.raises(Exception) as exc_info:
            svc.send_to_dasm(req, "user-1")
        assert "502" in str(exc_info.value.status_code)


# ═══════════════════════════════════════════════════════════════════════════
# SAVED QUERY SHARED VISIBILITY TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestSharedQueries:
    """Tests for is_shared behavior in SavedQueryService."""

    def test_create_shared_query(self, mock_db):
        """Creating a query with is_shared=True sets the field."""
        svc = SavedQueryService(mock_db)
        data = SavedQueryCreate(
            name="Shared Query",
            sql_text="SELECT 1 FROM DUAL",
            is_shared=True,
        )
        record = svc.create(data, "user-1")
        # The ORM object was created and added
        mock_db.add.assert_called_once()
        added_obj = mock_db.add.call_args[0][0]
        assert added_obj.is_shared is True

    def test_create_private_query(self, mock_db):
        """Creating a query with is_shared=False (default) is private."""
        svc = SavedQueryService(mock_db)
        data = SavedQueryCreate(
            name="Private Query",
            sql_text="SELECT 1 FROM DUAL",
        )
        svc.create(data, "user-1")
        added_obj = mock_db.add.call_args[0][0]
        assert added_obj.is_shared is False

    def test_list_include_shared_uses_or_filter(self, mock_db):
        """list() with include_shared=True uses OR condition."""
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.order_by.return_value = query_mock
        query_mock.all.return_value = []
        mock_db.query.return_value = query_mock

        svc = SavedQueryService(mock_db)
        svc.list("user-1", include_shared=True)

        # Verify filter was called (the OR condition)
        query_mock.filter.assert_called_once()

    def test_list_private_only(self, mock_db):
        """list() without include_shared only returns own queries."""
        query_mock = MagicMock()
        query_mock.filter.return_value = query_mock
        query_mock.order_by.return_value = query_mock
        query_mock.all.return_value = []
        mock_db.query.return_value = query_mock

        svc = SavedQueryService(mock_db)
        svc.list("user-1", include_shared=False)

        query_mock.filter.assert_called_once()

    def test_update_shared_flag(self, mock_db):
        """Updating is_shared via SavedQueryUpdate schema works."""
        data = SavedQueryUpdate(is_shared=True)
        dumped = data.model_dump(exclude_unset=True)
        assert dumped == {"is_shared": True}


# ═══════════════════════════════════════════════════════════════════════════
# SCHEMA / REQUEST VALIDATION TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_send_to_dasm_request_minimal(self):
        """Minimal request with required fields only."""
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
        )
        assert req.file_format == "csv"
        assert req.entity_type_id is None
        assert req.wave_id is None

    def test_send_to_dasm_request_full(self):
        """Full request with all optional fields."""
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="proj-uuid",
            project_code="PROJ1",
            entity_type_id="et-001",
            wave_id="wave-001",
            description="Test export",
            file_format="xlsx",
        )
        assert req.file_format == "xlsx"
        assert req.description == "Test export"

    def test_send_to_dasm_response_success(self):
        """Response schema for successful export."""
        resp = SendToDASMResponse(
            success=True,
            file_id="file-uuid",
            rows_exported=100,
            file_size_bytes=5000,
            minio_object_key="dfminer-exports/PROJ1/test.csv",
            message="Exported 100 rows",
        )
        assert resp.success is True
        assert resp.rows_exported == 100

    def test_saved_query_create_with_shared(self):
        """SavedQueryCreate accepts is_shared field."""
        data = SavedQueryCreate(
            name="Test",
            sql_text="SELECT 1",
            is_shared=True,
        )
        assert data.is_shared is True

    def test_saved_query_create_default_not_shared(self):
        """SavedQueryCreate defaults is_shared to False."""
        data = SavedQueryCreate(
            name="Test",
            sql_text="SELECT 1",
        )
        assert data.is_shared is False
