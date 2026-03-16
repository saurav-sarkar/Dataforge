"""
Tests for DFMiner Week 13 — Reference Table Export + AI SQL
  - Reference table DDL generator
  - Reference table service
  - AI SQL service
  - Export schemas
"""
import json
import pytest
from unittest.mock import MagicMock, patch, ANY


# ═══════════════════════════════════════════════════════════════════════════
# REFERENCE TABLE DDL GENERATOR
# ═══════════════════════════════════════════════════════════════════════════

class TestRefTableGenerator:
    """Tests for reference table DDL generation utilities."""

    def test_sanitize_column_name_basic(self):
        from src.services.ref_table_generator import sanitize_column_name
        assert sanitize_column_name("PERSON_ID") == "person_id"

    def test_sanitize_column_name_special_chars(self):
        from src.services.ref_table_generator import sanitize_column_name
        assert sanitize_column_name("First Name!") == "first_name"

    def test_sanitize_column_name_leading_digit(self):
        from src.services.ref_table_generator import sanitize_column_name
        assert sanitize_column_name("123col") == "col_123col"

    def test_sanitize_table_name_adds_prefix(self):
        from src.services.ref_table_generator import sanitize_table_name
        result = sanitize_table_name("suppliers_active")
        assert result == "ref_dfm_suppliers_active"

    def test_sanitize_table_name_no_double_prefix(self):
        from src.services.ref_table_generator import sanitize_table_name
        result = sanitize_table_name("ref_dfm_already_prefixed")
        assert result == "ref_dfm_already_prefixed"

    def test_sanitize_table_name_special_chars(self):
        from src.services.ref_table_generator import sanitize_table_name
        result = sanitize_table_name("My Table (active)")
        assert result == "ref_dfm_my_table_active"

    def test_infer_pg_type_always_text(self):
        """All data columns use TEXT — BIP data is strings, type inference is unreliable."""
        from src.services.ref_table_generator import infer_pg_type
        assert infer_pg_type(["1", "2", "100", "999"]) == "TEXT"
        assert infer_pg_type(["1.5", "2.7", "100.0"]) == "TEXT"
        assert infer_pg_type(["hello", "world"]) == "TEXT"
        assert infer_pg_type([None, None, ""]) == "TEXT"
        assert infer_pg_type(["2024-01-15", "2024-02-20"]) == "TEXT"

    def test_infer_column_definitions(self):
        from src.services.ref_table_generator import infer_column_definitions
        columns = ["ID", "NAME", "AMOUNT"]
        rows = [["1", "Alice", "100.50"], ["2", "Bob", "200.75"]]
        defs = infer_column_definitions(columns, rows)
        assert len(defs) == 3
        assert defs[0]["name"] == "id"
        assert defs[0]["data_type"] == "TEXT"
        assert defs[1]["name"] == "name"
        assert defs[1]["data_type"] == "TEXT"
        assert defs[2]["name"] == "amount"
        assert defs[2]["data_type"] == "TEXT"

    def test_generate_reference_table_ddl(self):
        from src.services.ref_table_generator import generate_reference_table_ddl
        col_defs = [
            {"name": "supplier_id", "data_type": "BIGINT", "nullable": False},
            {"name": "supplier_name", "data_type": "TEXT", "nullable": True},
        ]
        ddl, indexes = generate_reference_table_ddl("ref_dfm_suppliers", col_defs)
        assert "CREATE TABLE public.ref_dfm_suppliers" in ddl
        assert "_ref_id UUID NOT NULL DEFAULT gen_random_uuid()" in ddl
        assert "_extracted_at TIMESTAMP" in ddl
        assert "supplier_id BIGINT NOT NULL" in ddl
        assert "supplier_name TEXT" in ddl
        assert "PRIMARY KEY (_ref_id)" in ddl
        assert len(indexes) >= 2  # _extracted_at + _is_active indexes

    def test_generate_reference_table_ddl_with_key_columns(self):
        from src.services.ref_table_generator import generate_reference_table_ddl
        col_defs = [{"name": "code", "data_type": "TEXT", "nullable": True}]
        ddl, indexes = generate_reference_table_ddl(
            "ref_dfm_lookup", col_defs, key_columns=["code"]
        )
        assert any("idx_ref_dfm_lookup_code" in idx for idx in indexes)


# ═══════════════════════════════════════════════════════════════════════════
# REFERENCE TABLE SERVICE
# ═══════════════════════════════════════════════════════════════════════════

