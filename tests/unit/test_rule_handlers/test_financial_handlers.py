"""
Unit tests for Financial & Asset Rule Handlers
================================================

Tests CostNormalizationHandler, BalanceValidationHandler,
LocationNormalizationHandler, and AnomalyDetectionHandler from
services/rule_handlers/financial_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import json
import pytest
from services.rule_handlers.financial_handlers import (
    CostNormalizationHandler,
    BalanceValidationHandler,
    LocationNormalizationHandler,
    AnomalyDetectionHandler,
)


# ---------------------------------------------------------------------------
# CostNormalizationHandler
# ---------------------------------------------------------------------------

class TestCostNormalizationHandler:
    """Tests for CostNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = CostNormalizationHandler()

    def test_consolidates_cost_components(self):
        """Sums cost components into target field and stores breakdown."""
        record = {"acquisition_cost": "10000", "installation_cost": "2500", "transport_cost": "500"}
        config = {
            "consolidate_components": ["acquisition_cost", "installation_cost", "transport_cost"],
            "target_field": "total_cost",
            "store_breakdown_in": "cost_breakdown",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["total_cost"] == 13000.0
        breakdown = json.loads(record["cost_breakdown"])
        assert breakdown["acquisition_cost"] == 10000.0
        assert breakdown["installation_cost"] == 2500.0
        assert "cost_consolidated" in result.transformations

    def test_handles_missing_and_non_numeric(self):
        """Missing or non-numeric component values treated as 0."""
        record = {"acquisition_cost": "5000", "installation_cost": "", "transport_cost": "N/A"}
        config = {
            "consolidate_components": ["acquisition_cost", "installation_cost", "transport_cost"],
            "target_field": "total_cost",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["total_cost"] == 5000.0

    def test_flags_missing_currency(self):
        """Flags MISSING_CURRENCY when currency field is empty."""
        record = {"acquisition_cost": "1000", "currency_code": ""}
        config = {
            "consolidate_components": ["acquisition_cost"],
            "target_field": "total_cost",
            "functional_currency_field": "currency_code",
            "flag_missing_currency": True,
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["total_cost_status"] == "MISSING_CURRENCY"
        assert "MISSING_CURRENCY" in result.metadata["flags"]


# ---------------------------------------------------------------------------
# BalanceValidationHandler
# ---------------------------------------------------------------------------

class TestBalanceValidationHandler:
    """Tests for BalanceValidationHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = BalanceValidationHandler()

    def test_balanced_record_passes(self):
        """cost - depreciation = NBV within tolerance -> valid -> success=False."""
        record = {"total_cost": "10000", "accumulated_depreciation": "3000", "net_book_value": "7000"}
        config = {"checks": ["formula_balance"], "tolerance_amount": 0.01}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["balance_status"] == "BALANCED"

    def test_negative_nbv_detected(self):
        """Negative NBV -> issue found -> success=True."""
        record = {"total_cost": "10000", "accumulated_depreciation": "3000", "net_book_value": "-500"}
        config = {"checks": ["nbv_non_negative"]}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "INVALID"
        assert record["balance_status"] == "NEGATIVE_NBV"

    def test_depreciation_exceeds_cost(self):
        """Depreciation > cost -> issue found -> success=True."""
        record = {"total_cost": "5000", "accumulated_depreciation": "6000", "net_book_value": "-1000"}
        config = {"checks": ["accum_depn_lte_cost"]}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["balance_status"] == "DEPN_EXCEEDS_COST"

    def test_formula_mismatch_detected(self):
        """cost - depn != nbv beyond tolerance -> balance mismatch."""
        record = {"total_cost": "10000", "accumulated_depreciation": "3000", "net_book_value": "5000"}
        config = {"checks": ["formula_balance"], "tolerance_amount": 0.01}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["balance_status"] == "BALANCE_MISMATCH"
        assert "mismatch" in result.message.lower()


# ---------------------------------------------------------------------------
# LocationNormalizationHandler
# ---------------------------------------------------------------------------

class TestLocationNormalizationHandler:
    """Tests for LocationNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = LocationNormalizationHandler()

    def test_splits_location_by_separator(self):
        """Location with '>' separator splits into hierarchy fields."""
        record = {"location": "Site Alpha > Building 1 > Floor 2 > Room 101"}
        config = {
            "source_field": "location",
            "location_hierarchy": ["site", "building", "floor", "room"],
            "separator_patterns": [r"\s*>\s*"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["site"] == "Site Alpha"
        assert record["building"] == "Building 1"
        assert record["floor"] == "Floor 2"
        assert record["room"] == "Room 101"
        assert "location_normalized" in result.transformations

    def test_partial_hierarchy_flags_unmatched(self):
        """Fewer parts than hierarchy levels flags PARTIAL_HIERARCHY."""
        record = {"location": "Main Campus > Tower A"}
        config = {
            "source_field": "location",
            "location_hierarchy": ["site", "building", "floor", "room"],
            "separator_patterns": [r"\s*>\s*"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["site"] == "Main Campus"
        assert record["building"] == "Tower A"
        assert record["floor"] == ""
        assert record["location_status"] == "PARTIAL_HIERARCHY"

    def test_empty_location_returns_failure(self):
        """Empty location field returns failure."""
        record = {"location": ""}
        config = {"source_field": "location"}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0


# ---------------------------------------------------------------------------
# AnomalyDetectionHandler
# ---------------------------------------------------------------------------

class TestAnomalyDetectionHandler:
    """Tests for AnomalyDetectionHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = AnomalyDetectionHandler()

    def test_no_anomalies_passes(self):
        """Record with no anomalies -> valid -> success=False."""
        record = {"total_cost": "50000", "useful_life_years": "10", "net_book_value": "30000"}
        config = {
            "anomaly_checks": [
                {"check": "zero_cost", "field": "total_cost", "operator": "eq", "value": 0},
                {"check": "negative_life", "field": "useful_life_years", "operator": "lte", "value": 0},
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["anomaly_status"] == "OK"

    def test_zero_cost_anomaly_detected(self):
        """Zero cost triggers anomaly -> issue found -> success=True."""
        record = {"total_cost": "0", "useful_life_years": "10"}
        config = {
            "anomaly_checks": [
                {"check": "zero_cost", "field": "total_cost", "operator": "eq", "value": 0},
            ],
            "flag_field": "anomaly_status",
            "flag_value": "ANOMALY_DETECTED",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["anomaly_status"] == "ANOMALY_DETECTED"
        assert "zero_cost" in record["anomalies_detected"]

    def test_multiple_anomalies_accumulated(self):
        """Multiple triggered checks are accumulated in anomalies_detected list."""
        record = {"total_cost": "0", "useful_life_years": "-5", "net_book_value": "-100000"}
        config = {
            "anomaly_checks": [
                {"check": "zero_cost", "field": "total_cost", "operator": "eq", "value": 0},
                {"check": "negative_life", "field": "useful_life_years", "operator": "lt", "value": 0},
                {"check": "massive_negative_nbv", "field": "net_book_value", "operator": "lt", "value": -50000},
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert len(record["anomalies_detected"]) == 3
        assert "zero_cost" in record["anomalies_detected"]
        assert "negative_life" in record["anomalies_detected"]
        assert "massive_negative_nbv" in record["anomalies_detected"]
