"""
Week 21 Tests — AI Accept/Reject + Transform Generator + Reference Resolver
           + Bulk Celery + Rule Catalogue Integration

Tests for:
- AITransformGenerator (deterministic patterns + validation)
- AIReferenceResolver (scoring + lookup config)
- SuggestionLifecycleService (reject, accept, modify, bulk accept)
- Rule catalogue integration (type→category map, auto rule_code)
- Endpoints (route registration via AST)
- Schemas (field validation, defaults)
- Seed data & migration (file existence, chain)
"""
from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest


# ═══════════════════════════════════════════════════════════════════════════════
# 21.1 — AITransformGenerator: Deterministic Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestTransformGeneratorDeterministic:
    """Test deterministic transform detection (no AI, no Docker)."""

    def test_date_format_detection(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "DATE_COL", "EffectiveDate", "VARCHAR2", "DATE",
            ["15/03/2024", "01/12/2023"]
        )
        assert result is not None
        assert result["transform_type"] == "format_date"
        assert result["transformation_rule"]["type"] == "format_date"
        assert result["confidence"] >= 0.85

    def test_uppercase_detection(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "name", "NAME", "VARCHAR2", "VARCHAR2",
            ["john", "jane", "smith"]
        )
        assert result is not None
        assert result["transform_type"] == "uppercase"
        assert result["confidence"] >= 0.75

    def test_trim_detection(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "VALUE", "VALUE", "VARCHAR2", "VARCHAR2",
            ["  hello ", " world  "]
        )
        assert result is not None
        assert result["transform_type"] == "trim"
        assert result["confidence"] >= 0.90

    def test_type_conversion_text_to_number(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "AMOUNT", "Amount", "VARCHAR2", "NUMBER", []
        )
        assert result is not None
        assert result["transform_type"] == "to_integer"

    def test_type_conversion_text_to_float(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "PRICE", "UnitPrice", "TEXT", "DECIMAL", []
        )
        assert result is not None
        assert result["transform_type"] == "to_float"

    def test_no_match_returns_none(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        result = gen._try_deterministic(
            "FIELD_A", "FieldB", "VARCHAR2", "VARCHAR2",
            ["ABC123", "XYZ789"]
        )
        assert result is None

    def test_validation_with_samples(self):
        from services.ai_transform_generator import AITransformGenerator
        gen = AITransformGenerator()
        rule = {"type": "uppercase"}
        validated, results = gen._validate_transform(rule, ["hello", "world"])
        assert validated is True
        assert len(results) == 2
        assert results[0]["output"] == "HELLO"
        assert results[1]["output"] == "WORLD"


# ═══════════════════════════════════════════════════════════════════════════════
# 21.2 — AIReferenceResolver: Scoring Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestReferenceResolverScoring:
    """Test deterministic reference table scoring (no AI, no Docker)."""

    def _make_ref_tables(self):
        return [
            {
                "id": str(uuid.uuid4()),
                "table_name": "ref_countries",
                "display_name": "Countries",
                "columns": [
                    {"name": "COUNTRY_CODE", "type": "VARCHAR2"},
                    {"name": "COUNTRY_NAME", "type": "VARCHAR2"},
                ],
                "key_columns": ["COUNTRY_CODE"],
                "row_count": 250,
            },
            {
                "id": str(uuid.uuid4()),
                "table_name": "ref_currencies",
                "display_name": "Currencies",
                "columns": [
                    {"name": "CURRENCY_CODE", "type": "VARCHAR2"},
                    {"name": "CURRENCY_NAME", "type": "VARCHAR2"},
                ],
                "key_columns": ["CURRENCY_CODE"],
                "row_count": 180,
            },
        ]

    def test_column_name_match(self):
        from services.ai_reference_resolver import AIReferenceResolver
        resolver = AIReferenceResolver.__new__(AIReferenceResolver)
        refs = self._make_ref_tables()
        scored = resolver._score_tables("CountryCode", "VARCHAR2", refs)
        assert len(scored) > 0
        # ref_countries should score higher
        assert scored[0][0]["table_name"] == "ref_countries"

    def test_table_name_relevance(self):
        from services.ai_reference_resolver import AIReferenceResolver
        resolver = AIReferenceResolver.__new__(AIReferenceResolver)
        refs = self._make_ref_tables()
        scored = resolver._score_tables("CurrencyCode", "VARCHAR2", refs)
        assert len(scored) > 0
        # ref_currencies should score highest
        assert scored[0][0]["table_name"] == "ref_currencies"

    def test_no_match_returns_empty(self):
        from services.ai_reference_resolver import AIReferenceResolver
        resolver = AIReferenceResolver.__new__(AIReferenceResolver)
        refs = self._make_ref_tables()
        scored = resolver._score_tables("ZzzzRandomField", "NUMBER", refs)
        # May return low-score entries or empty
        if scored:
            assert scored[0][1] < 0.5

    def test_lookup_config_shape(self):
        from services.ai_reference_resolver import AIReferenceResolver
        resolver = AIReferenceResolver.__new__(AIReferenceResolver)
        ref = self._make_ref_tables()[0]
        config = resolver._build_lookup_config(ref, "COUNTRY_CODE", "COUNTRY_NAME")
        assert "reference_table_id" in config
        assert config["lookup_key"] == "COUNTRY_CODE"
        assert config["return_field"] == "COUNTRY_NAME"
        assert "no_match_action" in config

    def test_scoring_sorted_descending(self):
        from services.ai_reference_resolver import AIReferenceResolver
        resolver = AIReferenceResolver.__new__(AIReferenceResolver)
        refs = self._make_ref_tables()
        scored = resolver._score_tables("COUNTRY_CODE", "VARCHAR2", refs)
        if len(scored) > 1:
            assert scored[0][1] >= scored[1][1]


# ═══════════════════════════════════════════════════════════════════════════════
# 21.3 — SuggestionLifecycleService: Reject Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestSuggestionReject:
    """Test rejection flow."""

    def _make_mock_suggestion(self, status="pending"):
        s = MagicMock()
        s.id = uuid.uuid4()
        s.mapping_id = uuid.uuid4()
        s.status = status
        s.target_field_name = "TestField"
        s.rejected_by = None
        s.rejected_at = None
        s.rejection_reason = None
        s.updated_at = None
        return s

    def test_reject_updates_status(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        suggestion = self._make_mock_suggestion()
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        result = svc.reject_suggestion(suggestion.id, "user-1", "Not relevant")

        assert result.status == "rejected"
        assert result.rejection_reason == "Not relevant"
        assert result.rejected_by == "user-1"

    def test_reject_pending_only(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        suggestion = self._make_mock_suggestion(status="accepted")
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        with pytest.raises(ValueError, match="Cannot reject"):
            svc.reject_suggestion(suggestion.id, "user-1", "reason")

    def test_reject_stores_reason(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        suggestion = self._make_mock_suggestion()
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        result = svc.reject_suggestion(suggestion.id, "user-1", "Wrong mapping type")

        assert result.rejection_reason == "Wrong mapping type"
        assert result.rejected_at is not None


# ═══════════════════════════════════════════════════════════════════════════════
# 21.4 — SuggestionLifecycleService: Accept Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestSuggestionAccept:
    """Test accept flow (FieldMappingDetail + Rule creation)."""

    def _make_mock_suggestion(self):
        s = MagicMock()
        s.id = uuid.uuid4()
        s.mapping_id = uuid.uuid4()
        s.batch_id = uuid.uuid4()
        s.status = "pending"
        s.target_field_name = "SupplierName"
        s.target_field_type = "VARCHAR2"
        s.is_required = True
        s.suggested_source_field = "VENDOR_NAME"
        s.suggested_source_fields = None
        s.mapping_type = "direct"
        s.transformation_rule = None
        s.lookup_config = None
        s.constant_value = None
        s.confidence = 0.95
        s.reasoning = "Exact match after normalization"
        s.suggestion_source = "thesaurus"
        s.ai_model_used = None
        s.accepted_by = None
        s.accepted_at = None
        s.applied_field_mapping_id = None
        s.applied_rule_id = None
        s.updated_at = None
        return s

    def _setup_service(self, mock_db, suggestion):
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            suggestion,  # get suggestion
        ]
        # For _get_category_id
        mock_cat = MagicMock()
        mock_cat.id = uuid.uuid4()
        # For _get_scope_id
        mock_scope = MagicMock()
        mock_scope.id = uuid.uuid4()
        # For _next_rule_code (max query)
        # We need to handle multiple query calls
        return mock_cat, mock_scope

    def test_creates_field_mapping_detail(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_mock_suggestion()
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()

        fmd = svc._create_field_mapping_detail(suggestion)
        assert fmd.target_field_name == "SupplierName"
        assert fmd.source_field_name == "VENDOR_NAME"
        assert fmd.mapping_type == "direct"
        assert fmd.is_mapped is True
        assert fmd.ai_suggested is True
        assert fmd.ai_confidence == 95  # int(0.95 * 100)

    def test_creates_rule_with_draft_status(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_mock_suggestion()
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}

        # Mock _next_rule_code
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        rule = svc._create_mapping_rule(suggestion, "user-1")
        assert rule.status == "DRAFT"
        assert rule.rule_code == "MAP-DIR-001"
        assert rule.created_by == "user-1"

    def test_accept_updates_suggestion_status(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_mock_suggestion()
        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        # Mock FMD id assignment
        mock_fmd = MagicMock()
        mock_fmd.id = uuid.uuid4()
        svc.clientdata_db.add = MagicMock()
        svc.clientdata_db.flush = MagicMock()

        # Patch _create_field_mapping_detail to return mock
        with patch.object(svc, '_create_field_mapping_detail', return_value=mock_fmd):
            result = svc._apply_single_accept(suggestion, "user-1")

        assert suggestion.status == "accepted"
        assert suggestion.accepted_by == "user-1"
        assert result["status"] == "accepted"

    def test_completeness_update(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService
        from src.models.table_registry_clientdata_models import SourceToLoadMapping, FieldMappingDetail

        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()

        mock_mapping = MagicMock()
        mock_mapping.total_target_fields = 20
        mock_mapping.mapped_fields_count = 0
        mock_mapping.mapping_percentage = 0

        # Setup two different query calls:
        # 1st: query(SourceToLoadMapping).filter(...).first() → mock_mapping
        # 2nd: query(func.count(...)).filter(...).filter(...).scalar() → 5
        call_count = {"n": 0}
        original_query = svc.clientdata_db.query

        def mock_query_fn(*args):
            call_count["n"] += 1
            result = MagicMock()
            if call_count["n"] == 1:
                # SourceToLoadMapping query
                result.filter.return_value.first.return_value = mock_mapping
            else:
                # func.count query
                inner = MagicMock()
                inner.scalar.return_value = 5
                result.filter.return_value = inner
            return result

        svc.clientdata_db.query = mock_query_fn

        result = svc._update_mapping_completeness(uuid.uuid4())
        assert result["total"] == 20
        assert result["mapped"] == 5
        assert result["percentage"] == 25

    def test_accept_pending_only_guard(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        suggestion = MagicMock()
        suggestion.id = uuid.uuid4()
        suggestion.status = "rejected"
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        with pytest.raises(ValueError, match="Cannot accept"):
            svc.accept_suggestion(suggestion.id, "user-1")


# ═══════════════════════════════════════════════════════════════════════════════
# 21.5 — SuggestionLifecycleService: Modify Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestSuggestionModify:
    """Test modify-and-accept flow."""

    def _make_suggestion(self):
        s = MagicMock()
        s.id = uuid.uuid4()
        s.mapping_id = uuid.uuid4()
        s.batch_id = uuid.uuid4()
        s.status = "pending"
        s.target_field_name = "CountryCode"
        s.target_field_type = "VARCHAR2"
        s.is_required = False
        s.suggested_source_field = "COUNTRY"
        s.suggested_source_fields = None
        s.mapping_type = "direct"
        s.transformation_rule = None
        s.lookup_config = None
        s.constant_value = None
        s.confidence = 0.70
        s.reasoning = "AI match"
        s.suggestion_source = "ai"
        s.ai_model_used = "claude"
        s.accepted_by = None
        s.accepted_at = None
        s.applied_field_mapping_id = None
        s.applied_rule_id = None
        s.updated_at = None
        return s

    def test_modifications_applied(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion()
        mock_db = MagicMock()
        mock_cdb = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_LOOKUP": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        mock_fmd = MagicMock()
        mock_fmd.id = uuid.uuid4()

        with patch.object(svc, '_create_field_mapping_detail', return_value=mock_fmd), \
             patch.object(svc, '_update_mapping_completeness', return_value={"total": 10, "mapped": 3, "percentage": 30}):
            result = svc.modify_and_accept(
                suggestion.id,
                {"mapping_type": "lookup", "lookup_config": {"ref": "countries"}},
                "user-1",
            )

        assert suggestion.mapping_type == "lookup"
        assert suggestion.lookup_config == {"ref": "countries"}
        assert "mapping_type" in result["modifications_applied"]
        assert "lookup_config" in result["modifications_applied"]

    def test_modify_sets_status_modified(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion()
        mock_db = MagicMock()
        mock_cdb = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = suggestion

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        mock_fmd = MagicMock()
        mock_fmd.id = uuid.uuid4()

        with patch.object(svc, '_create_field_mapping_detail', return_value=mock_fmd), \
             patch.object(svc, '_update_mapping_completeness', return_value={"total": 10, "mapped": 3, "percentage": 30}):
            svc.modify_and_accept(
                suggestion.id,
                {"source_field_name": "CTRY_CODE"},
                "user-1",
            )

        # Status transitions: pending → modified → accepted (via _apply_single_accept)
        assert suggestion.accepted_by == "user-1"

    def test_modify_rule_with_modified_definition(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestion = self._make_suggestion()
        suggestion.mapping_type = "transform"
        suggestion.transformation_rule = {"type": "uppercase"}

        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.clientdata_db = MagicMock()
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_TRANSFORM": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        rule = svc._create_mapping_rule(suggestion, "user-1")
        assert rule.rule_definition == {"type": "uppercase"}
        assert rule.rule_type == "FUNCTION"


# ═══════════════════════════════════════════════════════════════════════════════
# 21.6 — Rule Catalogue Integration Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestRuleCatalogueIntegration:
    """Test mapping type → category → rule code flow."""

    def test_type_to_category_map_complete(self):
        from services.suggestion_lifecycle_service import MAPPING_TYPE_TO_CATEGORY
        expected_types = [
            "direct", "transform", "lookup", "constant",
            "concat", "conditional", "derived", "split",
            "default", "enrichment",
        ]
        for t in expected_types:
            assert t in MAPPING_TYPE_TO_CATEGORY, f"Missing mapping type: {t}"

    def test_auto_rule_code_first(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        code = svc._next_rule_code("MAP_DIRECT")
        assert code == "MAP-DIR-001"

    def test_auto_rule_code_increment(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        svc = SuggestionLifecycleService.__new__(SuggestionLifecycleService)
        svc.db = MagicMock()
        svc.db.query.return_value.filter.return_value.scalar.return_value = "MAP-DIR-005"

        code = svc._next_rule_code("MAP_DIRECT")
        assert code == "MAP-DIR-006"

    def test_all_short_codes_exist(self):
        from services.suggestion_lifecycle_service import (
            MAPPING_TYPE_TO_CATEGORY,
            CATEGORY_SHORT,
        )
        for cat_code in set(MAPPING_TYPE_TO_CATEGORY.values()):
            assert cat_code in CATEGORY_SHORT, f"Missing short code for {cat_code}"


# ═══════════════════════════════════════════════════════════════════════════════
# 21.7 — Bulk Accept Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestBulkAccept:
    """Test bulk accept operations."""

    def _make_suggestions(self, count=3):
        suggestions = []
        for i in range(count):
            s = MagicMock()
            s.id = uuid.uuid4()
            s.mapping_id = uuid.uuid4()
            s.batch_id = uuid.uuid4()
            s.status = "pending"
            s.target_field_name = f"Field_{i}"
            s.target_field_type = "VARCHAR2"
            s.is_required = False
            s.suggested_source_field = f"SRC_{i}"
            s.suggested_source_fields = None
            s.mapping_type = "direct"
            s.transformation_rule = None
            s.lookup_config = None
            s.constant_value = None
            s.confidence = 0.9
            s.reasoning = "Test"
            s.suggestion_source = "thesaurus"
            s.ai_model_used = None
            s.accepted_by = None
            s.accepted_at = None
            s.applied_field_mapping_id = None
            s.applied_rule_id = None
            s.updated_at = None
            suggestions.append(s)
        return suggestions

    def test_bulk_accept_by_ids(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestions = self._make_suggestions(2)
        mapping_id = uuid.uuid4()

        mock_db = MagicMock()
        mock_cdb = MagicMock()

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}
        svc.db.query.return_value.filter.return_value.scalar.return_value = None

        # Setup query chain for bulk_accept
        chain = MagicMock()
        mock_db.query.return_value.filter.return_value = chain
        chain.filter.return_value = chain
        chain.all.return_value = suggestions

        mock_fmd = MagicMock()
        mock_fmd.id = uuid.uuid4()

        with patch.object(svc, '_apply_single_accept') as mock_apply, \
             patch.object(svc, '_update_mapping_completeness', return_value={"total": 10, "mapped": 5, "percentage": 50}):
            mock_apply.return_value = {
                "suggestion_id": uuid.uuid4(),
                "status": "accepted",
                "field_mapping_id": uuid.uuid4(),
                "rule_id": uuid.uuid4(),
                "rule_code": "MAP-DIR-001",
            }
            result = svc.bulk_accept(
                mapping_id,
                suggestion_ids=[s.id for s in suggestions],
                user_id="user-1",
            )

        assert result["total_processed"] == 2
        assert result["accepted"] == 2
        assert result["failed"] == 0

    def test_bulk_accept_by_min_confidence(self):
        from services.suggestion_lifecycle_service import SuggestionLifecycleService

        suggestions = self._make_suggestions(3)
        mapping_id = uuid.uuid4()

        mock_db = MagicMock()
        mock_cdb = MagicMock()

        svc = SuggestionLifecycleService(mock_db, mock_cdb)
        svc._scope_cache = uuid.uuid4()
        svc._category_cache = {"MAP_DIRECT": uuid.uuid4()}

        chain = MagicMock()
        mock_db.query.return_value.filter.return_value = chain
        chain.filter.return_value = chain
        chain.all.return_value = suggestions

        with patch.object(svc, '_apply_single_accept') as mock_apply, \
             patch.object(svc, '_update_mapping_completeness', return_value={"total": 10, "mapped": 6, "percentage": 60}):
            mock_apply.return_value = {
                "suggestion_id": uuid.uuid4(),
                "status": "accepted",
                "field_mapping_id": uuid.uuid4(),
                "rule_id": uuid.uuid4(),
                "rule_code": "MAP-DIR-001",
            }
            result = svc.bulk_accept(
                mapping_id,
                min_confidence=0.8,
                user_id="user-1",
            )

        assert result["total_processed"] == 3
        assert result["accepted"] == 3


# ═══════════════════════════════════════════════════════════════════════════════
# 21.8 — Endpoint Route Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestWeek21Endpoints:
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

    def test_accept_endpoint(self):
        routes = self._parse_routes()
        assert any(
            "/accept" in r[1] and r[0] == "POST"
            for r in routes
        ), "POST .../accept not found"

    def test_reject_endpoint(self):
        routes = self._parse_routes()
        assert any(
            "/reject" in r[1] and r[0] == "POST"
            for r in routes
        ), "POST .../reject not found"

    def test_modify_endpoint(self):
        routes = self._parse_routes()
        assert any(
            "/modify" in r[1] and r[0] == "POST"
            for r in routes
        ), "POST .../modify not found"

    def test_bulk_accept_endpoint(self):
        routes = self._parse_routes()
        assert any(
            "bulk-accept" in r[1] and r[0] == "POST"
            for r in routes
        ), "POST .../bulk-accept not found"

    def test_bulk_suggest_all_endpoint(self):
        routes = self._parse_routes()
        assert any(
            "ai-suggest-all" in r[1] and r[0] == "POST"
            for r in routes
        ), "POST .../ai-suggest-all not found"


# ═══════════════════════════════════════════════════════════════════════════════
# 21.9 — Schema Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestWeek21Schemas:
    """Test Pydantic schema validation."""

    def test_accept_response_fields(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionAcceptResponse
        fields = set(SuggestionAcceptResponse.model_fields.keys())
        required = {"suggestion_id", "status", "field_mapping_id", "rule_id", "rule_code", "mapping_completeness"}
        assert required.issubset(fields), f"Missing: {required - fields}"

    def test_reject_requires_reason(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionRejectRequest
        with pytest.raises(Exception):
            SuggestionRejectRequest()  # reason is required
        req = SuggestionRejectRequest(reason="Not relevant")
        assert req.reason == "Not relevant"

    def test_bulk_suggest_defaults(self):
        from schemas.suggestion_lifecycle_schemas import BulkSuggestRequest
        req = BulkSuggestRequest()
        assert req.batch_size == 10
        assert req.include_low_confidence is False
        assert "claude" in req.model

    def test_modify_all_optional(self):
        from schemas.suggestion_lifecycle_schemas import SuggestionModifyRequest
        req = SuggestionModifyRequest()
        assert req.source_field_name is None
        assert req.mapping_type is None
        assert req.transformation_rule is None
        assert req.lookup_config is None
        assert req.constant_value is None


# ═══════════════════════════════════════════════════════════════════════════════
# 21.10 — Seed Data Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestSeedData:
    """Test seed file existence and content."""

    def test_seed_file_exists(self):
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '28-seed-mapping-rule-scope.sql',
        )
        assert os.path.exists(seed_path), f"Seed file not found: {seed_path}"

    def test_seed_contains_map_global(self):
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '28-seed-mapping-rule-scope.sql',
        )
        with open(seed_path, 'r') as f:
            content = f.read()
        assert "MAP_GLOBAL" in content
        assert "ON CONFLICT" in content


# ═══════════════════════════════════════════════════════════════════════════════
# 21.11 — Migration Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMigration0056:
    """Test migration file structure."""

    def test_migration_file_exists(self):
        migration_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'versions',
        )
        files = os.listdir(migration_dir)
        assert any('0056' in f and 'mapping_rule_scope' in f for f in files), \
            "Migration 0056 not found"

    def test_migration_chain(self):
        import importlib
        mod = importlib.import_module(
            'migrations.versions.20260227_0056_mapping_rule_scope'
        )
        assert mod.down_revision == '20260226_0055_mapping_ai_and_rules'
        assert mod.revision == '20260227_0056_mapping_rule_scope'
