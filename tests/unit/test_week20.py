"""
Week 20 Tests — Mapping Rules Foundation + Thesaurus + AI Suggestion Model

Tests for:
- ThesaurusMappingService (exact, abbreviation, synonym, fusion patterns)
- MappingContextBuilder (source, target, reference, rules, hints)
- MappingAISuggestion model (columns, defaults, lifecycle)
- Rule categories (10 MAPPING categories)
- Rule templates (22 templates)
- AI mapping endpoints (route registration)
- AIMappingService orchestrator
"""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch, AsyncMock
from datetime import datetime

import pytest


# ═══════════════════════════════════════════════════════════════════════════════
# 20.1 — ThesaurusMappingService Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestThesaurusExactMatch:
    """Test exact name matching after normalization."""

    def test_exact_match_same_case(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(["SUPPLIER_NAME"], ["SUPPLIER_NAME"])
        assert len(result.matches) == 1
        assert result.matches[0].confidence == 1.0
        assert result.matches[0].match_type == "exact"

    def test_exact_match_camel_to_snake(self):
        """Oracle Fusion CamelCase should match UPPER_SNAKE."""
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(["SUPPLIER_NAME"], ["SupplierName"])
        assert len(result.matches) == 1
        assert result.matches[0].confidence == 1.0

    def test_no_match(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(["XYZ_FIELD"], ["AbcColumn"])
        assert len(result.matches) == 0
        assert len(result.unmatched_source) == 1
        assert len(result.unmatched_target) == 1


class TestThesaurusAbbreviation:
    """Test abbreviation expansion matching."""

    def test_abbreviation_expand(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        # ADDR → ADDRESS
        result = svc.match_fields(["ADDR_LINE_1"], ["ADDRESS_LINE_1"])
        assert len(result.matches) == 1
        assert result.matches[0].match_type == "abbreviation"
        assert result.matches[0].confidence == 0.90

    def test_multiple_abbreviations(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        # AMT → AMOUNT
        result = svc.match_fields(["INV_AMT"], ["INVOICE_AMOUNT"])
        assert len(result.matches) == 1
        assert result.matches[0].match_type == "abbreviation"


class TestThesaurusSynonym:
    """Test synonym-based matching."""

    def test_vendor_supplier_synonym(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(["VENDOR_NAME"], ["SUPPLIER_NAME"])
        # Should match via synonym: VENDOR ↔ SUPPLIER
        assert len(result.matches) == 1
        assert result.matches[0].match_type == "synonym"
        assert result.matches[0].confidence == 0.80

    def test_customer_party_synonym(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(["CUSTOMER_NUMBER"], ["PARTY_NUMBER"])
        assert len(result.matches) == 1
        assert result.matches[0].match_type == "synonym"


class TestThesaurusFusionPattern:
    """Test Oracle Fusion naming pattern matching."""

    def test_prefix_strip(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        # SOURCE_DEPARTMENT → DEPARTMENT (strip SOURCE_ prefix)
        result = svc.match_fields(["SOURCE_DEPARTMENT"], ["DEPARTMENT"])
        assert len(result.matches) == 1
        assert result.matches[0].match_type == "pattern"

    def test_one_to_one_matching(self):
        """Each source/target should match at most once."""
        from services.thesaurus_mapping_service import ThesaurusMappingService
        svc = ThesaurusMappingService()
        result = svc.match_fields(
            ["NAME", "NAME_2"],
            ["NAME", "DESCRIPTION"],
        )
        # NAME should match NAME (exact), NAME_2 should NOT match NAME again
        name_matches = [m for m in result.matches if m.source_field == "NAME"]
        assert len(name_matches) == 1


class TestThesaurusNormalize:
    """Test the normalization function."""

    def test_camel_to_snake(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        assert ThesaurusMappingService._normalize("SupplierName") == "SUPPLIER_NAME"
        assert ThesaurusMappingService._normalize("AddressLine1") == "ADDRESS_LINE1"

    def test_special_chars(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        assert ThesaurusMappingService._normalize("field-name.test") == "FIELD_NAME_TEST"

    def test_already_normalized(self):
        from services.thesaurus_mapping_service import ThesaurusMappingService
        assert ThesaurusMappingService._normalize("SUPPLIER_NAME") == "SUPPLIER_NAME"


# ═══════════════════════════════════════════════════════════════════════════════
# 20.2 — MappingContextBuilder Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingContextBuilder:
    """Test context building from DB data."""

    def _make_mock_mapping(self):
        m = MagicMock()
        m.id = uuid.uuid4()
        m.mapping_name = "TEST_MAP"
        m.source_table_id = uuid.uuid4()
        m.load_table_id = uuid.uuid4()
        m.entity_type_id = uuid.uuid4()
        m.erp_module_id = uuid.uuid4()
        return m

    def _make_mock_source(self):
        s = MagicMock()
        s.table_name = "SRC_SUPPLIERS"
        s.column_definitions = [
            {"name": "VENDOR_NAME", "type": "VARCHAR2"},
            {"name": "VENDOR_ID", "type": "NUMBER"},
        ]
        s.sample_data = {"VENDOR_NAME": "Acme Corp"}
        return s

    def _make_mock_load(self):
        t = MagicMock()
        t.table_name = "AP_SUPPLIERS"
        t.column_definitions = [
            {"name": "SupplierName", "type": "VARCHAR2"},
            {"name": "SupplierNumber", "type": "VARCHAR2"},
        ]
        t.required_fields = ["SupplierName", "SupplierNumber"]
        return t

    def test_build_context_loads_source_schema(self):
        from services.mapping_context_builder import MappingContextBuilder

        mock_db = MagicMock()
        mock_cdb = MagicMock()

        mapping = self._make_mock_mapping()
        source = self._make_mock_source()
        load = self._make_mock_load()

        # Setup query chains
        mock_cdb.query.return_value.filter.return_value.first.side_effect = [
            mapping,  # SourceToLoadMapping
            source,   # SourceTableDefinition
            load,     # LoadTableDefinition
        ]
        mock_cdb.query.return_value.filter.return_value.all.return_value = []  # refs + details
        mock_db.query.return_value.join.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        builder = MappingContextBuilder(mock_db, mock_cdb)
        ctx = builder.build_context(mapping.id)

        assert ctx.source_table_name == "SRC_SUPPLIERS"
        assert len(ctx.source_columns) == 2

    def test_build_context_loads_target_schema(self):
        from services.mapping_context_builder import MappingContextBuilder

        mock_db = MagicMock()
        mock_cdb = MagicMock()

        mapping = self._make_mock_mapping()
        source = self._make_mock_source()
        load = self._make_mock_load()

        mock_cdb.query.return_value.filter.return_value.first.side_effect = [
            mapping, source, load,
        ]
        mock_cdb.query.return_value.filter.return_value.all.return_value = []
        mock_db.query.return_value.join.return_value.filter.return_value.filter.return_value.limit.return_value.all.return_value = []

        builder = MappingContextBuilder(mock_db, mock_cdb)
        ctx = builder.build_context(mapping.id)

        assert ctx.target_table_name == "AP_SUPPLIERS"
        assert "SupplierName" in ctx.target_required_fields

    def test_mapping_not_found_raises(self):
        from services.mapping_context_builder import MappingContextBuilder

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        mock_cdb.query.return_value.filter.return_value.first.return_value = None

        builder = MappingContextBuilder(mock_db, mock_cdb)
        with pytest.raises(ValueError, match="not found"):
            builder.build_context(uuid.uuid4())

    def test_build_prompt_includes_source_and_target(self):
        from services.mapping_context_builder import MappingContextBuilder, MappingContext

        ctx = MappingContext(
            mapping_id=uuid.uuid4(),
            mapping_name="TEST",
            source_table_name="SRC_TABLE",
            source_columns=[{"name": "COL_A", "type": "VARCHAR2"}],
            target_table_name="TGT_TABLE",
            target_columns=[{"name": "FieldA", "type": "VARCHAR2"}],
            unmapped_target_fields=["FieldA"],
        )

        builder = MappingContextBuilder(MagicMock(), MagicMock())
        prompt = builder.build_prompt(ctx)

        assert "SRC_TABLE" in prompt
        assert "TGT_TABLE" in prompt
        assert "COL_A" in prompt
        assert "FieldA" in prompt


# ═══════════════════════════════════════════════════════════════════════════════
# 20.3 — Fusion Domain Hints Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestFusionDomainHints:
    """Test Oracle Fusion module hint lookup."""

    def test_ap_hints(self):
        from services.mapping_context_builder import FUSION_MODULE_HINTS
        assert "AP" in FUSION_MODULE_HINTS
        hints = FUSION_MODULE_HINTS["AP"]
        assert any("Supplier" in h for h in hints)

    def test_hcm_hints(self):
        from services.mapping_context_builder import FUSION_MODULE_HINTS
        assert "HCM" in FUSION_MODULE_HINTS
        hints = FUSION_MODULE_HINTS["HCM"]
        assert any("Person" in h for h in hints)

    def test_all_modules_have_hints(self):
        from services.mapping_context_builder import FUSION_MODULE_HINTS
        expected_modules = ["AP", "AR", "GL", "PO", "HCM", "FA", "INV"]
        for mod in expected_modules:
            assert mod in FUSION_MODULE_HINTS, f"Missing hints for {mod}"


# ═══════════════════════════════════════════════════════════════════════════════
# 20.4 — MappingAISuggestion Model Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingAISuggestionModel:
    """Test model structure and defaults."""

    def test_model_has_required_columns(self):
        from src.models.mapping_ai_suggestion import MappingAISuggestion
        columns = {c.name for c in MappingAISuggestion.__table__.columns}
        required = {
            "id", "mapping_id", "batch_id", "target_field_name",
            "mapping_type", "confidence", "reasoning", "status",
            "suggestion_source", "created_at", "updated_at",
        }
        assert required.issubset(columns), f"Missing: {required - columns}"

    def test_status_default_is_pending(self):
        from src.models.mapping_ai_suggestion import MappingAISuggestion
        col = MappingAISuggestion.__table__.c.status
        assert str(col.server_default.arg) == "pending"

    def test_suggestion_source_default_is_ai(self):
        from src.models.mapping_ai_suggestion import MappingAISuggestion
        col = MappingAISuggestion.__table__.c.suggestion_source
        assert str(col.server_default.arg) == "ai"

    def test_governance_columns_present(self):
        """Accept/reject tracking columns for audit trail."""
        from src.models.mapping_ai_suggestion import MappingAISuggestion
        columns = {c.name for c in MappingAISuggestion.__table__.columns}
        governance = {
            "accepted_by", "accepted_at",
            "rejected_by", "rejected_at", "rejection_reason",
            "applied_field_mapping_id", "applied_rule_id",
        }
        assert governance.issubset(columns)

    def test_table_name(self):
        from src.models.mapping_ai_suggestion import MappingAISuggestion
        assert MappingAISuggestion.__tablename__ == "mapping_ai_suggestions"


# ═══════════════════════════════════════════════════════════════════════════════
# 20.5 — Rule Categories & Templates Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMappingRuleCategories:
    """Test mapping rule category seed data."""

    def test_seed_file_has_10_categories(self):
        import os
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '26-seed-mapping-rule-categories.sql',
        )
        assert os.path.exists(seed_path), f"Seed file not found: {seed_path}"
        with open(seed_path, 'r') as f:
            content = f.read()
        # Count MAP_ category codes
        import re
        categories = re.findall(r"'(MAP_\w+)'", content)
        # Each category_code appears twice in the INSERT (once as value)
        unique = set(categories)
        assert len(unique) == 10, f"Expected 10 categories, got {len(unique)}: {unique}"

    def test_all_categories_have_mapping_module(self):
        import os
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '26-seed-mapping-rule-categories.sql',
        )
        with open(seed_path, 'r') as f:
            content = f.read()
        # Every INSERT should have 'MAPPING' as module
        assert content.count("'MAPPING'") >= 10

    def test_expected_category_codes(self):
        import os, re
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '26-seed-mapping-rule-categories.sql',
        )
        with open(seed_path, 'r') as f:
            content = f.read()
        expected = [
            "MAP_DIRECT", "MAP_TRANSFORM", "MAP_CONCAT", "MAP_SPLIT",
            "MAP_LOOKUP", "MAP_CONDITIONAL", "MAP_DEFAULT", "MAP_DERIVED",
            "MAP_ENRICHMENT", "MAP_VALIDATION",
        ]
        for code in expected:
            assert code in content, f"Missing category: {code}"


class TestMappingRuleTemplates:
    """Test mapping rule template seed data."""

    def test_seed_file_has_22_templates(self):
        import os, re
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '27-seed-mapping-rule-templates.sql',
        )
        assert os.path.exists(seed_path)
        with open(seed_path, 'r', encoding='utf-8') as f:
            content = f.read()
        templates = re.findall(r"'(MAP-TPL-\w+-\d+)'", content)
        unique = set(templates)
        assert len(unique) >= 22, f"Expected 22+ templates, got {len(unique)}"

    def test_templates_cover_all_categories(self):
        import os, re
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '27-seed-mapping-rule-templates.sql',
        )
        with open(seed_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # Each category should have at least one template
        categories = [
            "MAP_DIRECT", "MAP_TRANSFORM", "MAP_CONCAT", "MAP_SPLIT",
            "MAP_LOOKUP", "MAP_CONDITIONAL", "MAP_DEFAULT", "MAP_DERIVED",
            "MAP_ENRICHMENT", "MAP_VALIDATION",
        ]
        for cat in categories:
            assert cat in content, f"No template for category: {cat}"

    def test_templates_have_definitions(self):
        import os
        seed_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'seed_data',
            '27-seed-mapping-rule-templates.sql',
        )
        with open(seed_path, 'r', encoding='utf-8') as f:
            content = f.read()
        # Every template should have a JSON definition
        assert content.count("::json") >= 44  # At least 2 per template (definition + schema)


# ═══════════════════════════════════════════════════════════════════════════════
# 20.6 — Endpoint Route Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIMappingEndpoints:
    """Test endpoint route registration via AST inspection (no Docker deps)."""

    def _parse_routes(self):
        """Parse ai_mapping.py AST to extract route decorators."""
        import ast, os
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
                        method = dec.func.attr.upper()  # 'post' → 'POST'
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            route_path = dec.args[0].value
                            routes.append((method, route_path, node.name))
        return routes

    def test_routes_registered(self):
        routes = self._parse_routes()
        paths = [r[1] for r in routes]
        assert any("/ai-suggest" in p for p in paths), \
            f"POST /mappings/{{id}}/ai-suggest not found"
        assert any("/ai-suggestions" in p for p in paths), \
            f"GET /mappings/{{id}}/ai-suggestions not found"

    def test_suggest_endpoint_is_post(self):
        routes = self._parse_routes()
        suggest = [r for r in routes if "/ai-suggest" in r[1] and "{suggestion_id}" not in r[1]]
        assert any(r[0] == "POST" for r in suggest), "ai-suggest should be POST"

    def test_list_endpoint_is_get(self):
        routes = self._parse_routes()
        listing = [r for r in routes if "/ai-suggestions" in r[1] and "{suggestion_id}" not in r[1]]
        assert any(r[0] == "GET" for r in listing), "ai-suggestions list should be GET"

    def test_detail_endpoint_is_get(self):
        routes = self._parse_routes()
        detail = [r for r in routes if "{suggestion_id}" in r[1]]
        assert any(r[0] == "GET" for r in detail), "suggestion detail should be GET"


# ═══════════════════════════════════════════════════════════════════════════════
# 20.7 — AIMappingService Orchestrator Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIMappingServiceOrchestrator:
    """Test the orchestrator service logic."""

    def test_get_suggestions_queries_by_mapping_id(self):
        from services.ai_mapping_service import AIMappingService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        svc = AIMappingService(mock_db, mock_cdb)

        mapping_id = uuid.uuid4()
        svc.get_suggestions(mapping_id)

        # Should have queried Platform DB for suggestions
        mock_db.query.assert_called()

    def test_get_suggestions_filters_by_status(self):
        from services.ai_mapping_service import AIMappingService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        svc = AIMappingService(mock_db, mock_cdb)

        chain = MagicMock()
        mock_db.query.return_value.filter.return_value = chain
        chain.filter.return_value = chain
        chain.order_by.return_value.all.return_value = []

        svc.get_suggestions(uuid.uuid4(), status="pending")
        # Should have called filter at least twice (mapping_id + status)
        assert chain.filter.called

    def test_get_suggestion_returns_none_when_not_found(self):
        from services.ai_mapping_service import AIMappingService

        mock_db = MagicMock()
        mock_cdb = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = AIMappingService(mock_db, mock_cdb)
        result = svc.get_suggestion(uuid.uuid4())
        assert result is None


# ═══════════════════════════════════════════════════════════════════════════════
# 20.8 — Schema Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIMappingSchemas:
    """Test Pydantic schemas."""

    def test_suggest_request_defaults(self):
        from schemas.ai_mapping_schemas import AIMappingSuggestRequest
        req = AIMappingSuggestRequest()
        assert req.target_fields is None
        assert req.include_low_confidence is False
        assert "claude" in req.model

    def test_suggestion_response_from_attributes(self):
        from schemas.ai_mapping_schemas import MappingAISuggestionResponse
        # Should accept from_attributes mode
        assert MappingAISuggestionResponse.model_config.get("from_attributes") is True

    def test_suggest_response_fields(self):
        from schemas.ai_mapping_schemas import AIMappingSuggestResponse
        fields = set(AIMappingSuggestResponse.model_fields.keys())
        required = {"batch_id", "mapping_id", "total_suggestions", "suggestions"}
        assert required.issubset(fields)


# ═══════════════════════════════════════════════════════════════════════════════
# 20.9 — Migration File Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMigration:
    """Test migration file structure."""

    def test_migration_file_exists(self):
        import os
        migration_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', '..', 'migrations', 'versions',
        )
        files = os.listdir(migration_dir)
        assert any('0055' in f and 'mapping_ai' in f for f in files), \
            "Migration 0055 not found"

    def test_migration_chain(self):
        import importlib
        mod = importlib.import_module(
            'migrations.versions.20260226_0055_mapping_ai_and_rules'
        )
        assert mod.down_revision == '20260226_0054_drop_sha256_unique_constraint'
        assert mod.revision == '20260226_0055_mapping_ai_and_rules'
