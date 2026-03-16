"""
Unit tests for Duplicate Detection Rule Handlers
==================================================

Tests DuplicateDetectionHandler from
services/rule_handlers/dedup_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.dedup_handlers import DuplicateDetectionHandler


class TestDuplicateDetectionHandler:
    """Tests for DuplicateDetectionHandler (RuleHandler with batch support)."""

    def setup_method(self):
        self.handler = DuplicateDetectionHandler()

    # ------------------------------------------------------------------
    # Constructor / class attributes
    # ------------------------------------------------------------------

    def test_init_no_args(self):
        """Handler initialises with no arguments."""
        handler = DuplicateDetectionHandler()
        assert handler.rule_code == "DEDUP"
        assert handler.rule_name == "Duplicate Detection"

    def test_supports_batch(self):
        """Class-level flag advertises batch support."""
        assert self.handler.supports_batch is True

    # ------------------------------------------------------------------
    # Single-record mode  (execute)
    # ------------------------------------------------------------------

    def test_single_mode_fields_populated_ready(self):
        """When all dedup fields are populated the record is READY."""
        record = {"name": "Acme Corp", "city": "Chicago"}
        config = {"match_fields": ["name", "city"]}

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "READY"
        assert "2/2" in result.message
        assert result.confidence == 100.0
        assert "dedup_ready" in result.transformations

    def test_single_mode_no_fields_insufficient_data(self):
        """When no dedup fields are populated the result is INSUFFICIENT_DATA."""
        record = {"name": "", "city": ""}
        config = {"match_fields": ["name", "city"]}

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "INSUFFICIENT_DATA"
        assert result.confidence == 0.0

    def test_single_mode_weighted_fields_fallback(self):
        """When match_fields is absent, field names fall back to weighted_fields."""
        record = {"company_name": "Test Inc"}
        config = {
            "weighted_fields": [
                {"field": "company_name", "weight": 0.6},
                {"field": "tax_id", "weight": 0.4},
            ]
        }

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "READY"
        assert "1/2" in result.message

    # ------------------------------------------------------------------
    # Batch mode  (execute_batch)
    # ------------------------------------------------------------------

    def test_batch_identical_records_flagged_duplicate(self):
        """Two identical records should both be flagged POTENTIAL_DUPLICATE."""
        records = [
            {"entity_name_clean": "ACME CORP"},
            {"entity_name_clean": "ACME CORP"},
        ]
        config = {"match_fields": ["entity_name_clean"], "threshold": 0.8}

        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert results[0].success is False
        assert results[0].value_after == "POTENTIAL_DUPLICATE"
        assert results[1].success is False
        assert results[1].value_after == "POTENTIAL_DUPLICATE"
        assert results[0].metadata["match_score"] >= 0.8

    def test_batch_different_records_unique(self):
        """Two completely different records should both be UNIQUE."""
        records = [
            {"entity_name_clean": "ACME CORP"},
            {"entity_name_clean": "ZEBRA INDUSTRIES"},
        ]
        config = {"match_fields": ["entity_name_clean"], "threshold": 0.8}

        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert results[0].success is True
        assert results[0].value_after == "UNIQUE"
        assert results[1].success is True
        assert results[1].value_after == "UNIQUE"

    def test_batch_threshold_high_similar_names_not_flagged(self):
        """With threshold=0.9, similar-but-not-identical names stay UNIQUE."""
        records = [
            {"entity_name_clean": "ACME CORPORATION"},
            {"entity_name_clean": "ACME CORP"},
        ]
        config = {"match_fields": ["entity_name_clean"], "threshold": 0.95}

        results = self.handler.execute_batch(records, config)

        # SequenceMatcher ratio for "ACME CORPORATION" vs "ACME CORP" < 0.95
        assert results[0].value_after == "UNIQUE"
        assert results[1].value_after == "UNIQUE"

    def test_batch_weighted_fields_different_weights(self):
        """Weighted fields with asymmetric weights affect overall score."""
        records = [
            {"name": "Alpha Inc", "city": "New York"},
            {"name": "Alpha Inc", "city": "Los Angeles"},
        ]
        # Name carries high weight, city carries low weight.
        # Name is identical so high-weight portion scores 1.0.
        config = {
            "weighted_fields": [
                {"field": "name", "weight": 0.9},
                {"field": "city", "weight": 0.1},
            ],
            "threshold": 0.8,
        }

        results = self.handler.execute_batch(records, config)

        # Name match (1.0 * 0.9) + city partial match (*0.1) should exceed 0.8
        assert results[0].value_after == "POTENTIAL_DUPLICATE"
        assert results[1].value_after == "POTENTIAL_DUPLICATE"

    def test_batch_weighted_fields_low_name_weight(self):
        """When the mismatching field has dominant weight, records stay UNIQUE."""
        records = [
            {"name": "Alpha Inc", "city": "New York"},
            {"name": "Alpha Inc", "city": "Los Angeles"},
        ]
        # City carries high weight this time and differs significantly.
        config = {
            "weighted_fields": [
                {"field": "name", "weight": 0.1},
                {"field": "city", "weight": 0.9},
            ],
            "threshold": 0.8,
        }

        results = self.handler.execute_batch(records, config)

        # Name match (1.0 * 0.1) + city partial match (low * 0.9) < 0.8
        assert results[0].value_after == "UNIQUE"
        assert results[1].value_after == "UNIQUE"
