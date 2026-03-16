"""
Unit tests for Order & Invoice Rule Handlers
==============================================

Tests FulfilmentCompletenessHandler, PartyConsistencyCheckHandler,
OrderRelationshipDetectionHandler, ReviewQueueRoutingHandler,
CrossEntityValidationHandler, COASegmentMappingHandler,
and CreditMemoLinkageHandler from services/rule_handlers/order_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.order_handlers import (
    FulfilmentCompletenessHandler,
    PartyConsistencyCheckHandler,
    OrderRelationshipDetectionHandler,
    ReviewQueueRoutingHandler,
    CrossEntityValidationHandler,
    COASegmentMappingHandler,
    CreditMemoLinkageHandler,
)


# ---------------------------------------------------------------------------
# FulfilmentCompletenessHandler
# ---------------------------------------------------------------------------

class TestFulfilmentCompletenessHandler:
    """Tests for FulfilmentCompletenessHandler (ValidationRuleHandler).

    Inverted success semantics: _validate(True) -> result.success=False (valid).
    """

    def setup_method(self):
        self.handler = FulfilmentCompletenessHandler()

    def test_fully_fulfilled_order(self):
        """All shipped, invoice present -> valid -> success=False."""
        record = {"ordered_qty": "100", "shipped_qty": "100", "invoice_number": "INV-001"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["partial_shipment_flag"] is False
        assert record["invoice_pending_flag"] is False

    def test_partial_shipment_detected(self):
        """Shipped < ordered -> flags partial shipment -> success=True."""
        record = {"ordered_qty": "100", "shipped_qty": "60", "invoice_number": "INV-001"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["partial_shipment_flag"] is True
        assert record["open_backlog_qty"] == 40.0

    def test_shipped_no_invoice(self):
        """Shipped but no invoice -> flags pending invoice -> success=True."""
        record = {"ordered_qty": "50", "shipped_qty": "50", "invoice_number": ""}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["invoice_pending_flag"] is True


# ---------------------------------------------------------------------------
# PartyConsistencyCheckHandler
# ---------------------------------------------------------------------------

class TestPartyConsistencyCheckHandler:
    """Tests for PartyConsistencyCheckHandler (ValidationRuleHandler)."""

    def setup_method(self):
        self.handler = PartyConsistencyCheckHandler()

    def test_all_parties_match(self):
        """All parties consistent -> valid -> success=False."""
        record = {"sold_to_party": "ACME Corp", "bill_to_party": "ACME Corp", "ship_to_party": "ACME Corp"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"
        assert record["party_mismatch_flag"] == "OK"

    def test_mismatch_flagged(self):
        """Bill-to differs from sold-to -> mismatch -> success=True."""
        record = {"sold_to_party": "ACME Corp", "bill_to_party": "Other Inc", "ship_to_party": "ACME Corp"}
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["party_mismatch_flag"] == "MISMATCH"
        assert "bill_to" in record["party_mismatches"]

    def test_allowed_exception_passes(self):
        """Mismatch with allowed exception type -> valid -> success=False."""
        record = {
            "sold_to_party": "ACME Corp",
            "bill_to_party": "ACME Finance",
            "ship_to_party": "ACME Corp",
            "exception_type": "INTERCOMPANY",
        }
        config = {"allowed_exceptions": ["INTERCOMPANY", "THIRD_PARTY"]}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["party_mismatch_flag"] == "ALLOWED_EXCEPTION"


# ---------------------------------------------------------------------------
# OrderRelationshipDetectionHandler
# ---------------------------------------------------------------------------

class TestOrderRelationshipDetectionHandler:
    """Tests for OrderRelationshipDetectionHandler (EnrichmentRuleHandler)."""

    def setup_method(self):
        self.handler = OrderRelationshipDetectionHandler()

    def test_detects_supersede_relationship(self):
        """Keyword 'supersedes' found with order reference -> enriched."""
        record = {"notes": "This order supersedes SO-12345"}
        config = {
            "relationship_indicators": {
                "supersedes": ["supersedes", "superseded by"],
                "replaces": ["replaces", "replacement for"],
            },
            "indicator_fields": ["notes"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["relationship_type"] == "supersedes"
        assert record["related_order_id"] == "SO-12345"

    def test_no_keywords_returns_failure(self):
        """No relationship keywords found -> success=False."""
        record = {"notes": "Standard order, no special instructions"}
        config = {
            "relationship_indicators": {"supersedes": ["supersedes"]},
            "indicator_fields": ["notes"],
        }
        result = self.handler.execute(record, config)

        assert result.success is False

    def test_keyword_without_ref_flags_review(self):
        """Keyword found but no extractable reference -> REVIEW_NEEDED."""
        record = {"notes": "This replaces the old order"}
        config = {
            "relationship_indicators": {"replaces": ["replaces"]},
            "indicator_fields": ["notes"],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["relationship_type"] == "replaces"
        assert record["related_order_id"] == "REVIEW_NEEDED"
        assert result.confidence == 60.0


# ---------------------------------------------------------------------------
# ReviewQueueRoutingHandler
# ---------------------------------------------------------------------------

class TestReviewQueueRoutingHandler:
    """Tests for ReviewQueueRoutingHandler (ValidationRuleHandler)."""

    def setup_method(self):
        self.handler = ReviewQueueRoutingHandler()

    def test_triggered_routes_to_queue(self):
        """Flag matches trigger -> routed to review -> success=True."""
        record = {"duplicate_flag": True}
        config = {
            "trigger_on_flag": "duplicate_flag",
            "trigger_value": True,
            "queue_name": "DEDUP_REVIEW",
            "status_field": "review_status",
            "status_value": "NEEDS_REVIEW",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["review_status"] == "NEEDS_REVIEW"
        assert record["review_queue"] == "DEDUP_REVIEW"

    def test_not_triggered_passes(self):
        """Flag doesn't match -> no routing -> success=False (valid)."""
        record = {"duplicate_flag": False}
        config = {
            "trigger_on_flag": "duplicate_flag",
            "trigger_value": True,
            "queue_name": "DEDUP_REVIEW",
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "VALID"

    def test_multiple_trigger_flags(self):
        """Multiple trigger flags: any match routes to queue."""
        record = {"duplicate_flag": False, "relationship_type": "supersedes"}
        config = {
            "trigger_flags": ["duplicate_flag", "relationship_type"],
            "trigger_values": [True, "supersedes"],
            "queue_name": "ORDER_REVIEW",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["review_queue"] == "ORDER_REVIEW"


# ---------------------------------------------------------------------------
# CrossEntityValidationHandler
# ---------------------------------------------------------------------------

class TestCrossEntityValidationHandler:
    """Tests for CrossEntityValidationHandler (ValidationRuleHandler)."""

    def setup_method(self):
        self.handler = CrossEntityValidationHandler()

    def test_same_entity_passes(self):
        """Ship-to matches OpCo -> valid -> success=False."""
        record = {
            "operating_company": "ACME_US",
            "bill_to_business_unit": "ACME_US",
            "ship_to_location": "ACME_US_WAREHOUSE",
        }
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["cross_entity_flag"] == "OK"

    def test_cross_entity_mismatch_flagged(self):
        """Ship-to from different entity -> flagged -> success=True."""
        record = {
            "operating_company": "ACME_US",
            "bill_to_business_unit": "ACME_US",
            "ship_to_location": "GLOBEX_EU_DEPOT",
        }
        config = {}
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["cross_entity_flag"] == "CROSS_ENTITY_MISMATCH"

    def test_approved_cross_entity_passes(self):
        """Cross-entity pair in approved list -> valid -> success=False."""
        record = {
            "operating_company": "ACME_US",
            "bill_to_business_unit": "ACME_US",
            "ship_to_location": "GLOBEX_EU_DEPOT",
        }
        config = {
            "allow_cross_entity_if_configured": True,
            "approved_cross_entity_pairs": ["ACME_US:GLOBEX_EU_DEPOT"],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert record["cross_entity_flag"] == "APPROVED_CROSS_ENTITY"


# ---------------------------------------------------------------------------
# COASegmentMappingHandler
# ---------------------------------------------------------------------------

class TestCOASegmentMappingHandler:
    """Tests for COASegmentMappingHandler (TransformationRuleHandler)."""

    def setup_method(self):
        self.handler = COASegmentMappingHandler()

    def test_splits_coa_into_segments(self):
        """Splits COA string by delimiter into named fields."""
        record = {"charge_account": "100-2000-5010-00-000"}
        config = {
            "source_field": "charge_account",
            "delimiter": "-",
            "segment_map": {"0": "company", "1": "cost_center", "2": "account", "3": "sub_account", "4": "project"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["company"] == "100"
        assert record["cost_center"] == "2000"
        assert record["account"] == "5010"
        assert record["sub_account"] == "00"
        assert record["project"] == "000"

    def test_populates_defaults_for_blanks(self):
        """Blank segments filled with default values when configured."""
        record = {"charge_account": "100-2000--00"}
        config = {
            "source_field": "charge_account",
            "delimiter": "-",
            "segment_map": {"0": "company", "1": "cost_center", "2": "account", "3": "sub_account"},
            "populate_defaults_where_blank": True,
            "default_values": {"account": "0000"},
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["account"] == "0000"

    def test_empty_coa_returns_failure(self):
        """Empty COA field returns failure."""
        record = {"charge_account": ""}
        config = {"source_field": "charge_account"}
        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.confidence == 0.0


# ---------------------------------------------------------------------------
# CreditMemoLinkageHandler
# ---------------------------------------------------------------------------

class TestCreditMemoLinkageHandler:
    """Tests for CreditMemoLinkageHandler (EnrichmentRuleHandler)."""

    def setup_method(self):
        self.handler = CreditMemoLinkageHandler()

    def test_detects_credit_by_negative_amount(self):
        """Negative amount triggers credit memo detection and linkage."""
        record = {"amount": "-500.00", "invoice_number": "CM-INV-001"}
        config = {
            "detect_credit_by": [{"type": "negative_amount", "field": "amount"}],
            "strip_prefix": ["CM-"],
            "base_invoice_match_field": "invoice_number",
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["base_invoice_ref"] == "INV-001"
        assert record["document_relationship"] == "CREDIT_MEMO"
        assert record["net_liability_check"] is True

    def test_detects_credit_by_type_field(self):
        """Invoice type = CREDIT triggers detection."""
        record = {"invoice_type": "CREDIT", "invoice_number": "12345", "amount": "100"}
        config = {
            "detect_credit_by": [{"type": "field_value", "field": "invoice_type", "value": "CREDIT"}],
            "strip_prefix": [],
        }
        result = self.handler.execute(record, config)

        assert result.success is True
        assert record["document_relationship"] == "CREDIT_MEMO"

    def test_non_credit_returns_failure(self):
        """Positive amount, standard type -> not credit -> success=False."""
        record = {"amount": "500.00", "invoice_type": "STANDARD", "invoice_number": "INV-001"}
        config = {
            "detect_credit_by": [
                {"type": "negative_amount", "field": "amount"},
                {"type": "field_value", "field": "invoice_type", "value": "CREDIT"},
            ],
        }
        result = self.handler.execute(record, config)

        assert result.success is False
        assert "Not a credit memo" in result.message
