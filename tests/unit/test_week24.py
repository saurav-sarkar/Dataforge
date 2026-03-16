"""
Week 24 — AI Mapping UI Sprint Unit Tests

29 tests across 3 classes:
- TestAIMappingRoutes (14): Route registration, methods, path params
- TestAIMappingSchemas (12): Schema fields match frontend TypeScript interfaces
- TestRouterIntegration (3): ai_mapping in router.py, no prefix collision, path match

Pattern: AST parsing for routes, Pydantic model_fields inspection, no Docker deps.
"""
import ast
import importlib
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
        if isinstance(node, ast.AsyncFunctionDef) or isinstance(node, ast.FunctionDef):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    method = dec.func.attr
                    if method in ("get", "post", "put", "delete", "patch"):
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            routes.append(f"{method.upper()} {dec.args[0].value}")
    return routes


# ═══════════════════════════════════════════════════════════════════════════════
# 1. TestAIMappingRoutes (14 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIMappingRoutes:
    """Test all 12 AI mapping routes are registered with correct methods."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "ai_mapping.py"
        )

    def test_suggest_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggest" in self.routes

    def test_list_suggestions_route_registered(self):
        assert "GET /mappings/{mapping_id}/ai-suggestions" in self.routes

    def test_get_suggestion_route_registered(self):
        assert "GET /mappings/{mapping_id}/ai-suggestions/{suggestion_id}" in self.routes

    def test_accept_suggestion_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggestions/{suggestion_id}/accept" in self.routes

    def test_reject_suggestion_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggestions/{suggestion_id}/reject" in self.routes

    def test_modify_suggestion_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggestions/{suggestion_id}/modify" in self.routes

    def test_bulk_accept_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggestions/bulk-accept" in self.routes

    def test_suggest_all_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-suggest-all" in self.routes

    def test_suggest_all_status_route_registered(self):
        assert "GET /mappings/{mapping_id}/ai-suggest-all/{task_id}/status" in self.routes

    def test_generate_transform_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-generate-transform" in self.routes

    def test_resolve_reference_route_registered(self):
        assert "POST /mappings/{mapping_id}/ai-resolve-reference" in self.routes

    def test_quality_score_route_registered(self):
        assert "GET /mappings/{mapping_id}/quality-score" in self.routes

    def test_total_route_count(self):
        """Exactly 12 routes in ai_mapping.py."""
        assert len(self.routes) == 12

    def test_all_routes_have_mapping_id(self):
        """Every route contains {mapping_id} path param."""
        for route in self.routes:
            assert "{mapping_id}" in route, f"Route missing mapping_id: {route}"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. TestAIMappingSchemas (12 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIMappingSchemas:
    """Verify backend Pydantic schemas match frontend TypeScript interfaces."""

    def test_suggestion_response_has_core_fields(self):
        from schemas.ai_mapping_schemas import MappingAISuggestionResponse

        fields = set(MappingAISuggestionResponse.model_fields.keys())
        expected = {
            "id", "mapping_id", "batch_id", "target_field_name",
            "confidence", "reasoning", "suggestion_source", "status",
            "mapping_type", "suggested_source_field",
        }
        assert expected.issubset(fields)

    def test_suggestion_response_has_lifecycle_fields(self):
        from schemas.ai_mapping_schemas import MappingAISuggestionResponse

        fields = set(MappingAISuggestionResponse.model_fields.keys())
        lifecycle = {
            "accepted_by", "accepted_at", "rejected_by", "rejected_at",
            "rejection_reason", "created_at", "updated_at",
        }
        assert lifecycle.issubset(fields)

    def test_suggest_request_has_optional_fields(self):
        from schemas.ai_mapping_schemas import AIMappingSuggestRequest

        fields = AIMappingSuggestRequest.model_fields
        assert "target_fields" in fields
        assert "model" in fields
        assert "include_low_confidence" in fields

    def test_suggest_response_has_batch_fields(self):
        from schemas.ai_mapping_schemas import AIMappingSuggestResponse

        fields = set(AIMappingSuggestResponse.model_fields.keys())
        assert {"batch_id", "total_suggestions", "suggestions",
                "unmapped_source_fields", "unmapped_target_fields"}.issubset(fields)

    def test_accept_response_fields(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionAcceptResponse

        fields = set(SuggestionAcceptResponse.model_fields.keys())
        assert {"suggestion_id", "status", "field_mapping_id",
                "rule_id", "rule_code", "mapping_completeness"} == fields

    def test_reject_response_fields(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionRejectResponse

        fields = set(SuggestionRejectResponse.model_fields.keys())
        assert {"suggestion_id", "status", "rejected_at"} == fields

    def test_modify_request_fields(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionModifyRequest

        fields = set(SuggestionModifyRequest.model_fields.keys())
        expected = {
            "source_field_name", "mapping_type", "transformation_rule",
            "lookup_config", "constant_value",
        }
        assert expected == fields

    def test_modify_response_has_modifications_applied(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionModifyResponse

        fields = set(SuggestionModifyResponse.model_fields.keys())
        assert "modifications_applied" in fields
        assert "mapping_completeness" in fields

    def test_bulk_accept_request_fields(self):
        from schemas.suggestion_lifecycle_schemas import BulkAcceptRequest

        fields = set(BulkAcceptRequest.model_fields.keys())
        assert {"suggestion_ids", "batch_id", "min_confidence"} == fields

    def test_bulk_suggest_task_response_fields(self):
        from schemas.suggestion_lifecycle_schemas import BulkSuggestTaskResponse

        fields = set(BulkSuggestTaskResponse.model_fields.keys())
        assert {"task_id", "mapping_id", "total_target_fields", "status"} == fields

    def test_quality_score_response_has_dimensions(self):
        from schemas.mapping_quality_schemas import MappingQualityScoreResponse

        fields = set(MappingQualityScoreResponse.model_fields.keys())
        assert {"mapping_id", "overall_score", "grade", "ready_for_approval",
                "dimensions", "total_fields", "mapped_fields"}.issubset(fields)

    def test_quality_dimension_fields(self):
        from schemas.mapping_quality_schemas import QualityDimension

        fields = set(QualityDimension.model_fields.keys())
        expected = {
            "code", "name", "score", "weight",
            "weighted_contribution", "detail", "numerator", "denominator",
        }
        assert expected == fields


# ═══════════════════════════════════════════════════════════════════════════════
# 3. TestRouterIntegration (3 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestRouterIntegration:
    """Verify ai_mapping is wired into the main router correctly."""

    def test_ai_mapping_included_in_router(self):
        """ai_mapping.router is included in api/v1/router.py."""
        router_source = (ROOT / "api" / "v1" / "router.py").read_text(encoding="utf-8")
        assert "ai_mapping.router" in router_source

    def test_no_prefix_collision_with_table_registry(self):
        """AI mapping uses /mappings/{id}/... NOT /oracle-fusion/table-registry/..."""
        routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "ai_mapping.py"
        )
        for route in routes:
            assert "oracle-fusion" not in route
            assert "table-registry" not in route

    def test_ai_mapping_path_prefix_matches_frontend(self):
        """All ai_mapping routes start with /mappings/ matching frontend api client."""
        routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "ai_mapping.py"
        )
        for route in routes:
            path = route.split(" ", 1)[1]
            assert path.startswith("/mappings/"), f"Route doesn't start with /mappings/: {route}"
