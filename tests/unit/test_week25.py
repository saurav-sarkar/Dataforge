"""
Week 25 — Mapping Execution UX, Load Orchestration, Reports, AI Chat Unit Tests

~35 tests across 5 classes:
- TestMappingExecutionRoutes (11): All 11 mapping execution routes registered
- TestLoadOrchestrationRoutes (4): 4 orchestration routes registered
- TestAIChatRoutes (2): Chat stream + status endpoints registered
- TestReportsRoutes (11): All 11 report routes registered
- TestLoadOrchestrationSchemas (7): Schema fields match frontend types

Pattern: AST parsing for routes, Pydantic model_fields inspection, no Docker deps.
"""
import ast
from pathlib import Path

import pytest

# ── Helpers ──────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent.parent


def _parse_decorators(filepath: Path) -> list[str]:
    """Extract route decorator strings from a FastAPI endpoint file via AST."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source)
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    method = dec.func.attr
                    if method in ("get", "post", "put", "delete", "patch"):
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            routes.append(f"{method.upper()} {dec.args[0].value}")
    return routes


def _parse_router_prefix(filepath: Path) -> str:
    """Extract the router prefix from APIRouter(prefix=...) via AST."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "APIRouter":
                for kw in node.keywords:
                    if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                        return kw.value.value
    return ""


# ═══════════════════════════════════════════════════════════════════════════════
# 1. TestMappingExecutionRoutes (11 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingExecutionRoutes:
    """Test all 11 mapping execution routes are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "mapping_execution.py"
        )

    def test_create_execution_route(self):
        assert "POST " in self.routes

    def test_get_execution_route(self):
        assert "GET /{execution_id}" in self.routes

    def test_get_progress_route(self):
        assert "GET /{execution_id}/progress" in self.routes

    def test_list_executions_route(self):
        assert "GET " in self.routes

    def test_cancel_execution_route(self):
        assert "POST /{execution_id}/cancel" in self.routes

    def test_list_records_route(self):
        assert "GET /{execution_id}/records" in self.routes

    def test_list_errors_route(self):
        assert "GET /{execution_id}/errors" in self.routes

    def test_resolve_error_route(self):
        assert "POST /errors/{error_id}/resolve" in self.routes

    def test_preview_route(self):
        assert "POST /preview" in self.routes

    def test_validate_route(self):
        assert "POST /validate" in self.routes

    def test_retry_failed_route(self):
        assert "POST /{execution_id}/retry-failed" in self.routes

    def test_total_route_count(self):
        assert len(self.routes) == 11, f"Expected 11 routes, got {len(self.routes)}: {self.routes}"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. TestLoadOrchestrationRoutes (4 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestLoadOrchestrationRoutes:
    """Test all 4 load orchestration routes are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "load_orchestration.py"
        )
        self.prefix = _parse_router_prefix(
            ROOT / "api" / "v1" / "endpoints" / "load_orchestration.py"
        )

    def test_get_sequence_route(self):
        assert "GET /sequence" in self.routes

    def test_start_orchestration_route(self):
        assert "POST " in self.routes

    def test_get_status_route(self):
        assert "GET /{orchestration_id}/status" in self.routes

    def test_cancel_route(self):
        assert "POST /{orchestration_id}/cancel" in self.routes

    def test_prefix(self):
        assert self.prefix == "/load-orchestrations"


