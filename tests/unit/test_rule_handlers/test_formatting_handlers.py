"""
Unit tests for Date & Numeric Formatting Rule Handlers
=======================================================

Tests DateNormalizationHandler and NumericNormalizationHandler from
services/rule_handlers/formatting_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.formatting_handlers import (
    DateNormalizationHandler,
    NumericNormalizationHandler,
)


class TestDateNormalizationHandler:
    """Tests for DateNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = DateNormalizationHandler()

    def test_yyyy_mm_dd_to_mm_dd_yyyy(self):
        """Convert ISO date 2024-01-15 to MM/DD/YYYY target format."""
        record = {"hire_date": "2024-01-15"}
        config = {
            "apply_to_fields": ["hire_date"],
            "target_format": "MM/DD/YYYY",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["hire_date"] == "01/15/2024"
        assert "dates_normalized" in result.transformations
        assert result.metadata["fields_changed"] == ["hire_date"]

    def test_dd_slash_mm_yyyy_to_mm_dd_yyyy(self):
        """Convert DD/MM/YYYY input to MM/DD/YYYY target format."""
        record = {"start_date": "15/01/2024"}
        config = {
            "apply_to_fields": ["start_date"],
            "target_format": "MM/DD/YYYY",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["start_date"] == "01/15/2024"
        assert result.confidence == 100.0

    def test_multiple_fields_normalized(self):
        """Normalize multiple date fields in a single execute call."""
        record = {
            "hire_date": "2024-01-15",
            "termination_date": "2024-06-30",
        }
        config = {
            "apply_to_fields": ["hire_date", "termination_date"],
            "target_format": "MM/DD/YYYY",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["hire_date"] == "01/15/2024"
        assert record["termination_date"] == "06/30/2024"
        assert len(result.metadata["fields_changed"]) == 2
        assert "2 fields" in result.value_before

    def test_no_fields_configured_returns_failure(self):
        """Empty apply_to_fields yields success=False with zero confidence."""
        record = {"hire_date": "2024-01-15"}
        config = {"apply_to_fields": [], "target_format": "MM/DD/YYYY"}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "No fields configured"
        assert result.confidence == 0.0

    def test_empty_field_value_skipped(self):
        """Blank/empty field values are silently skipped."""
        record = {"hire_date": "", "start_date": "2024-03-10"}
        config = {
            "apply_to_fields": ["hire_date", "start_date"],
            "target_format": "MM/DD/YYYY",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["hire_date"] == ""  # unchanged
        assert record["start_date"] == "03/10/2024"
        assert result.metadata["fields_changed"] == ["start_date"]

    def test_already_in_target_format_returns_no_normalization(self):
        """Date already in target format results in success=False, no change."""
        record = {"hire_date": "01/15/2024"}
        config = {
            "apply_to_fields": ["hire_date"],
            "target_format": "MM/DD/YYYY",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "No dates needed normalization"
        assert record["hire_date"] == "01/15/2024"


class TestNumericNormalizationHandler:
    """Tests for NumericNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = NumericNormalizationHandler()

    def test_normalize_float_string(self):
        """String '0.7500' is parsed and normalized to 0.75 (string repr changes)."""
        record = {"fte": "0.7500"}
        config = {"field": "fte", "min_value": 0.0, "max_value": 1.0}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fte"] == 0.75
        assert "numeric_normalized" in result.transformations

    def test_percentage_parsed_to_decimal(self):
        """Percentage string '50%' is converted to 0.5."""
        record = {"fte": "50%"}
        config = {"field": "fte", "min_value": 0.0, "max_value": 1.0}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fte"] == 0.5

    def test_out_of_range_flagged(self):
        """Value 1.5 exceeding max_value=1.0 is flagged OUT_OF_RANGE."""
        record = {"fte": 1.5}
        config = {"field": "fte", "min_value": 0.0, "max_value": 1.0}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record.get("fte_validation_status") == "OUT_OF_RANGE"
        assert "flagged_out_of_range" in result.transformations
        assert "outside range" in result.message

    def test_none_value_with_default_by_worker_type(self):
        """None value + worker_type='FULL_TIME' applies default from config."""
        record = {"fte": None, "worker_type": "FULL_TIME"}
        config = {
            "field": "fte",
            "min_value": 0.0,
            "max_value": 1.0,
            "defaults": {"FULL_TIME": 1.0, "PART_TIME": 0.5},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fte"] == 1.0
        assert "default_applied" in result.transformations
        assert result.metadata["worker_type"] == "FULL_TIME"

    def test_unparseable_string_returns_failure(self):
        """Non-numeric string 'abc' without a default yields success=False."""
        record = {"fte": "abc"}
        config = {"field": "fte", "min_value": 0.0, "max_value": 1.0}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert "Cannot parse numeric value" in result.message
        assert result.confidence == 0.0

    def test_already_normalized_value(self):
        """Value that equals its normalized form returns success=False."""
        record = {"fte": 0.75}
        config = {"field": "fte", "min_value": 0.0, "max_value": 1.0}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "Value already normalized"
        assert result.confidence == 100.0
