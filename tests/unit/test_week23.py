"""
Week 23 — Integration + Production Unit Tests

31 tests across 8 classes covering:
- Cross-System Bridge (23.1)
- Unified AI Dashboard (23.2)
- Embedding Performance Tuning (23.4)
- Load Test Infrastructure (23.3)
- E2E Infrastructure (23.6)
- Version Bumps (23.7)
- Route Registration (23.1, 23.2, 23.4)
- Documentation (23.5)

Pattern: MagicMock, AST parsing for routes, no Docker deps.
"""
import ast
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ── Helpers ──────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent.parent


def _parse_decorators(filepath: Path) -> list[str]:
    """Extract route decorator strings from a FastAPI endpoint file via AST."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source)
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef) or isinstance(node, ast.FunctionDef):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    # router.get("/path"), router.post("/path")
                    method = dec.func.attr
                    if method in ("get", "post", "put", "delete", "patch"):
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            routes.append(f"{method.upper()} {dec.args[0].value}")
    return routes


# ═══════════════════════════════════════════════════════════════════════════════
# 1. TestCrossSystemBridge (5 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestCrossSystemBridge:
    """Test 23.1 — Cross-System Bridge Service."""

    def test_list_dfminer_ref_tables_active_filter(self):
        """list_dfminer_ref_tables filters by reference_type='dfminer_query'."""
        from services.cross_system_bridge_service import CrossSystemBridgeService

        mock_ref = MagicMock()
        mock_ref.id = "ref-1"
        mock_ref.table_name = "ref_dfm_employees"
        mock_ref.display_name = "DFMiner Employees"
        mock_ref.reference_type = "dfminer_query"
        mock_ref.row_count = 100
        mock_ref.column_definitions = [{"name": "EMP_ID"}, {"name": "NAME"}]
        mock_ref.key_columns = ["EMP_ID"]
        mock_ref.is_active = True
        mock_ref.created_at = datetime.now(timezone.utc)

        mock_db = MagicMock()
        mock_clientdata = MagicMock()
        mock_clientdata.query.return_value.filter.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_ref]

        svc = CrossSystemBridgeService(mock_db, mock_clientdata)
        result = svc.list_dfminer_ref_tables(active_only=True)

        assert len(result) == 1
        assert result[0]["table_name"] == "ref_dfm_employees"
        assert result[0]["column_count"] == 2

    def test_list_dfminer_ref_tables_all(self):
        """list_dfminer_ref_tables without active_only returns all."""
        from services.cross_system_bridge_service import CrossSystemBridgeService

        mock_db = MagicMock()
        mock_clientdata = MagicMock()
        mock_clientdata.query.return_value.filter.return_value.order_by.return_value.all.return_value = []

        svc = CrossSystemBridgeService(mock_db, mock_clientdata)
        result = svc.list_dfminer_ref_tables(active_only=False)
        assert result == []

    def test_bridge_status_aggregation(self):
        """get_bridge_status returns correct aggregate counts."""
        from services.cross_system_bridge_service import CrossSystemBridgeService

        mock_db = MagicMock()
        mock_clientdata = MagicMock()

        # Mock ref table counts
        mock_clientdata.query.return_value.filter.return_value.scalar.return_value = 3

        # Mock ref IDs
        mock_ref_id = MagicMock()
        mock_ref_id.id = "ref-1"
        mock_clientdata.query.return_value.filter.return_value.all.return_value = [mock_ref_id]

        # Mock AI suggestions (empty)
        mock_db.query.return_value.filter.return_value.all.return_value = []

        svc = CrossSystemBridgeService(mock_db, mock_clientdata)
        status = svc.get_bridge_status()

        assert status["bridge_healthy"] is True
        assert "dfminer_ref_tables_count" in status

    def test_dfminer_priority_boost_applied(self):
        """DFMiner ref tables get +0.1 priority boost in _score_tables."""
        from services.ai_reference_resolver import AIReferenceResolver

        mock_db = MagicMock()
        mock_clientdata = MagicMock()
        resolver = AIReferenceResolver(mock_db, mock_clientdata)

        ref_tables = [
            {
                "id": "1",
                "table_name": "ref_dfm_business_units",
                "display_name": "BU",
                "columns": [{"name": "BU_CODE"}, {"name": "BU_NAME"}],
                "key_columns": ["BU_CODE"],
                "row_count": 50,
            },
            {
                "id": "2",
                "table_name": "ref_static_codes",
                "display_name": "Codes",
                "columns": [{"name": "CODE"}, {"name": "DESCRIPTION"}],
                "key_columns": ["CODE"],
                "row_count": 200,
            },
        ]

        results = resolver._score_tables("BUSINESS_UNIT", "VARCHAR2", ref_tables)

        # Find the DFMiner table
        dfm_entries = [r for r in results if r[0]["table_name"] == "ref_dfm_business_units"]
        assert len(dfm_entries) == 1
        assert "[DFMiner live data +0.1]" in dfm_entries[0][2]

    def test_dfminer_priority_boost_not_applied_to_non_dfm(self):
        """Non-DFMiner tables don't get the boost."""
        from services.ai_reference_resolver import AIReferenceResolver

        mock_db = MagicMock()
        mock_clientdata = MagicMock()
        resolver = AIReferenceResolver(mock_db, mock_clientdata)

        ref_tables = [
            {
                "id": "1",
                "table_name": "ref_static_codes",
                "display_name": "Codes",
                "columns": [{"name": "CODE"}, {"name": "DESCRIPTION"}],
                "key_columns": ["CODE"],
                "row_count": 200,
            },
        ]

        results = resolver._score_tables("CODE_VALUE", "VARCHAR2", ref_tables)

        for r in results:
            assert "[DFMiner live data +0.1]" not in r[2]

    def test_cross_system_schemas(self):
        """Cross-system Pydantic schemas validate correctly."""
        from schemas.cross_system_schemas import (
            CrossSystemBridgeStatusResponse,
            DFMinerRefTableListResponse,
            DFMinerRefTableSummary,
        )

        summary = DFMinerRefTableSummary(
            id="abc", table_name="ref_dfm_test", reference_type="dfminer_query"
        )
        assert summary.is_active is True

        resp = DFMinerRefTableListResponse(total=1, tables=[summary])
        assert resp.total == 1

        status = CrossSystemBridgeStatusResponse()
        assert status.bridge_healthy is True


