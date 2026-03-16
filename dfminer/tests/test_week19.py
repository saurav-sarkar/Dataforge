"""
DFMiner — Week 19 Tests
AI SQL Validator + Structured Explain (parse_sql_structure) + Suggest Service +
new API endpoints + schema validation.

Coverage:
- AISQLValidator: DML guard, table existence, column existence, Cartesian product,
  effective-date filter, scoring, blocking
- AISQLService.parse_sql_structure: table extraction, column extraction, joins,
  filters, aggregation, subquery, ROWNUM
- AISuggestService: rule-based, corpus-based, dedup
- API endpoint paths: validate-sql, explain, suggest
- Schemas: ValidateSQLRequest, ValidateSQLResponse, StructuredExplainResponse,
  SuggestQueriesResponse, QuerySuggestion, SQLStructure
"""
import sys
from unittest.mock import MagicMock, patch

import pytest


# ── Helpers ──────────────────────────────────────────────────────────


def _import_all_ai_models():
    """Ensure all AI models are in the SQLAlchemy registry."""
    import src.models.ai_query  # noqa: F401
    import src.models.ai_feedback  # noqa: F401
    import src.models.ai_training_corpus  # noqa: F401
    import src.models.ai_embedding  # noqa: F401


def _ensure_jwt_mock():
    """Mock jwt module if not available locally."""
    if "jwt" not in sys.modules:
        mock_jwt = MagicMock()
        mock_jwt_exc = MagicMock()
        mock_jwt_exc.ExpiredSignatureError = type("ExpiredSignatureError", (Exception,), {})
        mock_jwt_exc.InvalidTokenError = type("InvalidTokenError", (Exception,), {})
        mock_jwt.exceptions = mock_jwt_exc
        mock_jwt.ExpiredSignatureError = mock_jwt_exc.ExpiredSignatureError
        mock_jwt.InvalidTokenError = mock_jwt_exc.InvalidTokenError
        sys.modules["jwt"] = mock_jwt
        sys.modules["jwt.exceptions"] = mock_jwt_exc


_ensure_jwt_mock()
_import_all_ai_models()


# ── AISQLValidator Tests ─────────────────────────────────────────────


class TestValidatorDMLGuard:
    """DML statements should be blocked immediately."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_dml_blocked_score_zero(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator
        from src.services.dml_guard import DMLGuardError

        mock_dml.side_effect = DMLGuardError("DELETE blocked")

        v = AISQLValidator("conn-1")
        result = v.validate("DELETE FROM PO_HEADERS_ALL")

        assert result.valid is False
        assert result.score == 0
        assert result.blocked is True
        assert "Blocked" in result.errors[0]

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_insert_blocked(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator
        from src.services.dml_guard import DMLGuardError

        mock_dml.side_effect = DMLGuardError("INSERT blocked")

        v = AISQLValidator("conn-1")
        result = v.validate("INSERT INTO PO_HEADERS_ALL VALUES (1)")

        assert result.blocked is True
        assert result.score == 0


class TestValidatorTableExistence:
    """Table existence checks against schema cache and Fusion catalog."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_existing_tables_pass(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None  # DML guard passes
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}, {"table_name": "PO_LINES_ALL"}],
            "2024-01-01",
        )
        mock_cache.get_columns.return_value = None  # No column cache
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM PO_HEADERS_ALL")

        assert result.valid is True
        assert "PO_HEADERS_ALL" in result.tables_found
        assert result.score > 0

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_missing_table_deducts_20(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = ([], None)
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM FAKE_TABLE_XYZ")

        assert "FAKE_TABLE_XYZ" in result.tables_missing
        assert result.score <= 80  # At least -20

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_table_found_in_catalog_fallback(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = ([], None)  # Not in cache
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = [{"table_name": "AP_INVOICES_ALL"}]

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM AP_INVOICES_ALL")

        assert "AP_INVOICES_ALL" in result.tables_found
        assert result.tables_missing == []


class TestValidatorColumnExistence:
    """Column existence checks for qualified references."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_existing_column_passes(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}], None
        )
        mock_cache.get_columns.return_value = [{"column_name": "PO_HEADER_ID"}]
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate(
            "SELECT PO_HEADERS_ALL.PO_HEADER_ID FROM PO_HEADERS_ALL"
        )

        assert "PO_HEADERS_ALL.PO_HEADER_ID" in result.columns_found

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_missing_column_deducts_10(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}], None
        )
        mock_cache.get_columns.return_value = [{"column_name": "PO_HEADER_ID"}]
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate(
            "SELECT PO_HEADERS_ALL.NONEXISTENT_COL FROM PO_HEADERS_ALL"
        )

        assert "PO_HEADERS_ALL.NONEXISTENT_COL" in result.columns_missing
        assert result.score <= 90


class TestValidatorCartesianProduct:
    """Cartesian product detection."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_cartesian_product_detected(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}, {"table_name": "AP_INVOICES_ALL"}],
            None,
        )
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM PO_HEADERS_ALL, AP_INVOICES_ALL")

        assert any("Cartesian" in w for w in result.warnings)
        assert result.score <= 85

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_explicit_join_no_cartesian(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}, {"table_name": "PO_LINES_ALL"}],
            None,
        )
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate(
            "SELECT * FROM PO_HEADERS_ALL JOIN PO_LINES_ALL ON PO_HEADERS_ALL.PO_HEADER_ID = PO_LINES_ALL.PO_HEADER_ID"
        )

        assert not any("Cartesian" in w for w in result.warnings)


