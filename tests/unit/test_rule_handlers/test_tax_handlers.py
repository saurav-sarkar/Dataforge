"""
Unit tests for Tax Registration Rule Handlers
==============================================

Tests TaxIdNormalizationHandler and TaxIdValidationHandler from
services/rule_handlers/tax_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.tax_handlers import (
    TaxIdNormalizationHandler,
    TaxIdValidationHandler,
)


class TestTaxIdNormalizationHandler:
    """Tests for TaxIdNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = TaxIdNormalizationHandler()

    def test_strip_dashes_spaces_dots(self):
        """Strip default chars (space, dash, dot) and store original."""
        record = {"tax_registration_number": "12-34 567.89"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_before == "12-34 567.89"
        assert result.value_after == "123456789"
        assert record["tax_registration_original"] == "12-34 567.89"
        assert "tax_id_normalized" in result.transformations

    def test_empty_tax_id(self):
        """Empty tax ID returns success=False with zero confidence."""
        record = {"tax_registration_number": ""}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "Empty tax ID"
        assert result.confidence == 0.0

    def test_already_clean_no_change(self):
        """Tax ID with nothing to strip returns success=False."""
        record = {"tax_registration_number": "123456789"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "No formatting to strip"
        assert result.confidence == 100.0

    def test_flag_invalid_pattern(self):
        """When flag_invalid=True and never_auto_correct=True, invalid
        format sets tax_validation_status on the record."""
        record = {"tax_registration_number": "AB-CD-EFG"}
        config = {
            "patterns": {"EIN": r"^\d{9}$"},
            "flag_invalid": True,
            "never_auto_correct": True,
        }
        result = self.handler.execute(record, config)

        # Stripping produced "ABCDEFG" which does not match EIN pattern
        assert result.success is True
        assert record["tax_validation_status"] == "INVALID_FORMAT"
        assert "flagged_invalid" in result.transformations

    def test_custom_strip_chars(self):
        """Custom strip_chars list overrides the default set."""
        record = {"tax_registration_number": "12/34\\56"}
        config = {"strip_chars": ["/", "\\"]}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "123456"


class TestTaxIdValidationHandler:
    """Tests for TaxIdValidationHandler (ValidationRuleHandler).

    The base ValidationRuleHandler.execute() inverts _validate:
      _validate returns (True, msg)  --> result.success = False  (valid, no issue)
      _validate returns (False, msg) --> result.success = True   (found issue!)
    """

    def setup_method(self):
        self.handler = TaxIdValidationHandler()

    def test_valid_ein_pattern(self):
        """Valid 9-digit EIN matches pattern -> no issue found -> success=False."""
        record = {"tax_registration_number": "123456789"}
        config = {"patterns": {"EIN": r"^\d{9}$"}}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert result.metadata["is_valid"] is True
        assert "Valid EIN format" in result.message

    def test_invalid_format_flags_record(self):
        """Invalid format -> issue found -> success=True and flag stored."""
        record = {"tax_registration_number": "ABCDE"}
        config = {
            "patterns": {"EIN": r"^\d{9}$"},
            "on_invalid": "FLAG_AND_STORE",
            "flag_field": "tax_validation_status",
            "flag_value": "INVALID_FORMAT",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert record["tax_validation_status"] == "INVALID_FORMAT"

    def test_empty_tax_id_treated_as_valid(self):
        """Empty tax ID returns is_valid=True (nothing to validate) -> success=False."""
        record = {"tax_registration_number": ""}
        config = {"patterns": {"EIN": r"^\d{9}$"}}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True

    def test_store_reason(self):
        """store_reason=True persists a human-readable reason on the record."""
        record = {"tax_registration_number": "XYZ"}
        config = {
            "patterns": {"EIN": r"^\d{9}$"},
            "on_invalid": "FLAG_AND_STORE",
            "store_reason": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "tax_validation_reason" in record
        assert "XYZ" in record["tax_validation_reason"]

    def test_no_patterns_configured(self):
        """No patterns -> treat as valid -> success=False."""
        record = {"tax_registration_number": "123456789"}
        config = {"patterns": {}}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True
        assert "No patterns configured" in result.message
