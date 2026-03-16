"""
Unit tests for GL / Chart of Accounts Rule Handlers
=====================================================

Tests SegmentFormattingHandler and MappingCardinalityHandler from
services/rule_handlers/gl_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.gl_handlers import (
    SegmentFormattingHandler,
    MappingCardinalityHandler,
)


# ---------------------------------------------------------------------------
# SegmentFormattingHandler
# ---------------------------------------------------------------------------

class TestSegmentFormattingHandler:
    """Tests for SegmentFormattingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = SegmentFormattingHandler()

    def test_trim_and_collapse_whitespace(self):
        """Whitespace is trimmed and collapsed in segment fields."""
        record = {"segment1": "  ACCT  100 ", "segment2": "DEPT   200"}
        config = {
            "segment_fields": ["segment1", "segment2"],
            "operation": "collapse_whitespace",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["segment1"] == "ACCT 100"
        assert record["segment2"] == "DEPT 200"

    def test_uppercase_conversion(self):
        """Segment values are converted to uppercase."""
        record = {"segment1": "acct-100", "segment2": "Dept-200"}
        config = {
            "segment_fields": ["segment1", "segment2"],
            "operation": "convert",
            "convert": "UPPER",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["segment1"] == "ACCT-100"
        assert record["segment2"] == "DEPT-200"

    def test_pad_left_to_target_length(self):
        """Short segment values are left-padded to target length."""
        record = {"segment1": "42"}
        config = {
            "segment_fields": ["segment1"],
            "operation": "pad",
            "target_length": 6,
            "pad_character": "0",
            "pad_side": "left",
            "trim_if_longer": False,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["segment1"] == "000042"


# ---------------------------------------------------------------------------
# MappingCardinalityHandler
# ---------------------------------------------------------------------------

class TestMappingCardinalityHandler:
    """Tests for MappingCardinalityHandler (ValidationRuleHandler, batch).

    Inverted success semantics for ValidationRuleHandler:
    _validate(True) -> result.success=False (valid = no issue found).
    """

    def setup_method(self):
        self.handler = MappingCardinalityHandler()

    def test_one_to_one_mapping_valid(self):
        """Each source maps to exactly one target -> ONE_TO_ONE."""
        records = [
            {"legacy_account": "1000", "fusion_account": "A100"},
            {"legacy_account": "2000", "fusion_account": "A200"},
        ]
        config = {"flag_field": "cardinality_status"}
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert all(r.success is False for r in results)  # valid = no issue
        assert records[0]["cardinality_status"] == "ONE_TO_ONE"

    def test_one_to_many_flagged_when_not_allowed(self):
        """One source mapping to multiple targets flagged when 1:N not allowed."""
        records = [
            {"legacy_account": "1000", "fusion_account": "A100"},
            {"legacy_account": "1000", "fusion_account": "A200"},
        ]
        config = {
            "flag_field": "cardinality_status",
            "allow_one_to_many": False,
        }
        results = self.handler.execute_batch(records, config)

        assert all(r.success is True for r in results)  # issue found
        assert records[0]["cardinality_status"] == "ONE_TO_MANY_FLAGGED"

    def test_many_to_many_blocked(self):
        """M:N mapping blocked by default."""
        records = [
            {"legacy_account": "1000", "fusion_account": "A100"},
            {"legacy_account": "1000", "fusion_account": "A200"},
            {"legacy_account": "2000", "fusion_account": "A100"},
        ]
        config = {
            "flag_field": "cardinality_status",
            "block_many_to_many": True,
        }
        results = self.handler.execute_batch(records, config)

        # The record mapping 2000->A100 where A100 also maps from 1000
        blocked = [r for r in results if "MANY_TO_MANY" in r.value_after]
        assert len(blocked) > 0
