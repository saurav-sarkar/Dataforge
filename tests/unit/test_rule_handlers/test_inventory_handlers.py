"""
Unit tests for Inventory Rule Handlers
========================================

Tests DualUomDerivationHandler, FieldComparisonHandler,
and StaleRecordDetectionHandler from
services/rule_handlers/inventory_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.inventory_handlers import (
    DualUomDerivationHandler,
    FieldComparisonHandler,
    StaleRecordDetectionHandler,
)


# ---------------------------------------------------------------------------
# DualUomDerivationHandler
# ---------------------------------------------------------------------------

class TestDualUomDerivationHandler:
    """Tests for DualUomDerivationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = DualUomDerivationHandler()

    def test_derives_secondary_qty(self):
        """Computes secondary_qty = primary_qty / conversion_factor."""
        record = {
            "dual_uom_flag": "Y",
            "primary_qty": "100",
            "conversion_factor": "2.5",
        }
        config = {
            "dual_uom_flag_field": "dual_uom_flag",
            "primary_qty_field": "primary_qty",
            "secondary_qty_field": "secondary_qty",
            "conversion_factor_field": "conversion_factor",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["secondary_qty"] == 40.0
        assert record["uom_status"] == "DERIVED"
        assert "dual_uom_derived" in result.transformations

    def test_skips_non_dual_uom_item(self):
        """Non-dual-UOM items are skipped without flagging."""
        record = {"dual_uom_flag": "N", "primary_qty": "100"}
        config = {"detect_dual_uom_items": True}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.metadata.get("skipped") is True

    def test_flags_missing_conversion_factor(self):
        """Dual-UOM item with no conversion factor is flagged for review."""
        record = {"dual_uom_flag": "Y", "primary_qty": "50", "conversion_factor": ""}
        config = {
            "dual_uom_flag_field": "dual_uom_flag",
            "primary_qty_field": "primary_qty",
            "conversion_factor_field": "conversion_factor",
            "on_missing_factor": "FLAG_FOR_REVIEW",
            "flag_field": "uom_status",
            "flag_value": "MISSING_CONVERSION_FACTOR",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["uom_status"] == "MISSING_CONVERSION_FACTOR"


# ---------------------------------------------------------------------------
# FieldComparisonHandler
# ---------------------------------------------------------------------------

class TestFieldComparisonHandler:
    """Tests for FieldComparisonHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = FieldComparisonHandler()

    def test_gt_violation_detected(self):
        """field_a > field_b triggers violation -> success=True (issue found)."""
        record = {"reserved_qty": "150", "on_hand_qty": "100"}
        config = {
            "field_a": "reserved_qty",
            "field_b": "on_hand_qty",
            "operator": "gt",
            "flag_field": "reservation_status",
            "flag_value": "OVER_RESERVED",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["reservation_status"] == "OVER_RESERVED"

    def test_no_violation_passes(self):
        """field_a <= field_b -> no violation -> success=False (valid)."""
        record = {"reserved_qty": "80", "on_hand_qty": "100"}
        config = {
            "field_a": "reserved_qty",
            "field_b": "on_hand_qty",
            "operator": "gt",
            "flag_field": "reservation_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["reservation_status"] == "OK"

    def test_computes_diff_field(self):
        """Optionally computes a diff field between the two values."""
        record = {"petty_cash": "5000", "limit": "3000"}
        config = {
            "field_a": "petty_cash",
            "field_b": "limit",
            "operator": "gt",
            "compute_diff_field": "over_limit_amount",
            "flag_field": "petty_cash_status",
            "flag_value": "OVER_LIMIT",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["over_limit_amount"] == 2000.0
        assert record["petty_cash_status"] == "OVER_LIMIT"


# ---------------------------------------------------------------------------
# StaleRecordDetectionHandler
# ---------------------------------------------------------------------------

class TestStaleRecordDetectionHandler:
    """Tests for StaleRecordDetectionHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = StaleRecordDetectionHandler()

    def test_obsolete_stock_detected(self):
        """Item with 40 months no movement -> OBSOLETE (threshold 36m)."""
        record = {
            "last_transaction_date": "2022-06-15",
            "cutover_date": "2025-10-01",
            "on_hand_qty": "100",
        }
        config = {
            "thresholds": [
                {"months_no_movement": 36, "flag_value": "OBSOLETE"},
                {"months_no_movement": 24, "flag_value": "SLOW_MOVING"},
            ],
            "flag_field": "staleness_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["staleness_status"] == "OBSOLETE"
        assert record["months_no_movement"] >= 36

    def test_active_stock_passes(self):
        """Item with recent transaction -> ACTIVE -> success=False (valid)."""
        record = {
            "last_transaction_date": "2025-08-01",
            "cutover_date": "2025-10-01",
            "on_hand_qty": "50",
        }
        config = {
            "thresholds": [
                {"months_no_movement": 36, "flag_value": "OBSOLETE"},
                {"months_no_movement": 24, "flag_value": "SLOW_MOVING"},
            ],
            "flag_field": "staleness_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["staleness_status"] == "ACTIVE"

    def test_skips_zero_qty_when_configured(self):
        """Zero qty items skipped when apply_only_when_positive_qty=True."""
        record = {
            "last_transaction_date": "2020-01-01",
            "cutover_date": "2025-10-01",
            "on_hand_qty": "0",
        }
        config = {
            "apply_only_when_positive_qty": True,
            "qty_field": "on_hand_qty",
            "flag_field": "staleness_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["staleness_status"] == "SKIPPED_ZERO_QTY"
