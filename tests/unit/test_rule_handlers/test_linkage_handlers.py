"""
Unit tests for Record Linkage Rule Handlers
=============================================

Tests RecordLinkageHandler from services/rule_handlers/linkage_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.linkage_handlers import (
    RecordLinkageHandler,
)


class TestRecordLinkageHandler:
    """Tests for RecordLinkageHandler (EnrichmentRuleHandler, supports_batch)."""

    def setup_method(self):
        self.handler = RecordLinkageHandler()

    def test_supports_batch_flag(self):
        """Handler declares supports_batch = True."""
        assert self.handler.supports_batch is True

    def test_links_to_best_candidate(self):
        """Links to the highest-scoring candidate above threshold."""
        record = {
            "account_name": "Acme Corporation",
            "match_candidates": [
                {"id": "CUST-001", "name": "Acme Corp"},
                {"id": "CUST-002", "name": "Beta Inc"},
                {"id": "CUST-003", "name": "Acme Corp Ltd"},
            ],
        }
        config = {
            "match_fields": [
                {"source": "account_name", "target": "name", "weight": 1.0},
            ],
            "threshold": 0.7,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["linked_entity_id"] in ("CUST-001", "CUST-003")
        assert record["link_confidence"] > 0.7
        assert "record_linked" in result.transformations

    def test_no_match_above_threshold(self):
        """No candidates above threshold -> NO_MATCH."""
        record = {
            "account_name": "Completely Different Name",
            "match_candidates": [
                {"id": "CUST-001", "name": "Acme Corp"},
                {"id": "CUST-002", "name": "Beta Inc"},
            ],
        }
        config = {
            "match_fields": [
                {"source": "account_name", "target": "name", "weight": 1.0},
            ],
            "threshold": 0.9,
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["linked_entity_id"] is None

    def test_no_candidates_returns_failure(self):
        """Empty candidates list returns failure."""
        record = {"account_name": "Test", "match_candidates": []}
        config = {
            "match_fields": [{"source": "account_name", "target": "name", "weight": 1.0}],
            "threshold": 0.8,
        }
        result = self.handler.execute(record, config)

        assert result.success is False

    def test_flag_all_strategy_stores_multiple_matches(self):
        """multi_match_strategy='flag_all' stores all matching candidates."""
        record = {
            "account_name": "Acme Corp",
            "match_candidates": [
                {"id": "CUST-001", "name": "Acme Corp"},
                {"id": "CUST-003", "name": "Acme Corp Ltd"},
            ],
        }
        config = {
            "match_fields": [
                {"source": "account_name", "target": "name", "weight": 1.0},
            ],
            "threshold": 0.7,
            "multi_match_strategy": "flag_all",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["linked_entity_id"] == "MULTIPLE_MATCHES"
        assert len(record["link_matches"]) >= 1

    def test_batch_distributes_shared_candidates(self):
        """Batch mode distributes shared_candidates to all records."""
        records = [
            {"account_name": "Acme Corp"},
            {"account_name": "Beta Inc"},
        ]
        shared_candidates = [
            {"id": "CUST-001", "name": "Acme Corp"},
            {"id": "CUST-002", "name": "Beta Inc"},
        ]
        config = {
            "match_fields": [
                {"source": "account_name", "target": "name", "weight": 1.0},
            ],
            "threshold": 0.8,
            "shared_candidates": shared_candidates,
        }
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        # Both should find exact matches via shared candidates
        linked = [r for r in results if r.success]
        assert len(linked) == 2
