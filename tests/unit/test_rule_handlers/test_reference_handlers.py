"""
Unit tests for Reference Validation Rule Handlers
===================================================

Tests ReferenceValidationHandler from
services/rule_handlers/reference_handlers.py.

Pure logic tests -- no database fixtures required.

Note on the ValidationRuleHandler inversion:
    _validate returns (True, msg)  --> result.success = False  (valid, no issue)
    _validate returns (False, msg) --> result.success = True   (found issue!)
"""

import pytest
from services.rule_handlers.reference_handlers import ReferenceValidationHandler


class TestReferenceValidationHandler:
    """Tests for ReferenceValidationHandler (ValidationRuleHandler)."""

    def setup_method(self):
        self.handler = ReferenceValidationHandler()

    # ------------------------------------------------------------------
    # Constructor
    # ------------------------------------------------------------------

    def test_init_no_args(self):
        """Handler initialises with no arguments."""
        handler = ReferenceValidationHandler()
        assert handler.rule_code == "REF_VALID"
        assert handler.rule_name == "Reference Validation"

    # ------------------------------------------------------------------
    # Single-field validation (simple mode)
    # ------------------------------------------------------------------

    def test_value_in_valid_set_is_valid(self):
        """Value present in the valid set -> is_valid=True -> success=False."""
        record = {"department": "Finance"}
        config = {
            "field": "department",
            "valid_values": ["Finance", "HR", "Engineering"],
        }

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert result.metadata["is_valid"] is True

    def test_value_not_in_valid_set_is_invalid(self):
        """Value NOT in the valid set -> is_valid=False -> success=True."""
        record = {"department": "Wizardry"}
        config = {
            "field": "department",
            "valid_values": ["Finance", "HR", "Engineering"],
        }

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert result.metadata["is_valid"] is False

    def test_case_insensitive_match_default(self):
        """By default (case_sensitive=False) matching is case-insensitive."""
        record = {"department": "finance"}
        config = {
            "validations": [
                {
                    "field": "department",
                    "valid_values": ["Finance", "HR"],
                    "case_sensitive": False,
                }
            ]
        }

        result = self.handler.execute(record, config)

        # "finance".upper() == "FINANCE" which is in the set
        assert result.success is False
        assert result.metadata["is_valid"] is True

    def test_case_sensitive_match_fails_wrong_case(self):
        """When case_sensitive=True, wrong case is rejected."""
        record = {"department": "finance"}
        config = {
            "validations": [
                {
                    "field": "department",
                    "valid_values": ["Finance", "HR"],
                    "case_sensitive": True,
                }
            ]
        }

        result = self.handler.execute(record, config)

        # "finance" != "Finance" in case-sensitive mode
        assert result.success is True
        assert result.value_after == "INVALID"

    def test_required_empty_field_flagged(self):
        """An empty required field is flagged as an issue."""
        record = {"department": ""}
        config = {
            "validations": [
                {
                    "field": "department",
                    "valid_values": ["Finance", "HR"],
                    "required": True,
                }
            ]
        }

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert "empty (required)" in result.message

    def test_optional_empty_field_passes(self):
        """An empty non-required field is silently skipped (valid)."""
        record = {"department": ""}
        config = {
            "validations": [
                {
                    "field": "department",
                    "valid_values": ["Finance", "HR"],
                    "required": False,
                }
            ]
        }

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True

    # ------------------------------------------------------------------
    # Multiple validations
    # ------------------------------------------------------------------

    def test_multiple_validations_some_fail(self):
        """When multiple validations are configured and some fail,
        the record is flagged INVALID with combined issues."""
        record = {"department": "Finance", "job_level": "Z99"}
        config = {
            "validations": [
                {
                    "field": "department",
                    "valid_values": ["Finance", "HR"],
                },
                {
                    "field": "job_level",
                    "valid_values": ["L1", "L2", "L3"],
                },
            ]
        }

        result = self.handler.execute(record, config)

        # department is valid, job_level is not -> overall invalid
        assert result.success is True
        assert result.value_after == "INVALID"
        assert "job_level" in result.message
        assert record["reference_validation_status"] == "INVALID_REFERENCE"
        assert len(record["reference_issues"]) == 1

    def test_multiple_validations_all_pass(self):
        """When every field matches the reference data the record is VALID."""
        record = {"department": "HR", "job_level": "L2"}
        config = {
            "validations": [
                {"field": "department", "valid_values": ["Finance", "HR"]},
                {"field": "job_level", "valid_values": ["L1", "L2", "L3"]},
            ]
        }

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"

    def test_no_validations_configured_passes(self):
        """No reference validations configured -> treated as valid."""
        record = {"department": "Anything"}
        config = {}

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True
        assert "No reference validations configured" in result.message
