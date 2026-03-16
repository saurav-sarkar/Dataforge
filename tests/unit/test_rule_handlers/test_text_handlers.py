"""
Unit tests for Text Processing Rule Handlers
===============================================

Tests RegexReplacementHandler, FieldExtractionHandler, and
CrossReferenceExtractionHandler from services/rule_handlers/text_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.text_handlers import (
    RegexReplacementHandler,
    FieldExtractionHandler,
    CrossReferenceExtractionHandler,
)


# ---------------------------------------------------------------------------
# RegexReplacementHandler
# ---------------------------------------------------------------------------

class TestRegexReplacementHandler:
    """Tests for RegexReplacementHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = RegexReplacementHandler()

    def test_single_pattern_removes_special_chars(self):
        """Single regex pattern strips special characters from a field."""
        record = {"item_description": "Widget #100 (Rev.A) @2024"}
        config = {
            "apply_to_fields": ["item_description"],
            "patterns": [
                {"find": r"[#@()]", "replace": ""}
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "#" not in record["item_description"]
        assert "@" not in record["item_description"]
        assert "(" not in record["item_description"]
        assert "regex_replaced" in result.transformations

    def test_multiple_patterns_applied_in_order(self):
        """Multiple patterns are applied sequentially to each field."""
        record = {"description": "Hello---World...Test"}
        config = {
            "apply_to_fields": ["description"],
            "patterns": [
                {"find": r"-{2,}", "replace": "-"},
                {"find": r"\.{2,}", "replace": "."},
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["description"] == "Hello-World.Test"

    def test_case_insensitive_flag(self):
        """Pattern with 'i' flag matches case-insensitively."""
        record = {"notes": "REMOVE_ME and remove_me too"}
        config = {
            "apply_to_fields": ["notes"],
            "patterns": [
                {"find": r"remove_me", "replace": "X", "flags": "i"}
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["notes"] == "X and X too"

    def test_no_change_returns_failure(self):
        """When no patterns match, success=False."""
        record = {"item_description": "Clean text"}
        config = {
            "apply_to_fields": ["item_description"],
            "patterns": [
                {"find": r"[#@]", "replace": ""}
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["item_description"] == "Clean text"


# ---------------------------------------------------------------------------
# FieldExtractionHandler
# ---------------------------------------------------------------------------

class TestFieldExtractionHandler:
    """Tests for FieldExtractionHandler (EnrichmentRuleHandler)."""

    def setup_method(self):
        self.handler = FieldExtractionHandler()

    def test_presence_mode_detects_keyword(self):
        """Presence mode sets True when keyword found in source field."""
        record = {"notes": "This deal involves enterprise licensing and support"}
        config = {
            "source_field": "notes",
            "extraction_rules": [
                {
                    "name": "licensing",
                    "keywords": ["licensing", "license"],
                    "target_field": "has_licensing",
                    "mode": "presence",
                },
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["has_licensing"] is True
        assert "fields_extracted" in result.transformations

    def test_presence_mode_no_keyword(self):
        """Presence mode sets False when no keywords match."""
        record = {"notes": "Standard purchase order for widgets"}
        config = {
            "source_field": "notes",
            "extraction_rules": [
                {
                    "name": "licensing",
                    "keywords": ["licensing", "license"],
                    "target_field": "has_licensing",
                    "mode": "presence",
                },
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["has_licensing"] is False

    def test_extract_mode_returns_matched_keywords(self):
        """Extract mode returns list of matched keywords."""
        record = {"description": "Cloud hosting with SaaS and PaaS services"}
        config = {
            "source_field": "description",
            "extraction_rules": [
                {
                    "name": "service_types",
                    "keywords": ["SaaS", "PaaS", "IaaS"],
                    "target_field": "service_types",
                    "mode": "extract",
                },
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "SaaS" in record["service_types"]
        assert "PaaS" in record["service_types"]
        assert "IaaS" not in record["service_types"]

    def test_count_mode_returns_match_count(self):
        """Count mode returns number of matched keywords."""
        record = {"notes": "Involves AWS, Azure, and GCP deployments"}
        config = {
            "source_field": "notes",
            "extraction_rules": [
                {
                    "name": "cloud_providers",
                    "keywords": ["AWS", "Azure", "GCP", "Oracle Cloud"],
                    "target_field": "cloud_count",
                    "mode": "count",
                },
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["cloud_count"] == 3


# ---------------------------------------------------------------------------
# CrossReferenceExtractionHandler
# ---------------------------------------------------------------------------

class TestCrossReferenceExtractionHandler:
    """Tests for CrossReferenceExtractionHandler (EnrichmentRuleHandler)."""

    def setup_method(self):
        self.handler = CrossReferenceExtractionHandler()

    def test_extracts_patterns_from_fields(self):
        """Regex patterns extract identifiers from source fields."""
        record = {"description": "Linked to PO-12345 and contract CTR-ABC-99"}
        config = {
            "extract_from_fields": ["description"],
            "patterns": {
                "po_number": r"PO-\d+",
                "contract_number": r"CTR-[A-Z]+-\d+",
            },
            "store_in": {
                "po_number": "extracted_po",
                "contract_number": "extracted_contract",
            },
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["extracted_po"] == "PO-12345"
        assert record["extracted_contract"] == "CTR-ABC-99"
        assert "cross_references_extracted" in result.transformations

    def test_no_matches_returns_failure(self):
        """No pattern matches -> success=False."""
        record = {"description": "No identifiers here"}
        config = {
            "extract_from_fields": ["description"],
            "patterns": {"po_number": r"PO-\d+"},
            "store_in": {"po_number": "extracted_po"},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert "extracted_po" not in record

    def test_first_match_wins_across_fields(self):
        """When same pattern matches in multiple fields, first match is used."""
        record = {
            "notes": "See PO-111 for details",
            "comments": "Related to PO-222",
        }
        config = {
            "extract_from_fields": ["notes", "comments"],
            "patterns": {"po_number": r"PO-\d+"},
            "store_in": {"po_number": "extracted_po"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["extracted_po"] == "PO-111"

    def test_preserves_original_fields(self):
        """With preserve_original=True, stores original field values."""
        record = {"description": "Asset tag AT-999"}
        config = {
            "extract_from_fields": ["description"],
            "patterns": {"asset_tag": r"AT-\d+"},
            "store_in": {"asset_tag": "extracted_tag"},
            "preserve_original": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["description_original"] == "Asset tag AT-999"