class TestRefTableService:
    """Tests for reference table service."""

    def test_create_reference_table_query_not_found(self):
        from src.services.ref_table_service import RefTableService
        from fastapi import HTTPException

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.first.return_value = None
        mock_clientdata_db = MagicMock()

        svc = RefTableService(mock_db, mock_clientdata_db)
        with pytest.raises(HTTPException) as exc:
            svc.create_reference_table("q-001", "test_table", "user-1")
        assert exc.value.status_code == 404

    def test_create_reference_table_not_completed(self):
        from src.services.ref_table_service import RefTableService
        from fastapi import HTTPException

        mock_record = MagicMock()
        mock_record.status = "failed"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.first.return_value = mock_record
        mock_clientdata_db = MagicMock()

        svc = RefTableService(mock_db, mock_clientdata_db)
        with pytest.raises(HTTPException) as exc:
            svc.create_reference_table("q-001", "test_table", "user-1")
        assert exc.value.status_code == 400

    def test_create_reference_table_no_data(self):
        from src.services.ref_table_service import RefTableService
        from fastapi import HTTPException

        mock_record = MagicMock()
        mock_record.status = "completed"
        mock_record.result_data = None

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.first.return_value = mock_record
        mock_clientdata_db = MagicMock()

        svc = RefTableService(mock_db, mock_clientdata_db)
        with pytest.raises(HTTPException) as exc:
            svc.create_reference_table("q-001", "test_table", "user-1")
        assert exc.value.status_code == 400

    def test_create_reference_table_no_columns(self):
        from src.services.ref_table_service import RefTableService
        from fastapi import HTTPException

        mock_record = MagicMock()
        mock_record.status = "completed"
        mock_record.result_data = {"columns": [], "rows": []}

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.first.return_value = mock_record
        mock_clientdata_db = MagicMock()

        svc = RefTableService(mock_db, mock_clientdata_db)
        with pytest.raises(HTTPException) as exc:
            svc.create_reference_table("q-001", "test_table", "user-1")
        assert exc.value.status_code == 400

    def test_extract_source_table(self):
        from src.services.ref_table_service import RefTableService
        assert RefTableService._extract_source_table(
            "SELECT * FROM POZ_SUPPLIERS WHERE ROWNUM <= 100"
        ) == "POZ_SUPPLIERS"

    def test_extract_source_table_no_from(self):
        from src.services.ref_table_service import RefTableService
        assert RefTableService._extract_source_table("SELECT 1 AS TEST_COL") is None


# ═══════════════════════════════════════════════════════════════════════════
# EXPORT SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════

class TestExportSchemas:
    """Tests for export request/response schemas."""

    def test_save_as_ref_table_request_valid(self):
        from src.schemas.export import SaveAsRefTableRequest
        req = SaveAsRefTableRequest(
            query_id="q-001",
            table_name="suppliers",
            display_name="Active Suppliers",
            project_id="proj-001",
        )
        assert req.query_id == "q-001"
        assert req.table_name == "suppliers"
        assert req.project_id == "proj-001"
        assert req.key_columns is None

    def test_save_as_ref_table_request_with_keys(self):
        from src.schemas.export import SaveAsRefTableRequest
        req = SaveAsRefTableRequest(
            query_id="q-001",
            table_name="suppliers",
            project_id="proj-001",
            key_columns=["supplier_id", "supplier_name"],
        )
        assert len(req.key_columns) == 2

    def test_save_as_ref_table_response(self):
        from src.schemas.export import SaveAsRefTableResponse
        resp = SaveAsRefTableResponse(
            ref_table_id="rt-001",
            table_name="ref_dfm_suppliers",
            display_name="Active Suppliers",
            column_count=5,
            row_count=100,
            column_definitions=[{"name": "id", "data_type": "BIGINT"}],
            message="Created successfully",
        )
        assert resp.success is True
        assert resp.row_count == 100

    def test_send_to_dasm_request_unchanged(self):
        from src.schemas.export import SendToDASMRequest
        req = SendToDASMRequest(
            query_id="q-001",
            project_id="p-001",
            project_code="PROJ001",
        )
        assert req.file_format == "csv"


# ═══════════════════════════════════════════════════════════════════════════
# AI SQL SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════

