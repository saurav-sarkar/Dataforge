"""
Unit tests for Bank & Payment Rule Handlers
=============================================

Tests BankFieldSeparationHandler and BankValidationHandler from
services/rule_handlers/bank_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.bank_handlers import (
    BankFieldSeparationHandler,
    BankValidationHandler,
)


class TestBankFieldSeparationHandler:
    """Tests for BankFieldSeparationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = BankFieldSeparationHandler()

    def test_extract_iban_and_bic(self):
        """Extract IBAN and BIC from combined bank details string."""
        record = {"bank_details": "IBAN: DE89370400440532013000, BIC: COBADEFFXXX"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["iban"] == "DE89370400440532013000"
        assert record["bic_swift"] == "COBADEFFXXX"
        assert "iban_extracted" in result.transformations
        assert "bic_extracted" in result.transformations
        assert result.confidence == 90.0

    def test_extract_routing_number(self):
        """Extract US routing number from ABA-labeled text."""
        record = {"bank_details": "ABA routing: 021000021"}
        config = {"extract_iban": False, "extract_bic": False, "extract_ifsc": False}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["routing_number"] == "021000021"
        assert "routing_extracted" in result.transformations

    def test_extract_ifsc_code(self):
        """Extract Indian IFSC code from labeled text."""
        record = {"bank_details": "IFSC: SBIN0001234"}
        config = {"extract_iban": False, "extract_bic": False, "extract_routing": False}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["ifsc_code"] == "SBIN0001234"
        assert "ifsc_extracted" in result.transformations

    def test_empty_bank_details(self):
        """Empty bank_details returns success=False with zero confidence."""
        record = {"bank_details": ""}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "No bank details to parse"
        assert result.confidence == 0.0

    def test_no_codes_found_in_text(self):
        """Text with no recognisable bank codes returns success=False."""
        record = {"bank_details": "pay to acct 12345"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.message == "No bank codes found in text"
        assert result.confidence == 30.0

    def test_normalize_iban_strips_spaces(self):
        """normalize_iban=True (default) strips spaces from extracted IBAN."""
        record = {"bank_details": "IBAN: DE89 3704 0044 0532 0130 00"}
        config = {"normalize_iban": True}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert " " not in record["iban"]
        assert record["iban"] == "DE89370400440532013000"

    def test_custom_source_field(self):
        """source_field config overrides the default 'bank_details' key."""
        record = {"payment_info": "IBAN: GB29NWBK60161331926819"}
        config = {"source_field": "payment_info"}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["iban"] == "GB29NWBK60161331926819"


class TestBankValidationHandler:
    """Tests for BankValidationHandler (ValidationRuleHandler).

    The base ValidationRuleHandler.execute() inverts _validate:
      _validate returns (True, msg)  --> result.success = False  (valid, no issue)
      _validate returns (False, msg) --> result.success = True   (found issue!)
    """

    def setup_method(self):
        self.handler = BankValidationHandler()

    def test_valid_iban_length(self):
        """Valid IBAN (DE, 22 chars) passes -> no issue -> success=False."""
        record = {"iban": "DE89370400440532013000"}
        config = {"iban_length_by_country": {"DE": 22}}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert result.metadata["is_valid"] is True

    def test_wrong_iban_length(self):
        """Wrong IBAN length -> issue found -> success=True."""
        record = {"iban": "DE8937040044053201"}  # 18 chars, expected 22
        config = {"iban_length_by_country": {"DE": 22}}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert result.metadata["is_valid"] is False
        assert "IBAN length" in result.message

    def test_invalid_ifsc_pattern_flagged(self):
        """Invalid IFSC pattern -> issue found -> success=True, record flagged."""
        record = {"ifsc_code": "INVALID123"}
        config = {"flag_invalid": True}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["bank_validation_status"] == "INVALID"
        assert any("IFSC" in issue for issue in record["bank_validation_issues"])

    def test_missing_required_bank_field(self):
        """Missing required bank field -> issue found -> success=True."""
        record = {"iban": "DE89370400440532013000"}
        config = {"required_fields": ["iban", "bic_swift"]}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "Missing required bank field: bic_swift" in result.message

    def test_valid_routing_number(self):
        """Valid 9-digit routing number passes pattern check -> no issue -> success=False."""
        record = {"routing_number": "021000021"}
        config = {"routing_pattern": r"^\d{9}$"}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True
        assert result.message == "Bank details are valid"
