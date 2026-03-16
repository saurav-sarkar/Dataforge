"""
Unit tests for Cash & Bank Rule Handlers
==========================================

Tests OpeningBalanceReconciliationHandler, DebitCreditNormalizationHandler,
and AuditTrailEnforcementHandler from
services/rule_handlers/cash_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.cash_handlers import (
    OpeningBalanceReconciliationHandler,
    DebitCreditNormalizationHandler,
    AuditTrailEnforcementHandler,
)


# ---------------------------------------------------------------------------
# OpeningBalanceReconciliationHandler
# ---------------------------------------------------------------------------

class TestOpeningBalanceReconciliationHandler:
    """Tests for OpeningBalanceReconciliationHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = OpeningBalanceReconciliationHandler()

    def test_reconciled_within_tolerance(self):
        """GL and bank match within tolerance -> RECONCILED -> success=False (valid)."""
        record = {"gl_balance": "100000.00", "bank_statement_balance": "100000.00"}
        config = {"tolerance_amount": 0.01, "flag_field": "recon_status"}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["recon_status"] == "RECONCILED"
        assert record["recon_difference"] == 0.0

    def test_outside_tolerance_flagged(self):
        """GL and bank differ beyond tolerance -> OUTSIDE_TOLERANCE -> success=True."""
        record = {"gl_balance": "100000.00", "bank_statement_balance": "99000.00"}
        config = {"tolerance_amount": 0.01, "flag_field": "recon_status"}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["recon_status"] == "OUTSIDE_TOLERANCE"
        assert record["recon_difference"] == 1000.0

    def test_missing_gl_balance_flagged(self):
        """Missing GL balance -> MISSING_GL_BALANCE -> success=True."""
        record = {"gl_balance": "", "bank_statement_balance": "50000"}
        config = {"flag_field": "recon_status"}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["recon_status"] == "MISSING_GL_BALANCE"


# ---------------------------------------------------------------------------
# DebitCreditNormalizationHandler
# ---------------------------------------------------------------------------

class TestDebitCreditNormalizationHandler:
    """Tests for DebitCreditNormalizationHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = DebitCreditNormalizationHandler()

    def test_normalizes_debit(self):
        """DR indicator normalized, amount sign applied per convention."""
        record = {"dc_indicator": "DEBIT", "amount": "500.00"}
        config = {
            "dr_patterns": ["DR", "D", "DEBIT"],
            "cr_patterns": ["CR", "C", "CREDIT"],
            "sign_convention": {"DR": -1, "CR": 1},
            "normalized_dc_field": "normalized_dc",
            "normalized_amount_field": "normalized_amount",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["normalized_dc"] == "DR"
        assert record["normalized_amount"] == -500.0
        assert "dc_normalized" in result.transformations

    def test_normalizes_credit(self):
        """CR indicator normalized with positive amount."""
        record = {"dc_indicator": "C", "amount": "1200.50"}
        config = {
            "dr_patterns": ["DR", "D", "DEBIT"],
            "cr_patterns": ["CR", "C", "CREDIT"],
            "sign_convention": {"DR": -1, "CR": 1},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["normalized_dc"] == "CR"
        assert record["normalized_amount"] == 1200.50

    def test_flags_ambiguous_zero_amount(self):
        """Zero amount with no indicator -> AMBIGUOUS."""
        record = {"dc_indicator": "", "amount": "0"}
        config = {
            "flag_ambiguous": True,
            "ambiguous_flag_field": "dc_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["dc_status"] == "AMBIGUOUS"
        assert result.metadata.get("ambiguous") is True


# ---------------------------------------------------------------------------
# AuditTrailEnforcementHandler
# ---------------------------------------------------------------------------

class TestAuditTrailEnforcementHandler:
    """Tests for AuditTrailEnforcementHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = AuditTrailEnforcementHandler()

    def test_complete_audit_trail(self):
        """All audit fields present -> COMPLETE_AUDIT_TRAIL -> success=False (valid)."""
        record = {
            "created_by": "admin",
            "created_date": "2025-01-15",
            "approved_by": "manager",
            "approved_date": "2025-01-16",
        }
        config = {
            "audit_fields": ["created_by", "created_date", "approved_by", "approved_date"],
            "flag_field": "audit_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["audit_status"] == "COMPLETE_AUDIT_TRAIL"

    def test_incomplete_audit_trail(self):
        """Some audit fields missing -> INCOMPLETE_AUDIT_TRAIL -> success=True."""
        record = {
            "created_by": "admin",
            "created_date": "2025-01-15",
            "approved_by": "N/A",
            "approved_date": "",
        }
        config = {
            "audit_fields": ["created_by", "created_date", "approved_by", "approved_date"],
            "require_all_fields": True,
            "flag_field": "audit_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["audit_status"] == "INCOMPLETE_AUDIT_TRAIL"
        assert "approved_by" in record["missing_audit_fields"]
        assert "approved_date" in record["missing_audit_fields"]

    def test_no_audit_trail_at_all(self):
        """All audit fields missing/sentinel -> NO_AUDIT_TRAIL."""
        record = {
            "created_by": "TBD",
            "created_date": "N/A",
            "approved_by": "",
            "approved_date": "UNKNOWN",
        }
        config = {
            "audit_fields": ["created_by", "created_date", "approved_by", "approved_date"],
            "require_all_fields": True,
            "flag_field": "audit_status",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["audit_status"] == "NO_AUDIT_TRAIL"
