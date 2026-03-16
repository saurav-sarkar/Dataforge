"""
Unit tests for Mapping Rule Handlers
=====================================

Tests CompletenessValidationHandler, ValueMappingHandler,
AssignmentValidationHandler, PrimaryDesignationHandler, and
StructuralCompletenessHandler from services/rule_handlers/mapping_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.mapping_handlers import (
    CompletenessValidationHandler,
    ValueMappingHandler,
    AssignmentValidationHandler,
    PrimaryDesignationHandler,
    StructuralCompletenessHandler,
)


# ---------------------------------------------------------------------------
# CompletenessValidationHandler
# ---------------------------------------------------------------------------

class TestCompletenessValidationHandler:
    """Tests for CompletenessValidationHandler (ValidationRuleHandler).

    The base ValidationRuleHandler.execute() inverts _validate:
      _validate returns (True, msg)  --> result.success = False  (valid, no issue)
      _validate returns (False, msg) --> result.success = True   (found issue!)
    """

    def setup_method(self):
        self.handler = CompletenessValidationHandler()

    def test_has_email_is_valid(self):
        """Record with email satisfies required_one_of -> valid -> success=False."""
        record = {"email": "a@b.com", "phone": ""}
        config = {"required_one_of": ["email", "phone"]}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert result.metadata["is_valid"] is True
        assert "present" in result.message

    def test_neither_email_nor_phone_is_invalid(self):
        """Record missing all fields in group -> issue found -> success=True."""
        record = {"email": "", "phone": None}
        config = {"required_one_of": ["email", "phone"]}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert result.metadata["is_valid"] is False
        assert "None of" in result.message

    def test_multiple_field_groups_with_min_required(self):
        """Multiple field_groups each with min_required threshold."""
        record = {
            "email": "a@b.com",
            "phone": "",
            "fax": "",
            "street": "123 Main",
            "city": "",
            "zip": "90210",
        }
        config = {
            "field_groups": [
                {"name": "contact", "fields": ["email", "phone", "fax"], "min_required": 2},
                {"name": "address", "fields": ["street", "city", "zip"], "min_required": 2},
            ]
        }
        result = self.handler.execute(record, config)

        # contact group: only email filled (1 < 2) -> issue
        # address group: street + zip filled (2 >= 2) -> ok
        assert result.success is True  # found issue
        assert result.value_after == "INVALID"
        assert "contact" in result.message
        assert "address" not in result.message

    def test_no_fields_configured_is_valid(self):
        """Empty config (no required_one_of, no field_groups) -> valid -> success=False."""
        record = {"name": "Test"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True
        assert "No fields configured" in result.message


# ---------------------------------------------------------------------------
# ValueMappingHandler
# ---------------------------------------------------------------------------

class TestValueMappingHandler:
    """Tests for ValueMappingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = ValueMappingHandler()

    def test_exact_case_insensitive_match(self):
        """'full_time' matches 'FULL_TIME' key case-insensitively -> mapped to 'FT'."""
        record = {"employment_type": "full_time"}
        config = {
            "source_field": "employment_type",
            "target_field": "fusion_emp_type",
            "mapping": {"FULL_TIME": "FT", "PART_TIME": "PT"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "FT"
        assert record["fusion_emp_type"] == "FT"
        assert "value_mapped" in result.transformations

    def test_no_mapping_found_returns_failure(self):
        """Unknown value with no fuzzy match and flag_unmapped=False -> success=False."""
        record = {"employment_type": "CONTRACTOR"}
        config = {
            "source_field": "employment_type",
            "target_field": "fusion_emp_type",
            "mapping": {"FULL_TIME": "FT", "PART_TIME": "PT"},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert "No mapping" in result.message

    def test_flag_unmapped_sets_status_field(self):
        """flag_unmapped=True writes UNMAPPED status and returns flagged_unmapped."""
        record = {"employment_type": "FREELANCE"}
        config = {
            "source_field": "employment_type",
            "target_field": "fusion_emp_type",
            "mapping": {"FULL_TIME": "FT"},
            "flag_unmapped": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["fusion_emp_type_status"] == "UNMAPPED"
        assert "flagged_unmapped" in result.transformations
        assert result.metadata["unmapped_value"] == "FREELANCE"

    def test_fuzzy_match_finds_close_match(self):
        """fuzzy_match=True maps 'ful_time' (typo) to 'FT' via SequenceMatcher."""
        record = {"employment_type": "ful_time"}
        config = {
            "source_field": "employment_type",
            "target_field": "fusion_emp_type",
            "mapping": {"FULL_TIME": "FT", "PART_TIME": "PT"},
            "fuzzy_match": True,
            "threshold": 0.7,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "FT"
        assert record["fusion_emp_type"] == "FT"

    def test_empty_source_field_returns_failure(self):
        """Empty source value -> success=False with zero confidence."""
        record = {"employment_type": ""}
        config = {
            "source_field": "employment_type",
            "target_field": "fusion_emp_type",
            "mapping": {"FULL_TIME": "FT"},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0
        assert "Empty source field" in result.message


# ---------------------------------------------------------------------------
# AssignmentValidationHandler
# ---------------------------------------------------------------------------

class TestAssignmentValidationHandler:
    """Tests for AssignmentValidationHandler (ValidationRuleHandler).

    Same inverted success semantics as CompletenessValidationHandler.
    """

    def setup_method(self):
        self.handler = AssignmentValidationHandler()

    def test_all_required_fields_present_is_valid(self):
        """All required fields filled -> valid -> success=False."""
        record = {
            "legal_employer": "Acme Corp",
            "business_unit": "Sales",
            "department": "Outbound",
        }
        config = {
            "required_fields": ["legal_employer", "business_unit", "department"],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert result.metadata["is_valid"] is True
        assert "complete" in result.message

    def test_missing_field_is_invalid(self):
        """Missing required field -> issue found -> success=True."""
        record = {
            "legal_employer": "Acme Corp",
            "business_unit": "",
            "department": None,
        }
        config = {
            "required_fields": ["legal_employer", "business_unit", "department"],
            "flag_incomplete": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert record["assignment_status"] == "INCOMPLETE"
        assert "business_unit" in record["missing_fields"]
        assert "department" in record["missing_fields"]

    def test_non_primary_with_check_primary_skipped(self):
        """Non-primary assignment with check_primary=True -> skipped as valid -> success=False."""
        record = {
            "is_primary_assignment": False,
            "legal_employer": "",
            "business_unit": "",
        }
        config = {
            "required_fields": ["legal_employer", "business_unit"],
            "check_primary": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata["is_valid"] is True
        assert "Non-primary" in result.message


# ---------------------------------------------------------------------------
# PrimaryDesignationHandler
# ---------------------------------------------------------------------------

class TestPrimaryDesignationHandler:
    """Tests for PrimaryDesignationHandler (TransformationRuleHandler, supports_batch)."""

    def setup_method(self):
        self.handler = PrimaryDesignationHandler()

    def test_supports_batch_flag(self):
        """Handler declares supports_batch = True."""
        assert self.handler.supports_batch is True

    def test_single_record_primary_present(self):
        """Single record with is_primary=True -> success=True."""
        record = {"is_primary": True}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.confidence == 100.0
        assert "present" in result.message

    def test_single_record_primary_none_flagged(self):
        """Single record with is_primary=None -> flagged NEEDS_REVIEW -> success=False."""
        record = {"is_primary": None}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["primary_status"] == "NEEDS_REVIEW"
        assert "flagged_for_review" in result.transformations
        assert result.confidence == 50.0

    def test_batch_one_primary_per_group_all_ok(self):
        """Batch: exactly one primary per group -> all OK."""
        records = [
            {"parent_entity_id": "P1", "role": "billing", "is_primary": True},
            {"parent_entity_id": "P1", "role": "billing", "is_primary": False},
        ]
        config = {}
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert all(r.success is True for r in results)
        assert records[0]["primary_status"] == "OK"
        assert records[1]["primary_status"] == "OK"

    def test_batch_no_primary_flagged(self):
        """Batch: no primary in group -> all flagged NO_PRIMARY."""
        records = [
            {"parent_entity_id": "P1", "role": "billing", "is_primary": False},
            {"parent_entity_id": "P1", "role": "billing", "is_primary": False},
        ]
        config = {}
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert all(r.success is False for r in results)
        assert records[0]["primary_status"] == "NO_PRIMARY"
        assert records[1]["primary_status"] == "NO_PRIMARY"
        assert "flagged_no_primary" in results[0].transformations

    def test_batch_multiple_primaries_first_kept_others_demoted(self):
        """Batch: two primaries -> first kept as PRIMARY, second DEMOTED."""
        records = [
            {"parent_entity_id": "P1", "role": "billing", "is_primary": True},
            {"parent_entity_id": "P1", "role": "billing", "is_primary": True},
            {"parent_entity_id": "P1", "role": "billing", "is_primary": False},
        ]
        config = {}
        results = self.handler.execute_batch(records, config)

        assert len(results) == 3

        # First primary kept
        assert records[0]["primary_status"] == "PRIMARY"
        assert results[0].success is True
        assert results[0].value_after == "PRIMARY"

        # Second primary demoted
        assert records[1]["primary_status"] == "DEMOTED"
        assert records[1]["is_primary"] is False
        assert results[1].value_after == "DEMOTED"
        assert "primary_demoted" in results[1].transformations

        # Non-primary resolved as OK
        assert records[2]["primary_status"] == "OK"
        assert results[2].success is True


# ---------------------------------------------------------------------------
# StructuralCompletenessHandler
# ---------------------------------------------------------------------------

class TestStructuralCompletenessHandler:
    """Tests for StructuralCompletenessHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = StructuralCompletenessHandler()

    def test_sufficient_tasks_passes(self):
        """Record with enough tasks -> valid -> success=False."""
        record = {"task_numbers": ["T001", "T002", "T003"]}
        config = {
            "require_min_tasks": 2,
            "task_list_field": "task_numbers",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["structural_status"] == "COMPLETE"

    def test_insufficient_tasks_fails(self):
        """Record with too few tasks -> issue found -> success=True."""
        record = {"task_numbers": []}
        config = {
            "require_min_tasks": 1,
            "task_list_field": "task_numbers",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert record["structural_status"] == "INCOMPLETE"

    def test_top_level_task_pattern_required(self):
        """With require_top_level_task, checks for pattern match."""
        record = {"task_numbers": ["SUBTASK-A", "SUBTASK-B"]}
        config = {
            "require_min_tasks": 1,
            "require_top_level_task": True,
            "top_level_pattern": r"^T\d+$",
            "task_list_field": "task_numbers",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "top-level task" in result.message.lower() or "No top-level" in result.message