# ═══════════════════════════════════════════════════════════════════════════════
# 3. TestAIChatRoutes (2 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIChatRoutes:
    """Test AI chat endpoints are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "ai_chat.py"
        )
        self.prefix = _parse_router_prefix(
            ROOT / "api" / "v1" / "endpoints" / "ai_chat.py"
        )

    def test_status_route(self):
        assert "GET /status" in self.routes

    def test_stream_route(self):
        assert "POST /chat/stream" in self.routes

    def test_prefix(self):
        assert self.prefix == "/ai"

    def test_sse_media_type(self):
        """Verify the stream endpoint returns SSE media type."""
        source = (ROOT / "api" / "v1" / "endpoints" / "ai_chat.py").read_text(encoding="utf-8")
        assert "text/event-stream" in source


# ═══════════════════════════════════════════════════════════════════════════════
# 4. TestReportsRoutes (11 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestReportsRoutes:
    """Test all 11 reports routes are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "reports.py"
        )

    def test_load_statistics_route(self):
        assert "GET /load-statistics" in self.routes

    def test_quality_metrics_route(self):
        assert "GET /quality-metrics" in self.routes

    def test_performance_analytics_route(self):
        assert "GET /performance-analytics" in self.routes

    def test_trends_route(self):
        assert "POST /trends" in self.routes

    def test_dashboard_route(self):
        assert "GET /dashboard" in self.routes

    def test_load_history_route(self):
        assert "GET /load-history" in self.routes

    def test_export_loads_route(self):
        assert "POST /export/loads" in self.routes

    def test_export_quality_route(self):
        assert "POST /export/quality" in self.routes

    def test_export_discrepancies_route(self):
        assert "POST /export/discrepancies" in self.routes

    def test_export_signoffs_route(self):
        assert "POST /export/sign-offs" in self.routes

    def test_generate_route(self):
        assert "POST /generate" in self.routes

    def test_total_route_count(self):
        assert len(self.routes) == 11, f"Expected 11 routes, got {len(self.routes)}: {self.routes}"


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TestLoadOrchestrationSchemas (7 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestLoadOrchestrationSchemas:
    """Test that load orchestration schema fields match frontend TypeScript types."""

    @pytest.fixture(autouse=True)
    def setup(self):
        from schemas.load_orchestration_schemas import (
            LoadSequenceEntityResponse,
            StartOrchestrationRequest,
            OrchestrationStatusResponse,
            OrchestrationResponse,
        )
        self.LoadSequenceEntityResponse = LoadSequenceEntityResponse
        self.StartOrchestrationRequest = StartOrchestrationRequest
        self.OrchestrationStatusResponse = OrchestrationStatusResponse
        self.OrchestrationResponse = OrchestrationResponse

    def test_sequence_entity_has_endpoint_fields(self):
        fields = self.LoadSequenceEntityResponse.model_fields
        assert "endpoint_id" in fields
        assert "endpoint_name" in fields
        assert "load_sequence" in fields

    def test_sequence_entity_has_dependency_fields(self):
        fields = self.LoadSequenceEntityResponse.model_fields
        assert "depends_on_endpoint_id" in fields
        assert "dependency_type" in fields

    def test_sequence_entity_has_approval_fields(self):
        fields = self.LoadSequenceEntityResponse.model_fields
        assert "mapping_approved" in fields
        assert "sign_off_status" in fields

    def test_sequence_entity_has_record_counts(self):
        fields = self.LoadSequenceEntityResponse.model_fields
        assert "pending_records" in fields
        assert "total_records" in fields

    def test_start_request_has_required_fields(self):
        fields = self.StartOrchestrationRequest.model_fields
        assert "project_id" in fields
        assert "execution_mode" in fields
        assert "batch_size" in fields
        assert "dry_run" in fields
        assert "skip_approval_check" in fields

    def test_status_response_has_progress_fields(self):
        fields = self.OrchestrationStatusResponse.model_fields
        assert "orchestration_id" in fields
        assert "status" in fields
        assert "total_entities" in fields
        assert "completed_entities" in fields
        assert "entity_statuses" in fields

    def test_orchestration_response_has_sequence(self):
        fields = self.OrchestrationResponse.model_fields
        assert "orchestration_id" in fields
        assert "sequence" in fields
        assert "total_entities" in fields


# ═══════════════════════════════════════════════════════════════════════════════
# 6. TestRouterIntegration (2 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestRouterIntegration:
    """Test that Week 25 routers are included in api/v1/router.py."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.router_source = (ROOT / "api" / "v1" / "router.py").read_text(encoding="utf-8")

    def test_ai_chat_router_included(self):
        assert "ai_chat" in self.router_source
        assert 'tags=["AI Chat"]' in self.router_source

    def test_load_orchestration_router_included(self):
        assert "load_orchestration" in self.router_source
        assert 'tags=["Load Orchestration"]' in self.router_source