class TestAISQLSchemas:
    """Tests for AI SQL request/response schemas."""

    def test_generate_sql_request(self):
        from src.schemas.ai import GenerateSQLRequest
        req = GenerateSQLRequest(
            prompt="Find all active suppliers",
            connection_id="conn-1",
            table_hint="POZ_SUPPLIERS",
        )
        assert req.prompt == "Find all active suppliers"

    def test_fix_sql_request(self):
        from src.schemas.ai import FixSQLRequest
        req = FixSQLRequest(
            sql="SELECT * FROM WRONG_TABLE",
            error_message="ORA-00942: table or view does not exist",
            connection_id="conn-1",
        )
        assert req.error_message.startswith("ORA-00942")

    def test_generate_sql_response(self):
        from src.schemas.ai import GenerateSQLResponse
        resp = GenerateSQLResponse(
            sql="SELECT * FROM POZ_SUPPLIERS",
            explanation="Fetches all suppliers",
            tables_used=["POZ_SUPPLIERS"],
            confidence="high",
        )
        assert resp.confidence == "high"

    def test_fix_sql_response(self):
        from src.schemas.ai import FixSQLResponse
        resp = FixSQLResponse(
            original_sql="SELECT * FROM WRONG",
            fixed_sql="SELECT * FROM POZ_SUPPLIERS",
            explanation="Table name was incorrect",
            changes_made=["Changed table name"],
        )
        assert len(resp.changes_made) == 1


# ═══════════════════════════════════════════════════════════════════════════
# AI SQL SERVICE
# ═══════════════════════════════════════════════════════════════════════════

