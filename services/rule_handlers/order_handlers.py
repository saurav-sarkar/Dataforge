"""
Order & Invoice Rule Handlers
================================

Handlers for Sales Order, Purchase Order, and AP Invoice modules:
- SO-STAT-003: Fulfilment completeness check
- SO-ADDR-002: Party consistency check (sold-to vs bill-to/ship-to)
- SO-DUPE-002 / PO-DUPE-002: Order relationship detection
- SO-DUPE-003 / PO-DUPE-003 / AP-DUPE-003: Review queue routing
- PO-ADDR-002: Cross-entity validation (ship-to vs legal entity)
- PO-DIST-001: COA segment mapping (string split to named fields)
- AP-DUPE-002: Credit memo linkage

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
from .base import (
    RuleExecutionResult,
    ValidationRuleHandler,
    TransformationRuleHandler,
    EnrichmentRuleHandler,
)


class FulfilmentCompletenessHandler(ValidationRuleHandler):
    """
    Check fulfilment status: partial shipment, open backlog, pending invoices.

    Compares ordered vs shipped qty and checks for invoice presence.
    Flags partial shipments and missing invoices.

    Rules: SO-STAT-003
    """

    def __init__(self):
        super().__init__(
            rule_code="FULFILMENT_CHECK",
            rule_name="Fulfilment Completeness Check"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        ordered_field = config.get("ordered_qty_field", "ordered_qty")
        shipped_field = config.get("shipped_qty_field", "shipped_qty")
        invoice_field = config.get("invoice_number_field", "invoice_number")
        partial_flag = config.get("partial_ship_flag_field", "partial_shipment_flag")
        backlog_field = config.get("open_backlog_qty_field", "open_backlog_qty")
        inv_pending_flag = config.get("invoice_pending_flag_field", "invoice_pending_flag")

        ordered = self._parse_qty(record.get(ordered_field))
        shipped = self._parse_qty(record.get(shipped_field))
        invoice = self._safe_str(record.get(invoice_field, ""))

        issues = []

        # Partial shipment detection
        if ordered is not None and shipped is not None:
            if 0 < shipped < ordered:
                record[partial_flag] = True
                record[backlog_field] = round(ordered - shipped, 4)
                issues.append(f"Partial shipment: {shipped}/{ordered}")
            else:
                record[partial_flag] = False
                record[backlog_field] = 0

        # Invoice pending detection
        if shipped is not None and shipped > 0 and not invoice:
            record[inv_pending_flag] = True
            issues.append("Shipped but no invoice")
        else:
            record[inv_pending_flag] = False

        if issues:
            return False, "; ".join(issues)

        return True, "Fulfilment complete"

    @staticmethod
    def _parse_qty(value: Any):
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None


class PartyConsistencyCheckHandler(ValidationRuleHandler):
    """
    Check that bill-to and ship-to parties match sold-to party.

    Mismatches are flagged unless the record's exception type is in the
    allowed exceptions list.

    Rules: SO-ADDR-002
    """

    def __init__(self):
        super().__init__(
            rule_code="PARTY_CHECK",
            rule_name="Party Consistency Check"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        sold_to_field = config.get("sold_to_field", "sold_to_party")
        bill_to_field = config.get("bill_to_field", "bill_to_party")
        ship_to_field = config.get("ship_to_field", "ship_to_party")
        exception_type_field = config.get("exception_type_field", "exception_type")
        allowed_exceptions = config.get("allowed_exceptions", [])
        flag_field = config.get("flag_field", "party_mismatch_flag")

        sold_to = self._safe_str(record.get(sold_to_field, "")).upper()
        bill_to = self._safe_str(record.get(bill_to_field, "")).upper()
        ship_to = self._safe_str(record.get(ship_to_field, "")).upper()
        exception_type = self._safe_str(record.get(exception_type_field, ""))

        if not sold_to:
            record[flag_field] = "MISSING_SOLD_TO"
            return False, "Sold-to party is empty"

        mismatches = []
        if bill_to and bill_to != sold_to:
            mismatches.append("bill_to")
        if ship_to and ship_to != sold_to:
            mismatches.append("ship_to")

        if not mismatches:
            record[flag_field] = "OK"
            return True, "All parties consistent"

        # Check if exception is allowed
        if exception_type and exception_type in allowed_exceptions:
            record[flag_field] = "ALLOWED_EXCEPTION"
            return True, f"Party mismatch in {', '.join(mismatches)} — allowed exception: {exception_type}"

        record[flag_field] = "MISMATCH"
        record["party_mismatches"] = mismatches
        return False, f"Party mismatch: {', '.join(mismatches)} differ from sold-to"


class OrderRelationshipDetectionHandler(EnrichmentRuleHandler):
    """
    Detect order relationships by scanning fields for keywords.

    Looks for relationship indicators (supersedes, replaces, cancels) in
    configurable fields and attempts to extract a related order reference.

    Rules: SO-DUPE-002, PO-DUPE-002 (via alias relationship_extraction)
    """

    # Pattern to extract order references (alphanumeric with optional dashes)
    ORDER_REF_PATTERN = re.compile(r'[A-Z]{0,3}[-]?\d{4,}[-/]?\d*', re.IGNORECASE)

    def __init__(self):
        super().__init__(
            rule_code="ORDER_REL",
            rule_name="Order Relationship Detection"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        indicators = config.get("relationship_indicators", {})
        indicator_fields = config.get("indicator_fields", ["notes", "comments", "description"])
        rel_type_field = config.get("relationship_type_field", "relationship_type")
        related_id_field = config.get("related_order_id_field", "related_order_id")

        # Build keyword→type mapping
        keyword_map = {}
        if isinstance(indicators, dict):
            for rel_type, keywords in indicators.items():
                for kw in keywords:
                    keyword_map[kw.lower()] = rel_type
        elif isinstance(indicators, list):
            for kw in indicators:
                keyword_map[kw.lower()] = "related"

        if not keyword_map:
            return RuleExecutionResult(
                success=False, field_name=rel_type_field,
                value_before="", value_after="",
                message="No relationship indicators configured", confidence=0.0
            )

        # Scan indicator fields
        detected_type = None
        detected_ref = None
        source_text = ""

        for field in indicator_fields:
            text = self._safe_str(record.get(field, ""))
            if not text:
                continue
            text_lower = text.lower()
            for keyword, rel_type in keyword_map.items():
                if keyword in text_lower:
                    detected_type = rel_type
                    source_text = text
                    # Try to extract order reference from the text
                    refs = self.ORDER_REF_PATTERN.findall(text)
                    if refs:
                        detected_ref = refs[0]
                    break
            if detected_type:
                break

        if not detected_type:
            return RuleExecutionResult(
                success=False, field_name=rel_type_field,
                value_before="", value_after="",
                message="No relationship indicators found", confidence=0.0
            )

        record[rel_type_field] = detected_type
        record[related_id_field] = detected_ref or "REVIEW_NEEDED"

        return RuleExecutionResult(
            success=True, field_name=rel_type_field,
            value_before="", value_after=detected_type,
            message=f"Detected relationship: {detected_type}" + (f" → {detected_ref}" if detected_ref else " (ref ambiguous)"),
            confidence=90.0 if detected_ref else 60.0,
            transformations=["relationship_detected"],
            metadata={
                "relationship_type": detected_type,
                "related_order_id": detected_ref,
                "source_text": source_text[:200],
            }
        )

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass


class ReviewQueueRoutingHandler(ValidationRuleHandler):
    """
    Route flagged records to review queues.

    Checks trigger flag(s) on record and sets status/resolution fields
    when triggered. Used for manual review routing after dedup or
    relationship detection.

    Rules: SO-DUPE-003, PO-DUPE-003 (via workflow_routing), AP-DUPE-003 (via review_routing)
    """

    def __init__(self):
        super().__init__(
            rule_code="REVIEW_QUEUE",
            rule_name="Review Queue Routing"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        # Support single or multiple trigger flags
        trigger_flags = config.get("trigger_flags", [])
        if not trigger_flags:
            single = config.get("trigger_on_flag", "")
            if single:
                trigger_flags = [single]

        trigger_values = config.get("trigger_values", [])
        if not trigger_values:
            single_val = config.get("trigger_value", True)
            trigger_values = [single_val]

        queue_name = config.get("queue_name", "DEFAULT_REVIEW")
        status_field = config.get("status_field", "review_status")
        status_value = config.get("status_value", "NEEDS_REVIEW")
        resolution_options = config.get("resolution_options", [])
        resolution_field = config.get("resolution_field", "resolution")
        never_auto = config.get("never_auto_resolve", False)

        # Check if any trigger flag matches any trigger value
        triggered = False
        trigger_detail = ""
        for flag in trigger_flags:
            flag_val = record.get(flag)
            if flag_val in trigger_values or (flag_val is True and True in trigger_values):
                triggered = True
                trigger_detail = f"{flag}={flag_val}"
                break

        if not triggered:
            return True, "No review trigger matched"

        # Route to review queue
        record[status_field] = status_value
        record["review_queue"] = queue_name
        if resolution_options:
            record[resolution_field + "_options"] = resolution_options
        if never_auto:
            record["auto_resolve_blocked"] = True

        return False, f"Routed to {queue_name}: {trigger_detail}"


class CrossEntityValidationHandler(ValidationRuleHandler):
    """
    Validate that ship-to location belongs to the same legal entity as OpCo.

    Flags cross-entity shipments unless pre-approved in configuration.

    Rules: PO-ADDR-002
    """

    def __init__(self):
        super().__init__(
            rule_code="CROSS_ENTITY",
            rule_name="Cross-Entity Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        opco_field = config.get("opco_field", "operating_company")
        bill_to_bu_field = config.get("bill_to_bu_field", "bill_to_business_unit")
        ship_to_field = config.get("ship_to_location_field", "ship_to_location")
        allow_cross = config.get("allow_cross_entity_if_configured", False)
        approved_pairs = config.get("approved_cross_entity_pairs", [])
        flag_field = config.get("flag_field", "cross_entity_flag")
        flag_value = config.get("flag_value", "CROSS_ENTITY_MISMATCH")

        opco = self._safe_str(record.get(opco_field, "")).upper()
        bill_to_bu = self._safe_str(record.get(bill_to_bu_field, "")).upper()
        ship_to = self._safe_str(record.get(ship_to_field, "")).upper()

        if not opco or not ship_to:
            record[flag_field] = "INCOMPLETE"
            return False, "Missing OpCo or ship-to location"

        # Simple entity check: ship-to should share prefix with OpCo
        # or bill-to BU should match ship-to's entity prefix
        same_entity = (
            ship_to.startswith(opco)
            or opco in ship_to
        )

        if same_entity:
            record[flag_field] = "OK"
            return True, "Ship-to location matches legal entity"

        # Check approved cross-entity pairs
        if allow_cross and approved_pairs:
            pair_key = f"{opco}:{ship_to}"
            reverse_key = f"{ship_to}:{opco}"
            approved_set = {p.upper() for p in approved_pairs}
            if pair_key in approved_set or reverse_key in approved_set:
                record[flag_field] = "APPROVED_CROSS_ENTITY"
                return True, f"Cross-entity approved: {pair_key}"

        record[flag_field] = flag_value
        return False, f"Cross-entity mismatch: OpCo={opco}, Ship-to={ship_to}"


class COASegmentMappingHandler(TransformationRuleHandler):
    """
    Split a concatenated COA (Chart of Accounts) string into named segments.

    Splits by delimiter and maps positional segments to named fields.
    Populates defaults for blank segments when configured.

    Rules: PO-DIST-001
    """

    def __init__(self):
        super().__init__(
            rule_code="COA_MAP",
            rule_name="COA Segment Mapping"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "charge_account")
        delimiter = config.get("delimiter", "-")
        segment_map = config.get("segment_map", {})
        populate_defaults = config.get("populate_defaults_where_blank", False)
        default_values = config.get("default_values", {})

        raw = self._safe_str(record.get(source_field, ""))
        if not raw:
            return RuleExecutionResult(
                success=False, field_name=source_field,
                value_before="", value_after="",
                message=f"Empty COA field: {source_field}", confidence=0.0
            )

        parts = raw.split(delimiter)
        mapped = {}
        for position_str, field_name in segment_map.items():
            position = int(position_str)
            if position < len(parts):
                val = parts[position].strip()
                if not val and populate_defaults and field_name in default_values:
                    val = default_values[field_name]
                    mapped[field_name] = val
                    record[field_name] = val
                else:
                    mapped[field_name] = val
                    record[field_name] = val
            elif populate_defaults and field_name in default_values:
                val = default_values[field_name]
                mapped[field_name] = val
                record[field_name] = val
            else:
                mapped[field_name] = ""
                record[field_name] = ""

        return RuleExecutionResult(
            success=True, field_name=source_field,
            value_before=raw,
            value_after=f"{len(mapped)} segments mapped",
            message=f"COA split into {len(mapped)} segment(s): {', '.join(mapped.keys())}",
            confidence=95.0 if len(parts) >= len(segment_map) else 70.0,
            transformations=["coa_segments_mapped"],
            metadata={"segments": mapped, "parts_found": len(parts), "segments_defined": len(segment_map)}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class CreditMemoLinkageHandler(EnrichmentRuleHandler):
    """
    Detect credit memos and link them to base invoices.

    Identifies credit memos by negative amount, type field, or prefix.
    Strips prefix from reference to derive base invoice ID and sets
    relationship fields.

    Rules: AP-DUPE-002
    """

    def __init__(self):
        super().__init__(
            rule_code="CREDIT_LINK",
            rule_name="Credit Memo Linkage"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        detect_conditions = config.get("detect_credit_by", [])
        match_field = config.get("base_invoice_match_field", "invoice_number")
        strip_prefixes = config.get("strip_prefix", [])
        output_field = config.get("output_field", "base_invoice_ref")
        rel_field = config.get("relationship_field", "document_relationship")
        rel_value = config.get("relationship_value", "CREDIT_MEMO")
        net_flag = config.get("net_liability_flag", "net_liability_check")

        is_credit = False
        detection_method = ""

        for condition in detect_conditions:
            cond_type = condition.get("type", "")

            if cond_type == "negative_amount":
                amount_field = condition.get("field", "amount")
                try:
                    amount = float(record.get(amount_field, 0))
                    if amount < 0:
                        is_credit = True
                        detection_method = "negative_amount"
                        break
                except (ValueError, TypeError):
                    pass

            elif cond_type == "field_value":
                field = condition.get("field", "invoice_type")
                expected = condition.get("value", "CREDIT")
                actual = self._safe_str(record.get(field, "")).upper()
                if actual == expected.upper():
                    is_credit = True
                    detection_method = "field_value"
                    break

            elif cond_type == "prefix":
                field = condition.get("field", match_field)
                prefixes = condition.get("prefixes", ["CM-", "CR-"])
                val = self._safe_str(record.get(field, ""))
                for pfx in prefixes:
                    if val.upper().startswith(pfx.upper()):
                        is_credit = True
                        detection_method = "prefix"
                        break
                if is_credit:
                    break

        if not is_credit:
            return RuleExecutionResult(
                success=False, field_name=output_field,
                value_before="", value_after="",
                message="Not a credit memo", confidence=0.0
            )

        # Derive base invoice reference
        ref_value = self._safe_str(record.get(match_field, ""))
        base_ref = ref_value
        for pfx in strip_prefixes:
            if base_ref.upper().startswith(pfx.upper()):
                base_ref = base_ref[len(pfx):]
                break

        record[output_field] = base_ref
        record[rel_field] = rel_value
        record[net_flag] = True

        return RuleExecutionResult(
            success=True, field_name=output_field,
            value_before=ref_value, value_after=base_ref,
            message=f"Credit memo detected ({detection_method}), linked to base invoice: {base_ref}",
            confidence=90.0,
            transformations=["credit_memo_linked"],
            metadata={
                "detection_method": detection_method,
                "base_invoice_ref": base_ref,
                "relationship": rel_value,
            }
        )

    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]):
        pass