class TestValidatorEffectiveDate:
    """Effective-date filter check for _F tables."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_f_table_without_date_filter_warns(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PER_ALL_PEOPLE_F"}], None
        )
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM PER_ALL_PEOPLE_F")

        assert any("effective-dated" in w.lower() for w in result.warnings)

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_f_table_with_sysdate_filter_passes(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PER_ALL_PEOPLE_F"}], None
        )
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate(
            "SELECT * FROM PER_ALL_PEOPLE_F WHERE EFFECTIVE_START_DATE <= SYSDATE AND EFFECTIVE_END_DATE >= SYSDATE"
        )

        assert not any("effective-dated" in w.lower() for w in result.warnings)


class TestValidatorScoring:
    """Scoring and blocking threshold tests."""

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_clean_sql_scores_100(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = (
            [{"table_name": "PO_HEADERS_ALL"}], None
        )
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM PO_HEADERS_ALL WHERE ROWNUM <= 100")

        assert result.score == 100
        assert result.valid is True
        assert result.blocked is False

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    def test_no_tables_deducts_30(self, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_dml.return_value = None
        mock_cache.get_tables.return_value = ([], None)
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT 1")  # No FROM clause

        assert result.score == 70

    @patch("src.services.ai_sql_validator.validate_sql")
    @patch("src.services.ai_sql_validator.schema_cache")
    @patch("src.services.ai_sql_validator.get_catalog_tables")
    @patch("src.services.ai_sql_validator.settings")
    def test_blocked_when_below_threshold(self, mock_settings, mock_catalog, mock_cache, mock_dml):
        from src.services.ai_sql_validator import AISQLValidator

        mock_settings.AI_SQL_BLOCK_THRESHOLD = 90  # High threshold
        mock_dml.return_value = None
        mock_cache.get_tables.return_value = ([], None)
        mock_cache.get_columns.return_value = None
        mock_catalog.return_value = []

        v = AISQLValidator("conn-1")
        result = v.validate("SELECT * FROM NONEXISTENT_TABLE")

        # Score is 80 (100 - 20 for missing table), below 90 threshold
        assert result.blocked is True


class TestValidatorToDict:
    """ValidationResult.to_dict() method."""

    def test_to_dict_has_all_fields(self):
        from src.services.ai_sql_validator import ValidationResult

        r = ValidationResult(
            valid=True,
            score=85,
            errors=["err"],
            warnings=["warn"],
            suggestions=["sug"],
            tables_found=["T1"],
            tables_missing=["T2"],
            columns_found=["T1.C1"],
            columns_missing=["T1.C2"],
            blocked=False,
        )
        d = r.to_dict()
        assert d["valid"] is True
        assert d["score"] == 85
        assert "err" in d["errors"]
        assert "warn" in d["warnings"]
        assert "sug" in d["suggestions"]
        assert "T1" in d["tables_found"]
        assert "T2" in d["tables_missing"]
        assert "T1.C1" in d["columns_found"]
        assert "T1.C2" in d["columns_missing"]
        assert d["blocked"] is False


# ── parse_sql_structure Tests ────────────────────────────────────────


class TestParseSQLStructure:
    """Test AISQLService.parse_sql_structure()."""

    def test_simple_select(self):
        from src.services.ai_sql_service import AISQLService

        s = AISQLService.parse_sql_structure(
            "SELECT PO_HEADER_ID, VENDOR_NAME FROM PO_HEADERS_ALL"
        )
        assert "PO_HEADERS_ALL" in s["tables"]
        assert len(s["columns"]) == 2

    def test_join_extraction(self):
        from src.services.ai_sql_service import AISQLService

        sql = (
            "SELECT h.PO_HEADER_ID, l.LINE_NUM "
            "FROM PO_HEADERS_ALL h "
            "JOIN PO_LINES_ALL l ON h.PO_HEADER_ID = l.PO_HEADER_ID"
        )
        s = AISQLService.parse_sql_structure(sql)
        assert "PO_HEADERS_ALL" in s["tables"]
        assert "PO_LINES_ALL" in s["tables"]

    def test_where_filters(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT * FROM PO_HEADERS_ALL WHERE STATUS = 'APPROVED' AND ROWNUM <= 100"
        s = AISQLService.parse_sql_structure(sql)
        assert len(s["filters"]) >= 1

    def test_group_by(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT VENDOR_NAME, COUNT(*) FROM PO_HEADERS_ALL GROUP BY VENDOR_NAME"
        s = AISQLService.parse_sql_structure(sql)
        assert len(s["group_by"]) >= 1
        assert s["has_aggregation"] is True

    def test_order_by(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT * FROM PO_HEADERS_ALL ORDER BY CREATION_DATE DESC"
        s = AISQLService.parse_sql_structure(sql)
        assert len(s["order_by"]) >= 1

    def test_subquery_detected(self):
        from src.services.ai_sql_service import AISQLService

        sql = (
            "SELECT * FROM PO_HEADERS_ALL "
            "WHERE VENDOR_ID IN (SELECT VENDOR_ID FROM AP_SUPPLIERS WHERE STATUS = 'ACTIVE')"
        )
        s = AISQLService.parse_sql_structure(sql)
        assert s["has_subquery"] is True

    def test_rownum_limit(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT * FROM PO_HEADERS_ALL WHERE ROWNUM <= 50"
        s = AISQLService.parse_sql_structure(sql)
        assert s["row_limit"] == 50

    def test_aggregation_functions(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT SUM(AMOUNT), AVG(AMOUNT), COUNT(*) FROM PO_HEADERS_ALL"
        s = AISQLService.parse_sql_structure(sql)
        assert s["has_aggregation"] is True

    def test_no_subquery(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT * FROM PO_HEADERS_ALL WHERE ROWNUM <= 100"
        s = AISQLService.parse_sql_structure(sql)
        assert s["has_subquery"] is False

    def test_select_star_no_columns(self):
        from src.services.ai_sql_service import AISQLService

        sql = "SELECT * FROM PO_HEADERS_ALL"
        s = AISQLService.parse_sql_structure(sql)
        assert s["columns"] == []


# ── AISuggestService Tests ───────────────────────────────────────────


class TestSuggestServiceRuleBased:
    """Rule-based suggestions from related tables."""

    def test_po_headers_returns_related(self):
        from src.services.ai_suggest_service import AISuggestService

        mock_db = MagicMock()
        # No corpus results
        mock_db.query.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        svc = AISuggestService(mock_db)
        suggestions = svc.suggest(
            sql="SELECT * FROM PO_HEADERS_ALL",
            connection_id="conn-1",
            question=None,
            max_suggestions=6,
        )

        # Should have rule-based suggestions for PO_HEADERS_ALL related tables
        titles = [s["title"] for s in suggestions]
        assert any("PO_LINES_ALL" in t for t in titles)

    def test_ap_invoices_returns_related(self):
        from src.services.ai_suggest_service import AISuggestService

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        svc = AISuggestService(mock_db)
        suggestions = svc.suggest(
            sql="SELECT * FROM AP_INVOICES_ALL",
            connection_id="conn-1",
            question=None,
            max_suggestions=6,
        )

        titles = [s["title"] for s in suggestions]
        assert any("AP_INVOICE_LINES_ALL" in t for t in titles)

    def test_unknown_table_returns_empty_rules(self):
        from src.services.ai_suggest_service import AISuggestService

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        svc = AISuggestService(mock_db)
        suggestions = svc.suggest(
            sql="SELECT * FROM CUSTOM_TABLE_XYZ",
            connection_id="conn-1",
            question=None,
            max_suggestions=6,
        )

        # No known related tables, so no rule-based suggestions
        rule_suggestions = [s for s in suggestions if s.get("source") == "rule"]
        assert len(rule_suggestions) == 0


class TestSuggestServiceCorpus:
    """Corpus-based suggestions from training corpus."""

    def test_corpus_match_included(self):
        from src.services.ai_suggest_service import AISuggestService
        from src.models.ai_training_corpus import DFMinerAITrainingCorpus

        mock_doc = MagicMock(spec=DFMinerAITrainingCorpus)
        mock_doc.title = "PO Summary"
        mock_doc.doc_id = "q-123"
        mock_doc.doc_type = "query_pair"
        mock_doc.text = "Question: Show PO summary\nSQL: SELECT * FROM PO_HEADERS_ALL"

        # Build a self-returning chain mock to handle arbitrary .filter() depth
        chain = MagicMock()
        chain.filter.return_value = chain  # .filter() returns self
        chain.limit.return_value.all.return_value = [mock_doc]

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value = chain

        svc = AISuggestService(mock_db)
        suggestions = svc.suggest(
            sql="SELECT * FROM PO_HEADERS_ALL",
            connection_id="conn-1",
            question="show purchase orders",
            max_suggestions=6,
        )

        corpus_suggestions = [s for s in suggestions if s.get("source") == "corpus"]
        assert len(corpus_suggestions) >= 1
        assert corpus_suggestions[0]["title"] == "PO Summary"


class TestSuggestServiceDedup:
    """Deduplication of suggestions."""

    def test_duplicates_removed(self):
        from src.services.ai_suggest_service import AISuggestService

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        svc = AISuggestService(mock_db)

        # PO_HEADERS_ALL has multiple related tables — call suggest
        suggestions = svc.suggest(
            sql="SELECT * FROM PO_HEADERS_ALL",
            connection_id="conn-1",
            question=None,
            max_suggestions=10,
        )

        titles = [s["title"] for s in suggestions]
        # No duplicate titles
        assert len(titles) == len(set(titles))


class TestSuggestServiceMaxLimit:
    """Suggestions respect max_suggestions limit."""

    def test_respects_max(self):
        from src.services.ai_suggest_service import AISuggestService

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        svc = AISuggestService(mock_db)
        suggestions = svc.suggest(
            sql="SELECT * FROM PO_HEADERS_ALL",
            connection_id="conn-1",
            question=None,
            max_suggestions=2,
        )

        assert len(suggestions) <= 2


# ── Schema Tests ─────────────────────────────────────────────────────


class TestWeek19Schemas:
    """Test new Pydantic schemas for validation, explain, suggest."""

    def test_validate_sql_request(self):
        from src.schemas.ai import ValidateSQLRequest

        req = ValidateSQLRequest(sql="SELECT 1", connection_id="conn-1")
        assert req.sql == "SELECT 1"
        assert req.connection_id == "conn-1"

    def test_validate_sql_response(self):
        from src.schemas.ai import ValidateSQLResponse

        resp = ValidateSQLResponse(
            valid=True, score=85, blocked=False,
            errors=[], warnings=["warn"], suggestions=["sug"],
            tables_found=["T1"], tables_missing=[],
            columns_found=[], columns_missing=[],
        )
        assert resp.score == 85
        assert resp.valid is True

    def test_sql_structure(self):
        from src.schemas.ai import SQLStructure

        s = SQLStructure(
            tables=["PO_HEADERS_ALL"],
            columns=["PO_HEADER_ID"],
            joins=[], filters=[], group_by=[], order_by=[],
            has_subquery=False, has_aggregation=True, row_limit=100,
        )
        assert s.tables == ["PO_HEADERS_ALL"]
        assert s.has_aggregation is True
        assert s.row_limit == 100

    def test_structured_explain_response(self):
        from src.schemas.ai import StructuredExplainResponse, SQLStructure

        resp = StructuredExplainResponse(
            structure=SQLStructure(tables=["T1"]),
            explanation="test",
            business_meaning="test meaning",
            tables_referenced=["T1"],
            operations=["JOIN"],
        )
        assert resp.structure.tables == ["T1"]
        assert "JOIN" in resp.operations

    def test_query_suggestion(self):
        from src.schemas.ai import QuerySuggestion

        s = QuerySuggestion(
            title="Explore PO Lines",
            description="Get line items",
            sql="SELECT * FROM PO_LINES_ALL",
            source="rule",
        )
        assert s.title == "Explore PO Lines"
        assert s.source == "rule"

    def test_suggest_queries_response(self):
        from src.schemas.ai import SuggestQueriesResponse, QuerySuggestion

        resp = SuggestQueriesResponse(
            suggestions=[
                QuerySuggestion(title="T1", description="D1"),
                QuerySuggestion(title="T2", description="D2", sql="SELECT 1"),
            ]
        )
        assert len(resp.suggestions) == 2

    def test_suggest_request_optional_question(self):
        from src.schemas.ai import SuggestQueriesRequest

        req = SuggestQueriesRequest(
            sql="SELECT 1 FROM DUAL",
            connection_id="conn-1",
        )
        assert req.question is None

        req2 = SuggestQueriesRequest(
            sql="SELECT 1 FROM DUAL",
            connection_id="conn-1",
            question="Show me invoices",
        )
        assert req2.question == "Show me invoices"


# ── API Endpoint Route Tests ─────────────────────────────────────────


class TestWeek19EndpointRoutes:
    """Verify new endpoint paths are registered on the AI router."""

    def test_validate_sql_route_exists(self):
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/validate-sql" in paths

    def test_explain_route_exists(self):
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/explain" in paths

    def test_suggest_route_exists(self):
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/suggest" in paths

    def test_validate_sql_is_post(self):
        from src.api.endpoints.ai import router

        for route in router.routes:
            if hasattr(route, "path") and route.path == "/ai/validate-sql":
                assert "POST" in route.methods

    def test_explain_is_post(self):
        from src.api.endpoints.ai import router

        for route in router.routes:
            if hasattr(route, "path") and route.path == "/ai/explain":
                assert "POST" in route.methods

    def test_suggest_is_post(self):
        from src.api.endpoints.ai import router

        for route in router.routes:
            if hasattr(route, "path") and route.path == "/ai/suggest":
                assert "POST" in route.methods
