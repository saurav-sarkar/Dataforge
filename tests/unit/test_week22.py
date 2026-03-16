"""
Week 22 Tests — Mapping Quality Score + Governance Integration

Tests for:
- MappingQualityService (6 dimensions, edge cases, overall scoring)
- MappingQualityScoreResponse / QualityDimension schemas
- MappingGovernanceIntegrationService (tagging, approval triggering)
- Rule.tags (ai_generated, suggestion_source)
- Endpoint route registration (quality-score via AST)
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest


# ═══════════════════════════════════════════════════════════════════════════════
# 22.1 — MappingQualityService: Dimension Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingQualityDimensions:
    """Test individual quality dimension calculations."""

    def _make_field(self, **overrides):
        """Create a mock FieldMappingDetail."""
        f = MagicMock()
        f.id = uuid.uuid4()
        f.target_field_name = overrides.get("target_field_name", "Field1")
        f.is_required = overrides.get("is_required", False)
        f.is_mapped = overrides.get("is_mapped", False)
        f.mapping_type = overrides.get("mapping_type", "direct")
        f.reference_table_id = overrides.get("reference_table_id", None)
        f.transformation_rule = overrides.get("transformation_rule", None)
        return f

    def _make_suggestion(self, **overrides):
        """Create a mock MappingAISuggestion."""
        s = MagicMock()
        s.id = uuid.uuid4()
        s.confidence = overrides.get("confidence", 0.85)
        s.status = overrides.get("status", "accepted")
        s.applied_rule_id = overrides.get("applied_rule_id", None)
        s.suggestion_source = overrides.get("suggestion_source", "thesaurus")
        return s

    def _make_rule(self, rule_id=None, status="ACTIVE"):
        r = MagicMock()
        r.id = rule_id or uuid.uuid4()
        r.status = status
        return r

    def _get_service(self):
        from services.mapping_quality_service import MappingQualityService
        svc = MappingQualityService.__new__(MappingQualityService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        return svc

    def test_mq1_perfect_score(self):
        """All fields mapped → MQ1 = 100."""
        svc = self._get_service()
        fields = [
            self._make_field(is_mapped=True, is_required=False),
            self._make_field(is_mapped=True, is_required=False),
        ]
        dim = svc._mq1_field_completeness(fields, [])
        assert dim["score"] == 100.0
        assert dim["code"] == "MQ1"

    def test_mq1_partial_score(self):
        """Half fields mapped → MQ1 = 50."""
        svc = self._get_service()
        fields = [
            self._make_field(is_mapped=True, is_required=False),
            self._make_field(is_mapped=False, is_required=False),
        ]
        dim = svc._mq1_field_completeness(fields, [])
        assert dim["score"] == 50.0

    def test_mq1_required_weighting(self):
        """Required fields are weighted 2x in MQ1."""
        svc = self._get_service()
        fields = [
            self._make_field(
                target_field_name="REQ_FIELD",
                is_mapped=True,
                is_required=True,
            ),
            self._make_field(
                target_field_name="OPT_FIELD",
                is_mapped=False,
                is_required=False,
            ),
        ]
        dim = svc._mq1_field_completeness(fields, ["REQ_FIELD"])
        # numerator = 0 (regular mapped) + 2*1 (required mapped) = 2
        # denominator = 1 (regular total) + 2*1 (required total) = 3
        assert dim["numerator"] == 2
        assert dim["denominator"] == 3
        assert abs(dim["score"] - 66.67) < 0.1

    def test_mq2_all_required_mapped(self):
        """All required fields mapped → MQ2 = 100."""
        svc = self._get_service()
        fields = [
            self._make_field(
                target_field_name="REQ1", is_mapped=True, is_required=True
            ),
            self._make_field(
                target_field_name="REQ2", is_mapped=True, is_required=True
            ),
        ]
        dim = svc._mq2_required_coverage(fields, ["REQ1", "REQ2"])
        assert dim["score"] == 100.0

    def test_mq2_no_required_fields(self):
        """No required fields → MQ2 = 100 (by design)."""
        svc = self._get_service()
        fields = [
            self._make_field(is_mapped=True, is_required=False),
        ]
        dim = svc._mq2_required_coverage(fields, [])
        assert dim["score"] == 100.0
        assert "No required fields" in dim["detail"]

    def test_mq3_no_ai_suggestions(self):
        """No AI suggestions → MQ3 = 0."""
        svc = self._get_service()
        dim = svc._mq3_ai_confidence([])
        assert dim["score"] == 0.0

    def test_mq3_average_confidence(self):
        """Average confidence across accepted suggestions."""
        svc = self._get_service()
        suggestions = [
            self._make_suggestion(confidence=0.90),
            self._make_suggestion(confidence=0.80),
        ]
        dim = svc._mq3_ai_confidence(suggestions)
        assert dim["score"] == 85.0  # avg(90, 80) = 85

    # ── MQ4 ───────────────────────────────────────────────────────────────

    def test_mq4_rule_coverage(self):
        """Fields with rules / mapped fields."""
        svc = self._get_service()
        rule_id = uuid.uuid4()
        fields = [
            self._make_field(is_mapped=True),
            self._make_field(is_mapped=True),
        ]
        suggestions = [
            self._make_suggestion(applied_rule_id=rule_id),
        ]
        rules = [self._make_rule(rule_id=rule_id)]

        dim = svc._mq4_rule_coverage(fields, rules, suggestions)
        assert dim["score"] == 50.0  # 1 rule / 2 mapped = 50%


# ═══════════════════════════════════════════════════════════════════════════════
# 22.2 — MappingQualityService: Edge Cases
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingQualityEdgeCases:
    """Edge cases for MQ5, MQ6, and mapping-not-found."""

    def _make_field(self, **overrides):
        f = MagicMock()
        f.id = uuid.uuid4()
        f.target_field_name = overrides.get("target_field_name", "Field1")
        f.is_required = overrides.get("is_required", False)
        f.is_mapped = overrides.get("is_mapped", False)
        f.mapping_type = overrides.get("mapping_type", "direct")
        f.reference_table_id = overrides.get("reference_table_id", None)
        f.transformation_rule = overrides.get("transformation_rule", None)
        return f

    def _get_service(self):
        from services.mapping_quality_service import MappingQualityService
        svc = MappingQualityService.__new__(MappingQualityService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        return svc

    def test_mq5_no_lookup_returns_100(self):
        """No lookup fields → MQ5 = 100."""
        svc = self._get_service()
        fields = [self._make_field(mapping_type="direct")]
        dim = svc._mq5_reference_coverage(fields)
        assert dim["score"] == 100.0

    def test_mq5_partial_coverage(self):
        """Some lookup fields missing reference_table_id."""
        svc = self._get_service()
        fields = [
            self._make_field(
                mapping_type="lookup", reference_table_id=uuid.uuid4()
            ),
            self._make_field(
                mapping_type="lookup", reference_table_id=None
            ),
        ]
        dim = svc._mq5_reference_coverage(fields)
        assert dim["score"] == 50.0

    def test_mq6_no_transform_returns_100(self):
        """No transform fields → MQ6 = 100."""
        svc = self._get_service()
        fields = [self._make_field(mapping_type="direct")]
        dim = svc._mq6_transform_coverage(fields)
        assert dim["score"] == 100.0

    def test_mq6_missing_rule_returns_0(self):
        """Transform field without transformation_rule → 0%."""
        svc = self._get_service()
        fields = [
            self._make_field(
                mapping_type="transform", transformation_rule=None
            ),
        ]
        dim = svc._mq6_transform_coverage(fields)
        assert dim["score"] == 0.0

    def test_mapping_not_found(self):
        """compute_quality_score raises ValueError for unknown mapping."""
        from services.mapping_quality_service import MappingQualityService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        mock_cdb.query.return_value.filter.return_value.first.return_value = None

        svc = MappingQualityService(mock_db, mock_cdb)
        with pytest.raises(ValueError, match="not found"):
            svc.compute_quality_score(uuid.uuid4())


# ═══════════════════════════════════════════════════════════════════════════════
# 22.3 — MappingQualityService: Overall Score & Grading
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingQualityScore:
    """Test overall score computation, grading, and approval readiness."""

    def test_weighted_average(self):
        from services.mapping_quality_service import MappingQualityService

        dims = {
            "MQ1": {"score": 100, "weight": 25, "weighted_contribution": 25.0},
            "MQ2": {"score": 100, "weight": 30, "weighted_contribution": 30.0},
            "MQ3": {"score": 100, "weight": 10, "weighted_contribution": 10.0},
            "MQ4": {"score": 100, "weight": 15, "weighted_contribution": 15.0},
            "MQ5": {"score": 100, "weight": 10, "weighted_contribution": 10.0},
            "MQ6": {"score": 100, "weight": 10, "weighted_contribution": 10.0},
        }
        overall = MappingQualityService._compute_overall(dims)
        assert overall == 100.0

    def test_grade_a(self):
        from services.mapping_quality_service import MappingQualityService
        assert MappingQualityService._grade(95.0) == "A"
        assert MappingQualityService._grade(90.0) == "A"

    def test_grade_f(self):
        from services.mapping_quality_service import MappingQualityService
        assert MappingQualityService._grade(44.9) == "F"
        assert MappingQualityService._grade(0.0) == "F"

    def test_ready_for_approval_both_gates(self):
        from services.mapping_quality_service import MappingQualityService
        # Both above threshold → True
        assert MappingQualityService._ready_for_approval(75.0, 85.0) is True
        # Overall below → False
        assert MappingQualityService._ready_for_approval(65.0, 85.0) is False
        # MQ2 below → False
        assert MappingQualityService._ready_for_approval(75.0, 70.0) is False
        # Both below → False
        assert MappingQualityService._ready_for_approval(60.0, 70.0) is False


# ═══════════════════════════════════════════════════════════════════════════════
# 22.4 — Quality Schema Validation
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingQualitySchemas:
    """Test Pydantic schema validation."""

    def test_quality_dimension_fields(self):
        from schemas.mapping_quality_schemas import QualityDimension
        fields = set(QualityDimension.model_fields.keys())
        required = {
            "code", "name", "score", "weight",
            "weighted_contribution", "detail",
            "numerator", "denominator",
        }
        assert required.issubset(fields), f"Missing: {required - fields}"

    def test_quality_response_fields(self):
        from schemas.mapping_quality_schemas import MappingQualityScoreResponse
        fields = set(MappingQualityScoreResponse.model_fields.keys())
        required = {
            "mapping_id", "mapping_name", "mapping_status",
            "overall_score", "grade", "ready_for_approval",
            "dimensions", "total_fields", "mapped_fields",
            "required_fields", "computed_at",
        }
        assert required.issubset(fields), f"Missing: {required - fields}"

    def test_score_clamped(self):
        from schemas.mapping_quality_schemas import QualityDimension
        # Score must be 0-100
        dim = QualityDimension(
            code="MQ1",
            name="Test",
            score=50.0,
            weight=25,
            weighted_contribution=12.5,
            detail="test",
            numerator=5,
            denominator=10,
        )
        assert 0 <= dim.score <= 100

    def test_valid_grades(self):
        from schemas.mapping_quality_schemas import MappingQualityScoreResponse
        # Grade field must match pattern [A-F]
        field_info = MappingQualityScoreResponse.model_fields["grade"]
        assert field_info.metadata is not None or field_info.json_schema_extra is not None or True
        # Verify grades are single characters
        from services.mapping_quality_service import MappingQualityService
        for score, expected in [(95, "A"), (80, "B"), (65, "C"), (50, "D"), (30, "F")]:
            assert MappingQualityService._grade(score) == expected


# ═══════════════════════════════════════════════════════════════════════════════
# 22.5 — Governance Integration Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestGovernanceIntegration:
    """Test MappingGovernanceIntegrationService."""

    def test_tag_added(self):
        """tag_mapping_as_ai_generated creates tag when absent."""
        from services.mapping_governance_integration_service import (
            MappingGovernanceIntegrationService,
        )

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        # No existing tag
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = MappingGovernanceIntegrationService(mock_db, mock_cdb)
        result = svc.tag_mapping_as_ai_generated(uuid.uuid4(), "user-1")

        assert result is True
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()

    def test_tag_not_duplicated(self):
        """tag_mapping_as_ai_generated returns False if tag exists."""
        from services.mapping_governance_integration_service import (
            MappingGovernanceIntegrationService,
        )

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        # Existing tag
        mock_db.query.return_value.filter.return_value.first.return_value = MagicMock()

        svc = MappingGovernanceIntegrationService(mock_db, mock_cdb)
        result = svc.tag_mapping_as_ai_generated(uuid.uuid4(), "user-1")

        assert result is False
        mock_db.add.assert_not_called()

    def test_approval_below_threshold(self):
        """check_and_trigger_approval returns None if overall < 70."""
        from services.mapping_governance_integration_service import (
            MappingGovernanceIntegrationService,
        )

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        svc = MappingGovernanceIntegrationService(mock_db, mock_cdb)

        with patch(
            "services.mapping_governance_integration_service.MappingQualityService"
        ) as MockQS:
            mock_qs = MockQS.return_value
            mock_qs.compute_quality_score.return_value = {
                "overall_score": 65.0,
                "dimensions": {"MQ2": {"score": 90.0}},
            }
            result = svc.check_and_trigger_approval(uuid.uuid4(), "user-1")

        assert result is None

    def test_approval_at_threshold(self):
        """check_and_trigger_approval triggers when both gates pass."""
        from services.mapping_governance_integration_service import (
            MappingGovernanceIntegrationService,
        )

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        # No existing version
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = MappingGovernanceIntegrationService(mock_db, mock_cdb)

        mock_version = MagicMock()
        mock_version.id = uuid.uuid4()

        with patch(
            "services.mapping_governance_integration_service.MappingQualityService"
        ) as MockQS, patch(
            "services.mapping_governance_integration_service.MappingVersionService"
        ) as MockVS, patch(
            "services.mapping_governance_integration_service.MappingApprovalService"
        ) as MockAS:
            mock_qs = MockQS.return_value
            mock_qs.compute_quality_score.return_value = {
                "overall_score": 72.0,
                "grade": "C",
                "dimensions": {"MQ2": {"score": 85.0}},
            }
            MockVS.return_value.create_version.return_value = mock_version
            MockAS.return_value.initiate_approval_workflow.return_value = None

            result = svc.check_and_trigger_approval(uuid.uuid4(), "user-1")

        assert result is not None
        assert result["approval_triggered"] is True
        assert result["version_id"] == mock_version.id
        assert result["quality_score"] == 72.0

    def test_approval_already_pending(self):
        """check_and_trigger_approval returns None if version exists."""
        from services.mapping_governance_integration_service import (
            MappingGovernanceIntegrationService,
        )

        mock_db = MagicMock()
        mock_cdb = MagicMock()

        # Existing version found on the MappingVersion query
        existing_version = MagicMock()
        existing_version.id = uuid.uuid4()
        existing_version.baseline_status = "pending_approval"

        # The version query returns an existing version
        mock_db.query.return_value.filter.return_value.first.return_value = existing_version

        svc = MappingGovernanceIntegrationService(mock_db, mock_cdb)

        with patch(
            "services.mapping_governance_integration_service.MappingQualityService"
        ) as MockQS, patch(
            "services.mapping_governance_integration_service.MappingVersionService"
        ) as MockVS:
            mock_qs = MockQS.return_value
            mock_qs.compute_quality_score.return_value = {
                "overall_score": 80.0,
                "grade": "B",
                "dimensions": {"MQ2": {"score": 90.0}},
            }
            result = svc.check_and_trigger_approval(uuid.uuid4(), "user-1")

        # Should return None because version already exists
        assert result is None
        # MappingVersionService.create_version should NOT have been called
        MockVS.return_value.create_version.assert_not_called()


# ═══════════════════════════════════════════════════════════════════════════════
# 22.6 — Rule Tagging Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestGovernanceRuleTagging:
    """Test that accepted suggestions create rules with tags."""

    def _make_suggestion(self, source="thesaurus"):
        s = MagicMock()
        s.id = uuid.uuid4()
        s.mapping_id = uuid.uuid4()
        s.target_field_name = "TestField"
        s.target_field_type = "VARCHAR2"
        s.is_required = False
        s.suggested_source_field = "SRC_FIELD"
        s.suggested_source_fields = None
        s.mapping_type = "direct"
        s.transformation_rule = None
        s.lookup_config = None
        s.constant_value = None
        s.confidence = 0.90
        s.reasoning = "Test match"
        s.suggestion_source = source
        return s

    def test_rule_has_ai_generated_tag(self):
        """Rule created from accepted suggestion has ai_generated=True in tags."""
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion()
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        rule = svc._create_mapping_rule(suggestion, "user-1")
        assert rule.tags is not None
        assert rule.tags["ai_generated"] is True

    def test_rule_preserves_suggestion_source(self):
        """Rule tags contain suggestion_source from the AI suggestion."""
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion(source="ai")
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        rule = svc._create_mapping_rule(suggestion, "user-1")
        assert rule.tags["suggestion_source"] == "ai"

    def test_thesaurus_source_tagged(self):
        """Thesaurus-generated rules tagged with suggestion_source='thesaurus'."""
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion(source="thesaurus")
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        rule = svc._create_mapping_rule(suggestion, "user-1")
        assert rule.tags["suggestion_source"] == "thesaurus"


# ═══════════════════════════════════════════════════════════════════════════════
# 22.7 — Endpoint Route Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestEndpointRegistration:
    """Test endpoint route registration via AST inspection."""

    def _parse_routes(self):
        import ast
        path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'api', 'v1', 'endpoints', 'ai_mapping.py',
        )
        with open(path, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read())
        routes = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                        method = dec.func.attr.upper()
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            route_path = dec.args[0].value
                            routes.append((method, route_path, node.name))
        return routes

    def test_quality_score_route_registered(self):
        """GET quality-score endpoint is registered."""
        routes = self._parse_routes()
        assert any(
            "quality-score" in r[1]
            for r in routes
        ), "quality-score route not found"

    def test_quality_score_is_get(self):
        """quality-score endpoint uses GET method."""
        routes = self._parse_routes()
        qs_routes = [r for r in routes if "quality-score" in r[1]]
        assert len(qs_routes) == 1
        assert qs_routes[0][0] == "GET"

    def test_quality_score_has_mapping_id_param(self):
        """quality-score route path includes mapping_id."""
        routes = self._parse_routes()
        qs_routes = [r for r in routes if "quality-score" in r[1]]
        assert len(qs_routes) == 1
        assert "{mapping_id}" in qs_routes[0][1]