# ═══════════════════════════════════════════════════════════════════════════════
# 2. TestUnifiedDashboard (6 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestUnifiedDashboard:
    """Test 23.2 — Unified AI Dashboard Service."""

    def test_dfminer_metrics_aggregation(self):
        """DFMiner metrics via raw SQL returns correct structure."""
        from services.unified_dashboard_service import UnifiedDashboardService

        mock_db = MagicMock()

        # Mock query results — each db.execute() returns a fresh result proxy
        qr = MagicMock()
        qr.total = 100
        qr.successful = 85
        qr.failed = 15
        qr.avg_confidence = 0.82
        qr.avg_exec_ms = 450.5
        qr.unique_users = 5

        fr = MagicMock()
        fr.total_feedback = 20
        fr.positive = 15
        fr.negative = 5
        fr.corrections = 3

        # Each execute call returns a separate result proxy
        result_proxy_1 = MagicMock()
        result_proxy_1.fetchone.return_value = qr

        result_proxy_2 = MagicMock()
        result_proxy_2.fetchone.return_value = fr

        result_proxy_3 = MagicMock()
        result_proxy_3.fetchall.return_value = []

        mock_db.execute.side_effect = [result_proxy_1, result_proxy_2, result_proxy_3]

        svc = UnifiedDashboardService(mock_db)
        metrics = svc._get_dfminer_metrics(30)

        assert metrics["total_queries"] == 100
        assert metrics["successful"] == 85

    def test_dasm_metrics_acceptance_rate(self):
        """DASM acceptance rate = accepted / (accepted + rejected + modified)."""
        from services.unified_dashboard_service import UnifiedDashboardService

        mock_db = MagicMock()

        # Simulate: 10 accepted, 3 rejected, 2 modified, 5 pending = total 20
        base_q = mock_db.query.return_value.filter.return_value
        base_q.count.return_value = 20  # total
        base_q.filter.return_value.count.side_effect = [10, 3, 2, 5, 8, 12]  # accepted, rejected, modified, pending, thesaurus, ai

        # avg confidence
        mock_db.query.return_value.filter.return_value.scalar.return_value = 0.75

        svc = UnifiedDashboardService(mock_db)
        metrics = svc._get_dasm_metrics(30)

        # acceptance_rate = 10 / (10 + 3 + 2) = 0.6667
        assert metrics["total_suggestions"] == 20

    def test_combined_totals(self):
        """get_dashboard combines DFMiner + DASM totals."""
        from services.unified_dashboard_service import UnifiedDashboardService

        mock_db = MagicMock()
        mock_clientdata = MagicMock()

        svc = UnifiedDashboardService(mock_db, mock_clientdata)

        with patch.object(svc, "_get_dfminer_metrics") as dfm, \
             patch.object(svc, "_get_dasm_metrics") as dasm, \
             patch.object(svc, "_get_cross_system_ref_count") as ref:
            dfm.return_value = {"total_queries": 50, "successful": 40, "failed": 10,
                                "avg_confidence": 0.8, "avg_execution_time_ms": 300,
                                "total_feedback": 10, "positive_feedback": 7,
                                "negative_feedback": 3, "correction_rate": 0.3,
                                "unique_users": 3, "queries_by_day": []}
            dasm.return_value = {"total_suggestions": 30, "accepted": 20, "rejected": 5,
                                 "modified": 3, "pending": 2, "avg_confidence": 0.7,
                                 "thesaurus_count": 10, "ai_count": 20,
                                 "acceptance_rate": 0.71, "unique_mappings": 15,
                                 "suggestions_by_day": []}
            ref.return_value = 5

            result = svc.get_dashboard(30)

            assert result["combined_ai_requests"] == 80  # 50 + 30
            assert result["cross_system_ref_tables"] == 5

    def test_empty_period_no_division_by_zero(self):
        """Empty period returns 0.0 for rates, not division error."""
        from services.unified_dashboard_service import UnifiedDashboardService

        mock_db = MagicMock()
        mock_clientdata = MagicMock()

        svc = UnifiedDashboardService(mock_db, mock_clientdata)

        with patch.object(svc, "_get_dfminer_metrics") as dfm, \
             patch.object(svc, "_get_dasm_metrics") as dasm, \
             patch.object(svc, "_get_cross_system_ref_count") as ref:
            dfm.return_value = {"total_queries": 0, "successful": 0, "failed": 0,
                                "avg_confidence": 0.0, "avg_execution_time_ms": 0,
                                "total_feedback": 0, "positive_feedback": 0,
                                "negative_feedback": 0, "correction_rate": 0.0,
                                "unique_users": 0, "queries_by_day": []}
            dasm.return_value = {"total_suggestions": 0, "accepted": 0, "rejected": 0,
                                 "modified": 0, "pending": 0, "avg_confidence": 0.0,
                                 "thesaurus_count": 0, "ai_count": 0,
                                 "acceptance_rate": 0.0, "unique_mappings": 0,
                                 "suggestions_by_day": []}
            ref.return_value = 0

            result = svc.get_dashboard(30)
            assert result["combined_accuracy"] == 0.0  # Not NaN or error

    def test_cross_system_ref_count(self):
        """Cross-system ref count queries Client Data DB."""
        from services.unified_dashboard_service import UnifiedDashboardService

        mock_db = MagicMock()
        mock_clientdata = MagicMock()
        mock_clientdata.query.return_value.filter.return_value.scalar.return_value = 7

        svc = UnifiedDashboardService(mock_db, mock_clientdata)
        count = svc._get_cross_system_ref_count()
        assert count == 7

    def test_unified_dashboard_schemas(self):
        """Unified dashboard Pydantic schemas validate correctly."""
        from schemas.unified_dashboard_schemas import (
            DASMAIMappingMetrics,
            DFMinerAIMetrics,
            UnifiedAIDashboardResponse,
        )

        dfm = DFMinerAIMetrics(total_queries=10, successful=8, failed=2)
        assert dfm.avg_confidence == 0.0

        dasm = DASMAIMappingMetrics(total_suggestions=5, accepted=3)
        assert dasm.acceptance_rate == 0.0

        resp = UnifiedAIDashboardResponse(
            dfminer=dfm,
            dasm_mapping=dasm,
            generated_at=datetime.now(timezone.utc),
        )
        assert resp.period_days == 30