class TestAISQLService:
    """Tests for AI SQL service (LLM calls mocked)."""

    @patch("src.services.ai_sql_service.schema_cache")
    @patch("src.services.ai_sql_service.httpx.Client")
    def test_generate_sql_success(self, mock_client_cls, mock_cache):
        from src.services.ai_sql_service import AISQLService

        # Mock schema cache (returns tuple: data, age_seconds)
        mock_cache.get_tables.return_value = (
            [{"table_name": "POZ_SUPPLIERS", "module": "AP"}], 100
        )
        mock_cache.get_columns.return_value = None

        # Mock AI Gateway response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({
                            "sql": "SELECT * FROM POZ_SUPPLIERS WHERE ROWNUM <= 100",
                            "explanation": "Fetches all suppliers",
                            "tables_used": ["POZ_SUPPLIERS"],
                            "confidence": "high",
                        })
                    }
                }
            ]
        }
        mock_client_instance = MagicMock()
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)
        mock_client_instance.post.return_value = mock_response
        mock_client_cls.return_value = mock_client_instance

        mock_db = MagicMock()
        mock_db.add = MagicMock()
        mock_db.flush = MagicMock()
        svc = AISQLService(mock_db)
        # Mock context builder to avoid embedding service calls
        svc._context_builder = MagicMock()
        svc._context_builder.get_relevant_context.return_value = ""
        result = svc.generate_sql("Find all suppliers", "conn-1", "user-1")
        assert result["sql"] == "SELECT * FROM POZ_SUPPLIERS WHERE ROWNUM <= 100"
        assert result["confidence"] == "high"

    @patch("src.services.ai_sql_service.schema_cache")
    @patch("src.services.ai_sql_service.httpx.Client")
    def test_fix_sql_success(self, mock_client_cls, mock_cache):
        from src.services.ai_sql_service import AISQLService

        mock_cache.get_tables.return_value = (None, 0)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({
                            "fixed_sql": "SELECT * FROM POZ_SUPPLIERS",
                            "explanation": "Table name was wrong",
                            "changes_made": ["Fixed table name"],
                        })
                    }
                }
            ]
        }
        mock_client_instance = MagicMock()
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)
        mock_client_instance.post.return_value = mock_response
        mock_client_cls.return_value = mock_client_instance

        mock_db = MagicMock()
        svc = AISQLService(mock_db)
        result = svc.fix_sql(
            "SELECT * FROM WRONG_TABLE",
            "ORA-00942: table not found",
            "conn-1",
            "user-1",
        )
        assert result["fixed_sql"] == "SELECT * FROM POZ_SUPPLIERS"
        assert len(result["changes_made"]) == 1

    @patch("src.services.ai_sql_service.schema_cache")
    @patch("src.services.ai_sql_service.httpx.Client")
    def test_generate_sql_timeout(self, mock_client_cls, mock_cache):
        from src.services.ai_sql_service import AISQLService
        from fastapi import HTTPException
        import httpx

        mock_cache.get_tables.return_value = (None, 0)

        mock_client_instance = MagicMock()
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)
        mock_client_instance.post.side_effect = httpx.TimeoutException("Timed out")
        mock_client_cls.return_value = mock_client_instance

        mock_db = MagicMock()
        svc = AISQLService(mock_db)
        svc._context_builder = MagicMock()
        svc._context_builder.get_relevant_context.return_value = ""
        with pytest.raises(HTTPException) as exc:
            svc.generate_sql("Find suppliers", "conn-1", "user-1")
        assert exc.value.status_code == 504

    @patch("src.services.ai_sql_service.schema_cache")
    @patch("src.services.ai_sql_service.httpx.Client")
    def test_generate_sql_unavailable(self, mock_client_cls, mock_cache):
        from src.services.ai_sql_service import AISQLService
        from fastapi import HTTPException
        import httpx

        mock_cache.get_tables.return_value = (None, 0)

        mock_client_instance = MagicMock()
        mock_client_instance.__enter__ = MagicMock(return_value=mock_client_instance)
        mock_client_instance.__exit__ = MagicMock(return_value=False)
        mock_client_instance.post.side_effect = httpx.ConnectError("Connection refused")
        mock_client_cls.return_value = mock_client_instance

        mock_db = MagicMock()
        svc = AISQLService(mock_db)
        svc._context_builder = MagicMock()
        svc._context_builder.get_relevant_context.return_value = ""
        with pytest.raises(HTTPException) as exc:
            svc.generate_sql("Find suppliers", "conn-1", "user-1")
        assert exc.value.status_code == 503

    def test_extract_json_from_markdown(self):
        from src.services.ai_sql_service import AISQLService
        text = '```json\n{"sql": "SELECT 1", "explanation": "test"}\n```'
        result = AISQLService._extract_json(text)
        assert result is not None
        assert result["sql"] == "SELECT 1"

    def test_extract_json_raw(self):
        from src.services.ai_sql_service import AISQLService
        text = 'Here is the result: {"sql": "SELECT 1", "explanation": "test"}'
        result = AISQLService._extract_json(text)
        assert result is not None
        assert result["sql"] == "SELECT 1"

    def test_build_schema_context_no_cache(self):
        from src.services.ai_sql_service import AISQLService

        with patch("src.services.ai_sql_service.schema_cache") as mock_cache:
            mock_cache.get_tables.return_value = (None, 0)
            mock_db = MagicMock()
            svc = AISQLService(mock_db)
            ctx = svc._build_schema_context("conn-1")
            assert "No schema metadata" in ctx

    def test_build_schema_context_with_tables(self):
        from src.services.ai_sql_service import AISQLService

        with patch("src.services.ai_sql_service.schema_cache") as mock_cache:
            mock_cache.get_tables.return_value = (
                [
                    {"table_name": "POZ_SUPPLIERS", "module": "AP"},
                    {"table_name": "PER_ALL_PEOPLE_F", "module": "HCM"},
                ],
                100,
            )
            mock_cache.get_columns.return_value = None
            mock_db = MagicMock()
            svc = AISQLService(mock_db)
            ctx = svc._build_schema_context("conn-1")
            assert "POZ_SUPPLIERS" in ctx
            assert "PER_ALL_PEOPLE_F" in ctx


# ═══════════════════════════════════════════════════════════════════════════
# DATABASE CONFIG
# ═══════════════════════════════════════════════════════════════════════════

class TestDatabaseConfig:
    """Tests for dual database configuration."""

    def test_client_data_session_local_exists(self):
        from src.core.database import ClientDataSessionLocal
        assert ClientDataSessionLocal is not None

    def test_get_client_data_db_is_generator(self):
        from src.core.database import get_client_data_db
        import inspect
        assert inspect.isgeneratorfunction(get_client_data_db)

    def test_config_has_client_data_url(self):
        from src.core.config import settings
        assert settings.CLIENT_DATA_DATABASE_URL is not None
        assert "clientdata" in settings.CLIENT_DATA_DATABASE_URL or "5433" in settings.CLIENT_DATA_DATABASE_URL

    def test_config_has_ai_gateway(self):
        from src.core.config import settings
        assert settings.AI_GATEWAY_BASE_URL is not None
        assert "8080" in settings.AI_GATEWAY_BASE_URL
