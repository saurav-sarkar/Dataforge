"""
Unit tests for Lookup Rule Handlers
=====================================

Tests LookupReplacementHandler, UomConversionValidationHandler,
CrossReferenceAssignmentHandler, CrossOpcoAlignmentHandler,
LookupMappingHandler, and FieldPresenceValidationHandler from
services/rule_handlers/lookup_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.lookup_handlers import (
    LookupReplacementHandler,
    UomConversionValidationHandler,
    CrossReferenceAssignmentHandler,
    CrossOpcoAlignmentHandler,
    LookupMappingHandler,
    FieldPresenceValidationHandler,
)


# ---------------------------------------------------------------------------
# LookupReplacementHandler
# ---------------------------------------------------------------------------

class TestLookupReplacementHandler:
    """Tests for LookupReplacementHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = LookupReplacementHandler()

    def test_case_insensitive_lookup_match(self):
        """Case-insensitive lookup maps 'each' to 'EA'."""
        record = {"uom": "each"}
        config = {
            "source_field": "uom",
            "target_field": "fusion_uom",
            "mapping": {"EACH": "EA", "KILOGRAM": "KG", "LITER": "LT"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fusion_uom"] == "EA"
        assert record["uom_original"] == "each"
        assert "lookup_replaced" in result.transformations

    def test_opco_aware_lookup_uses_opco_key_first(self):
        """OpCo-aware lookup tries '{opco}:{value}' first."""
        record = {"uom": "box", "opco_code": "US01"}
        config = {
            "source_field": "uom",
            "target_field": "fusion_uom",
            "mapping": {"us01:box": "BX12", "box": "BX"},
            "opco_aware": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fusion_uom"] == "BX12"

    def test_unmapped_value_flagged(self):
        """Unmapped value with flag_unmapped=True sets status field."""
        record = {"uom": "barrel"}
        config = {
            "source_field": "uom",
            "target_field": "fusion_uom",
            "mapping": {"EACH": "EA"},
            "flag_unmapped": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["fusion_uom_status"] == "UNMAPPED"

    def test_empty_source_returns_failure(self):
        """Empty source value returns failure."""
        record = {"uom": ""}
        config = {
            "source_field": "uom",
            "target_field": "fusion_uom",
            "mapping": {"EACH": "EA"},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0


# ---------------------------------------------------------------------------
# UomConversionValidationHandler
# ---------------------------------------------------------------------------

class TestUomConversionValidationHandler:
    """Tests for UomConversionValidationHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = UomConversionValidationHandler()

    def test_valid_conversion_pair(self):
        """Valid UOM pair with positive rate -> valid -> success=False."""
        record = {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.205}
        config = {
            "valid_conversions": {"KG": ["LB", "OZ", "G"]},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"

    def test_invalid_conversion_pair(self):
        """Invalid UOM pair -> issue found -> success=True."""
        record = {"primary_uom": "KG", "secondary_uom": "LITER", "conversion_rate": 1.0}
        config = {
            "valid_conversions": {"KG": ["LB", "OZ", "G"]},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert "Invalid conversion" in result.message

    def test_zero_rate_fails(self):
        """Conversion rate of 0 -> invalid."""
        record = {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 0}
        config = {"valid_conversions": {"KG": ["LB"]}}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "must be > 0" in result.message

    def test_batch_detects_rate_conflict(self):
        """Batch mode detects conflicting conversion rates across OpCos."""
        records = [
            {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.205},
            {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.200},
            {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.500},
        ]
        config = {
            "detect_conflicts": True,
            "tolerance": 0.01,
        }
        results = self.handler.execute_batch(records, config)

        assert len(results) == 3
        # Range is 2.5 - 2.2 = 0.3 > 0.01 tolerance -> conflict
        assert any(r.value_after == "INVALID" for r in results)
        assert records[0].get("uom_conflict_status") == "CONFLICT"

    def test_batch_no_conflict(self):
        """Batch mode with rates within tolerance -> no conflict."""
        records = [
            {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.205},
            {"primary_uom": "KG", "secondary_uom": "LB", "conversion_rate": 2.206},
        ]
        config = {
            "detect_conflicts": True,
            "tolerance": 0.01,
        }
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert all(r.value_after == "VALID" for r in results)


# ---------------------------------------------------------------------------
# CrossReferenceAssignmentHandler
# ---------------------------------------------------------------------------

class TestCrossReferenceAssignmentHandler:
    """Tests for CrossReferenceAssignmentHandler (EnrichmentRuleHandler)."""

    def setup_method(self):
        self.handler = CrossReferenceAssignmentHandler()

    def test_assigns_cross_references(self):
        """Non-empty source fields produce cross-reference entries."""
        record = {
            "customer_item_number": "CUST-001",
            "supplier_item_number": "SUP-ABC",
        }
        config = {
            "source_fields": ["customer_item_number", "supplier_item_number"],
            "target_field": "cross_references",
            "reference_type_map": {
                "customer_item_number": "CUSTOMER",
                "supplier_item_number": "SUPPLIER",
            },
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert len(record["cross_references"]) == 2
        types = [r["type"] for r in record["cross_references"]]
        assert "CUSTOMER" in types
        assert "SUPPLIER" in types

    def test_skips_empty_fields(self):
        """Empty source fields are skipped when skip_empty=True."""
        record = {
            "customer_item_number": "CUST-001",
            "supplier_item_number": "",
        }
        config = {
            "source_fields": ["customer_item_number", "supplier_item_number"],
            "target_field": "cross_references",
            "reference_type_map": {
                "customer_item_number": "CUSTOMER",
                "supplier_item_number": "SUPPLIER",
            },
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert len(record["cross_references"]) == 1

    def test_all_empty_returns_failure(self):
        """All empty source fields -> no cross references -> failure."""
        record = {"customer_item_number": "", "supplier_item_number": ""}
        config = {
            "source_fields": ["customer_item_number", "supplier_item_number"],
            "target_field": "cross_references",
            "reference_type_map": {},
        }
        result = self.handler.execute(record, config)

        assert result.success is False


# ---------------------------------------------------------------------------
# CrossOpcoAlignmentHandler
# ---------------------------------------------------------------------------

class TestCrossOpcoAlignmentHandler:
    """Tests for CrossOpcoAlignmentHandler (TransformationRuleHandler, supports_batch)."""

    def setup_method(self):
        self.handler = CrossOpcoAlignmentHandler()

    def test_supports_batch_flag(self):
        """Handler declares supports_batch = True."""
        assert self.handler.supports_batch is True

    def test_single_record_validates_field_presence(self):
        """Single-record mode checks template field presence."""
        record = {"item_description": "Widget", "uom": "EA"}
        config = {"template_fields": ["item_description", "uom", "category"]}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["alignment_status"] == "INCOMPLETE"

    def test_batch_aligned_records(self):
        """Batch: records with same values across OpCos -> ALIGNED."""
        records = [
            {"item_number": "ITEM-001", "opco_code": "US01", "description": "Widget", "uom": "EA"},
            {"item_number": "ITEM-001", "opco_code": "UK01", "description": "Widget", "uom": "EA"},
        ]
        config = {
            "key_field": "item_number",
            "template_fields": ["description", "uom"],
        }
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        assert all(r.success is True for r in results)
        assert records[0]["alignment_status"] == "ALIGNED"
        assert records[1]["alignment_status"] == "ALIGNED"

    def test_batch_detects_deviations(self):
        """Batch: records with different values -> DEVIATED."""
        records = [
            {"item_number": "ITEM-001", "opco_code": "US01", "description": "Widget", "uom": "EA"},
            {"item_number": "ITEM-001", "opco_code": "UK01", "description": "Gadget", "uom": "EA"},
        ]
        config = {
            "key_field": "item_number",
            "template_fields": ["description", "uom"],
        }
        results = self.handler.execute_batch(records, config)

        assert len(results) == 2
        # At least one record should deviate (the minority value)
        deviated = [r for r in results if r.value_after == "DEVIATED"]
        assert len(deviated) >= 1


# ---------------------------------------------------------------------------
# LookupMappingHandler
# ---------------------------------------------------------------------------

class TestLookupMappingHandler:
    """Tests for LookupMappingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = LookupMappingHandler()

    def test_maps_stage_value(self):
        """Maps opportunity stage to Fusion stage."""
        record = {"stage": "Qualification"}
        config = {
            "source_field": "stage",
            "target_field": "fusion_stage",
            "mapping": {"QUALIFICATION": "QUALIFY", "PROPOSAL": "PROPOSE", "CLOSED WON": "WON"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fusion_stage"] == "QUALIFY"
        assert record["stage_original"] == "Qualification"
        assert "lookup_mapped" in result.transformations

    def test_default_value_applied(self):
        """Unmapped value uses default_value when configured."""
        record = {"stage": "Custom Stage"}
        config = {
            "source_field": "stage",
            "target_field": "fusion_stage",
            "mapping": {"QUALIFICATION": "QUALIFY"},
            "default_value": "OTHER",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fusion_stage"] == "OTHER"
        assert result.confidence == 70.0
        assert "default_applied" in result.transformations

    def test_unmapped_no_default_flags(self):
        """Unmapped value without default and flag_unmapped=True sets status."""
        record = {"stage": "Unknown"}
        config = {
            "source_field": "stage",
            "target_field": "fusion_stage",
            "mapping": {"QUALIFICATION": "QUALIFY"},
            "flag_unmapped": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["fusion_stage_status"] == "UNMAPPED"

    def test_empty_source_returns_failure(self):
        """Empty source value returns failure."""
        record = {"stage": ""}
        config = {
            "source_field": "stage",
            "target_field": "fusion_stage",
            "mapping": {"QUALIFICATION": "QUALIFY"},
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0

    def test_source_fields_plural_maps_multiple(self):
        """source_fields (list) applies same mapping to multiple fields."""
        record = {
            "project_functional_currency": "USD",
            "project_billing_currency": "GBP",
        }
        config = {
            "source_fields": ["project_functional_currency", "project_billing_currency"],
            "mapping": {"USD": "US Dollar", "GBP": "British Pound"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["project_functional_currency"] == "US Dollar"
        assert record["project_billing_currency"] == "British Pound"
        assert "lookup_mapped" in result.transformations
        assert len(result.metadata["fields_mapped"]) == 2

    def test_source_fields_partial_match(self):
        """source_fields with one unmapped value still succeeds for matched ones."""
        record = {
            "currency_a": "EUR",
            "currency_b": "XYZ",
        }
        config = {
            "source_fields": ["currency_a", "currency_b"],
            "mapping": {"EUR": "Euro"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["currency_a"] == "Euro"
        assert record["currency_b"] == "XYZ"  # unchanged
        assert result.metadata["fields_mapped"] == ["currency_a"]


# ---------------------------------------------------------------------------
# FieldPresenceValidationHandler
# ---------------------------------------------------------------------------

class TestFieldPresenceValidationHandler:
    """Tests for FieldPresenceValidationHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = FieldPresenceValidationHandler()

    def test_all_required_present(self):
        """All required fields present -> valid -> success=False."""
        record = {"close_date": "2024-12-31", "amount": "50000", "stage": "Proposal"}
        config = {
            "required_fields": ["close_date", "amount", "stage"],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["field_presence_status"] == "COMPLETE"

    def test_missing_required_field(self):
        """Missing required field -> issue found -> success=True."""
        record = {"close_date": "2024-12-31", "amount": "", "stage": "Proposal"}
        config = {
            "required_fields": ["close_date", "amount", "stage"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert record["field_presence_status"] == "INCOMPLETE"
        assert "amount" in result.message

    def test_sentinel_value_treated_as_empty(self):
        """Sentinel value 'N/A' is treated as empty for required fields."""
        record = {"close_date": "N/A", "amount": "50000"}
        config = {
            "required_fields": ["close_date", "amount"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["field_presence_status"] == "INCOMPLETE"

    def test_recommended_missing_generates_warning(self):
        """Missing recommended fields -> valid with WARNINGS status."""
        record = {"close_date": "2024-12-31", "amount": "50000", "notes": ""}
        config = {
            "required_fields": ["close_date", "amount"],
            "recommended_fields": ["notes", "contact_name"],
        }
        result = self.handler.execute(record, config)

        assert result.success is False  # valid (no required missing)
        assert record["field_presence_status"] == "WARNINGS"
        assert "recommended" in result.message
