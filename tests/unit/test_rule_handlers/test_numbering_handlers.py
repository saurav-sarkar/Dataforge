"""
Unit tests for Numbering & Code Rule Handlers
===============================================

Tests LegacyNumberPreservationHandler, OpcoCodeAssignmentHandler,
FusionNumberingHandler, ConsolidatedKeyGenerationHandler, and
InvoiceNumberingHandler from services/rule_handlers/numbering_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.numbering_handlers import (
    LegacyNumberPreservationHandler,
    OpcoCodeAssignmentHandler,
    FusionNumberingHandler,
    ConsolidatedKeyGenerationHandler,
    InvoiceNumberingHandler,
)


# ============================================================================
# LegacyNumberPreservationHandler
# ============================================================================


class TestLegacyNumberPreservationHandler:
    """Tests for LegacyNumberPreservationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = LegacyNumberPreservationHandler()

    def test_format_with_opco(self):
        """Format with opco_code and legacy_number produces 'US01:CUST-1234'."""
        record = {"legacy_number": "CUST-1234", "opco_code": "US01"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "US01:CUST-1234"
        assert result.value_before == "CUST-1234"
        assert result.field_name == "legacy_number"
        assert result.confidence == 100.0
        assert "legacy_preserved" in result.transformations
        assert result.metadata["opco_code"] == "US01"

    def test_missing_opco_defaults_to_unknown(self):
        """Missing opco_code falls back to 'UNKNOWN'."""
        record = {"legacy_number": "SUPP-9999"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "UNKNOWN:SUPP-9999"
        assert result.metadata["opco_code"] == "UNKNOWN"

    def test_empty_legacy_number_fails(self):
        """Empty legacy_number returns success=False with zero confidence."""
        record = {"legacy_number": ""}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0
        assert "No legacy number" in result.message

    def test_preserve_original_stores_copy(self):
        """preserve_original=True stores original value under {field}_original."""
        record = {"legacy_number": "CUST-5678", "opco_code": "GB01"}
        config = {"preserve_original": True}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["legacy_number_original"] == "CUST-5678"


# ============================================================================
# OpcoCodeAssignmentHandler
# ============================================================================


class TestOpcoCodeAssignmentHandler:
    """Tests for OpcoCodeAssignmentHandler (TransformationRuleHandler)."""

    def setup_method(self):
        OpcoCodeAssignmentHandler._sequence_counters.clear()
        self.handler = OpcoCodeAssignmentHandler()

    def test_sequential_codes(self):
        """Two calls with the same opco produce sequential codes."""
        record1 = {"opco_code": "US"}
        record2 = {"opco_code": "US"}
        config = {"format": "{opco_prefix}-ENTITY-{sequence:05d}"}

        r1 = self.handler.execute(record1, config)
        r2 = self.handler.execute(record2, config)

        assert r1.success is True
        assert r1.value_after == "US-ENTITY-00001"
        assert r2.value_after == "US-ENTITY-00002"

    def test_different_opco_prefixes_independent(self):
        """Different opco prefixes maintain independent sequences."""
        config = {"format": "{opco_prefix}-ENTITY-{sequence:05d}"}

        r_us = self.handler.execute({"opco_code": "US"}, config)
        r_gb = self.handler.execute({"opco_code": "GB"}, config)
        r_us2 = self.handler.execute({"opco_code": "US"}, config)

        assert r_us.value_after == "US-ENTITY-00001"
        assert r_gb.value_after == "GB-ENTITY-00001"
        assert r_us2.value_after == "US-ENTITY-00002"


# ============================================================================
# FusionNumberingHandler
# ============================================================================


class TestFusionNumberingHandler:
    """Tests for FusionNumberingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        FusionNumberingHandler._sequence_counters.clear()
        self.handler = FusionNumberingHandler()

    def test_first_call_uses_start_from(self):
        """First call with start_from=10000000 produces '10000000'."""
        record = {}
        config = {"target_field": "fusion_number", "start_from": 10000000}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "10000000"
        assert result.field_name == "fusion_number"

    def test_sequential_numbering(self):
        """Consecutive calls increment the sequence."""
        config = {"target_field": "fusion_number", "start_from": 10000000}

        r1 = self.handler.execute({}, config)
        r2 = self.handler.execute({}, config)

        assert r1.value_after == "10000000"
        assert r2.value_after == "10000001"
        assert r2.metadata["sequence"] == 10000001

    def test_store_legacy_creates_formatted_legacy(self):
        """store_legacy=True writes legacy_number_formatted onto the record."""
        record = {"opco_code": "US01", "legacy_number": "OLD-777"}
        config = {
            "target_field": "fusion_number",
            "start_from": 20000000,
            "store_legacy": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["legacy_number_formatted"] == "US01:OLD-777"


# ============================================================================
# ConsolidatedKeyGenerationHandler
# ============================================================================


class TestConsolidatedKeyGenerationHandler:
    """Tests for ConsolidatedKeyGenerationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        ConsolidatedKeyGenerationHandler._sequence_counters.clear()
        self.handler = ConsolidatedKeyGenerationHandler()

    def test_generates_key(self):
        """First call generates 'CUST_CONSOL_000001'."""
        record = {}
        config = {
            "prefix": "CUST_CONSOL_",
            "format": "{prefix}{sequence:06d}",
            "target_field": "consolidated_key",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "CUST_CONSOL_000001"
        assert result.field_name == "consolidated_key"
        assert result.metadata["sequence"] == 1

    def test_skip_if_already_has_key_with_same_prefix(self):
        """Record with existing consolidated key matching prefix is skipped."""
        record = {"consolidated_key": "CUST_CONSOL_000099"}
        config = {
            "prefix": "CUST_CONSOL_",
            "format": "{prefix}{sequence:06d}",
            "target_field": "consolidated_key",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "CUST_CONSOL_000099"
        assert "Already has consolidated key" in result.message

    def test_link_legacy_ids_collects_ids(self):
        """link_legacy_ids=True gathers legacy fields into linked_legacy_ids."""
        record = {
            "legacy_number": "LEG-001",
            "legacy_customer_number": "CLEG-002",
        }
        config = {
            "prefix": "CUST_CONSOL_",
            "format": "{prefix}{sequence:06d}",
            "target_field": "consolidated_key",
            "link_legacy_ids": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["linked_legacy_ids"] == ["LEG-001", "CLEG-002"]
        assert result.metadata["linked_legacy_ids"] == ["LEG-001", "CLEG-002"]


# ============================================================================
# InvoiceNumberingHandler
# ============================================================================


class TestInvoiceNumberingHandler:
    """Tests for InvoiceNumberingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        InvoiceNumberingHandler._sequence_counters.clear()
        self.handler = InvoiceNumberingHandler()

    def test_generates_fusion_invoice_number(self):
        """Generates Fusion invoice number and preserves legacy."""
        record = {"legacy_invoice_number": "INV-OLD-001", "opco_code": "US01"}
        config = {
            "legacy_field": "legacy_invoice_number",
            "target_field": "fusion_invoice_number",
            "fusion_number_format": "INV-{opco}-{sequence:06d}",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["fusion_invoice_number"] == "INV-US01-000001"
        assert record["legacy_invoice_number_preserved"] == "US01:INV-OLD-001"
        assert "invoice_number_assigned" in result.transformations

    def test_sequential_numbering_per_opco(self):
        """Consecutive calls for same OpCo produce sequential numbers."""
        config = {"fusion_number_format": "INV-{opco}-{sequence:06d}"}

        r1 = self.handler.execute({"legacy_invoice_number": "A", "opco_code": "US"}, config)
        r2 = self.handler.execute({"legacy_invoice_number": "B", "opco_code": "US"}, config)

        assert r1.value_after == "INV-US-000001"
        assert r2.value_after == "INV-US-000002"

    def test_missing_opco_defaults_to_unknown(self):
        """Missing OpCo code defaults to UNKNOWN."""
        record = {"legacy_invoice_number": "INV-999"}
        config = {"fusion_number_format": "INV-{opco}-{sequence:06d}"}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert "UNKNOWN" in result.value_after
        assert result.metadata["opco_code"] == "UNKNOWN"