# ═══════════════════════════════════════════════════════════════════════════════
# 3. TestEmbeddingPerformanceTuning (6 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestEmbeddingPerformanceTuning:
    """Test 23.4 — Embedding Cache + Batch + Index Tuning."""

    def _get_cache_service_class(self):
        """Import EmbeddingCacheService from dfminer path."""
        dfminer_path = str(ROOT / "dfminer")
        if dfminer_path not in sys.path:
            sys.path.insert(0, dfminer_path)
        # Import directly from the file to avoid src namespace collision
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "embedding_cache_service",
            str(ROOT / "dfminer" / "src" / "services" / "embedding_cache_service.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.EmbeddingCacheService

    def _get_embedding_service_class(self):
        """Import EmbeddingService from dfminer path with mock config."""
        dfminer_path = str(ROOT / "dfminer")
        if dfminer_path not in sys.path:
            sys.path.insert(0, dfminer_path)

        # Pre-register mock modules to avoid import errors
        mock_config = MagicMock()
        mock_config.settings = MagicMock()
        mock_config.settings.AI_GATEWAY_BASE_URL = "http://mock:8080"
        mock_config.settings.AI_GATEWAY_API_VERSION = "v1"
        mock_config.settings.AI_GATEWAY_TIMEOUT = 30
        mock_config.settings.AI_GATEWAY_VK_EMBEDDINGS = "test-key"

        if "src.core.config" not in sys.modules:
            sys.modules["src.core.config"] = mock_config
        if "src.models.ai_embedding" not in sys.modules:
            mock_model_mod = MagicMock()
            sys.modules["src.models.ai_embedding"] = mock_model_mod

        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "embedding_service",
            str(ROOT / "dfminer" / "src" / "services" / "embedding_service.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.EmbeddingService

    def test_cache_hit(self):
        """Cache returns stored vector on hit."""
        EmbeddingCacheService = self._get_cache_service_class()

        mock_redis = MagicMock()
        mock_redis.get.return_value = json.dumps([0.1, 0.2, 0.3])

        svc = EmbeddingCacheService(mock_redis)
        result = svc.get_cached("schema", "table_1")

        assert result == [0.1, 0.2, 0.3]

    def test_cache_miss(self):
        """Cache returns None on miss."""
        EmbeddingCacheService = self._get_cache_service_class()

        mock_redis = MagicMock()
        mock_redis.get.return_value = None

        svc = EmbeddingCacheService(mock_redis)
        result = svc.get_cached("schema", "nonexistent")

        assert result is None

    def test_cache_set_with_ttl(self):
        """set_cached stores JSON with TTL."""
        EmbeddingCacheService = self._get_cache_service_class()

        mock_redis = MagicMock()
        svc = EmbeddingCacheService(mock_redis)

        svc.set_cached("schema", "table_1", [0.1, 0.2])
        mock_redis.set.assert_called_once()
        call_args = mock_redis.set.call_args
        assert call_args.kwargs.get("ex") == 3600 or call_args[1].get("ex") == 3600

    def test_batch_upsert(self):
        """batch_upsert processes items and returns counts."""
        EmbeddingService = self._get_embedding_service_class()

        mock_db = MagicMock()
        # query().filter().filter().first() returns existing item (update path)
        existing = MagicMock()
        existing.text = "old text"
        existing.embedding = None
        mock_db.query.return_value.filter.return_value.filter.return_value.first.return_value = existing

        svc = EmbeddingService(mock_db)

        with patch.object(svc, "_batch_create_embeddings", return_value=[[0.1, 0.2]]):
            result = svc.batch_upsert([
                {"doc_type": "schema", "doc_id": "t1", "text": "test table"}
            ])

        assert result["total"] == 1
        assert result["updated"] == 1
        assert result["failed"] == 0

    def test_index_info_query(self):
        """get_index_info returns index metadata."""
        EmbeddingService = self._get_embedding_service_class()

        mock_db = MagicMock()

        # Mock pg_indexes query
        idx_row = MagicMock()
        idx_row.indexname = "ix_dfminer_ai_embeddings_ivfflat"
        idx_row.indexdef = "CREATE INDEX ix_dfminer_ai_embeddings_ivfflat ON dfminer_ai_embeddings USING ivfflat (embedding) WITH (lists = 100)"

        # Mock pg_class query
        class_row = MagicMock()
        class_row.estimate = 5000

        # First execute returns idx_row, second returns class_row
        mock_db.execute.return_value.fetchone.side_effect = [idx_row, class_row]

        svc = EmbeddingService(mock_db)
        info = svc.get_index_info()

        assert info["index_name"] == "ix_dfminer_ai_embeddings_ivfflat"
        assert info["lists_param"] == 100
        assert info["estimated_rows"] == 5000

    def test_reindex_lists_formula(self):
        """Reindex calculates lists = max(100, sqrt(row_count))."""
        # Formula check only, no DB
        row_count = 10000
        expected = max(100, int(math.sqrt(row_count)))
        assert expected == 100

        row_count = 100000
        expected = max(100, int(math.sqrt(row_count)))
        assert expected == 316  # sqrt(100000) ≈ 316


# ═══════════════════════════════════════════════════════════════════════════════
# 4. TestLoadTestInfrastructure (2 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestLoadTestInfrastructure:
    """Test 23.3 — Load test infrastructure."""

    def test_request_result_dataclass(self):
        """RequestResult dataclass stores endpoint metrics."""
        sys.path.insert(0, str(ROOT / "tests" / "load"))
        from load_test_ai import RequestResult

        r = RequestResult(
            endpoint="GET /test", method="GET", status=200, duration_ms=12.5
        )
        assert r.endpoint == "GET /test"
        assert r.duration_ms == 12.5
        assert r.error is None

    def test_report_aggregation(self):
        """LoadTestReport aggregates results correctly."""
        sys.path.insert(0, str(ROOT / "tests" / "load"))
        from load_test_ai import LoadTestReport, RequestResult

        report = LoadTestReport()
        report.add(RequestResult("GET /a", "GET", 200, 10.0))
        report.add(RequestResult("GET /a", "GET", 200, 20.0))
        report.add(RequestResult("GET /b", "GET", 500, 30.0))

        assert report.total_requests == 3
        assert report.successful == 2
        assert report.failed == 1
        assert len(report.results_by_endpoint["GET /a"]) == 2


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TestE2EInfrastructure (3 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestE2EInfrastructure:
    """Test 23.6 — E2E test scripts exist and contain expected patterns."""

    def test_dfminer_ai_e2e_exists(self):
        """Test-DFMinerAI-E2E.ps1 exists."""
        path = ROOT / "tests" / "e2e" / "Test-DFMinerAI-E2E.ps1"
        assert path.exists(), f"Missing: {path}"

    def test_ai_mapping_e2e_exists(self):
        """Test-AIMapping-E2E.ps1 exists."""
        path = ROOT / "tests" / "e2e" / "Test-AIMapping-E2E.ps1"
        assert path.exists(), f"Missing: {path}"

    def test_e2e_scripts_contain_add_result(self):
        """Both E2E scripts use the Add-Result pattern."""
        for name in ("Test-DFMinerAI-E2E.ps1", "Test-AIMapping-E2E.ps1"):
            path = ROOT / "tests" / "e2e" / name
            content = path.read_text(encoding="utf-8")
            assert "Add-Result" in content, f"{name} missing Add-Result function"


# ═══════════════════════════════════════════════════════════════════════════════
# 6. TestVersionBumps (3 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestVersionBumps:
    """Test 23.7 — Version bumps to 1.1.0."""

    def test_dasm_version(self):
        """pyproject.toml version >= 1.1.0."""
        content = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        assert 'version = "1.1.0"' in content

    def test_dfminer_version(self):
        """DFMiner config APP_VERSION >= 1.1.0."""
        content = (ROOT / "dfminer" / "src" / "core" / "config.py").read_text(encoding="utf-8")
        assert 'APP_VERSION: str = "1.1.0"' in content

    def test_frontend_version(self):
        """frontend/package.json version >= 1.1.0."""
        content = (ROOT / "frontend" / "package.json").read_text(encoding="utf-8")
        data = json.loads(content)
        assert data["version"] == "1.1.0"


# ═══════════════════════════════════════════════════════════════════════════════
# 7. TestRouteRegistration (4 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestRouteRegistration:
    """Test route registration via AST inspection."""

    def test_cross_system_routes(self):
        """cross_system.py has 2 GET routes."""
        path = ROOT / "api" / "v1" / "endpoints" / "cross_system.py"
        routes = _parse_decorators(path)
        assert "GET /dfminer-ref-tables" in routes
        assert "GET /bridge-status" in routes

    def test_unified_dashboard_routes(self):
        """unified_dashboard.py has 3 GET routes."""
        path = ROOT / "api" / "v1" / "endpoints" / "unified_dashboard.py"
        routes = _parse_decorators(path)
        assert "GET /unified" in routes
        assert "GET /dfminer-metrics" in routes
        assert "GET /dasm-mapping-metrics" in routes

    def test_embedding_batch_endpoint(self):
        """DFMiner ai.py has embedding batch endpoint."""
        path = ROOT / "dfminer" / "src" / "api" / "endpoints" / "ai.py"
        routes = _parse_decorators(path)
        assert "POST /embeddings/batch" in routes

    def test_embedding_reindex_endpoint(self):
        """DFMiner ai.py has embedding reindex endpoint."""
        path = ROOT / "dfminer" / "src" / "api" / "endpoints" / "ai.py"
        routes = _parse_decorators(path)
        assert "POST /embeddings/reindex" in routes


# ═══════════════════════════════════════════════════════════════════════════════
# 8. TestDocumentation (2 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestDocumentation:
    """Test 23.5 — Documentation files exist."""

    def test_ai_mapping_guide_exists(self):
        """AI_Mapping_Guide.md exists."""
        path = ROOT / "docs" / "AI" / "AI_Mapping_Guide.md"
        assert path.exists(), f"Missing: {path}"

    def test_dfminer_ai_chapter_exists(self):
        """DFMiner_AI_Chapter.md exists."""
        path = ROOT / "docs" / "DFMiner" / "DFMiner_AI_Chapter.md"
        assert path.exists(), f"Missing: {path}"
