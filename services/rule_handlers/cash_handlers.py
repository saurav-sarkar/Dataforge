"""
Cash & Bank Rule Handlers
==========================

Handlers for Cash & Bank module rules:
- CASH-OBAL-001: Opening balance reconciliation (GL vs bank statement)
- CASH-BS-002: Debit/credit normalization (DR/CR indicator + sign convention)
- CASH-CONTROL-003: Audit trail enforcement (metadata completeness check)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Tuple
import re
from .base import (
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler,
)


class OpeningBalanceReconciliationHandler(ValidationRuleHandler):
    """
    Reconcile opening balance between GL source and bank statement.

    Compares GL balance vs bank statement balance within a tolerance.
    Flags differences and optionally documents in-transit items.

    Rules: CASH-OBAL-001
    """

    def __init__(self):
        super().__init__(
            rule_code="OB_RECON",
            rule_name="Opening Balance Reconciliation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        gl_field = config.get("gl_source_field", "gl_balance")
        bank_field = config.get("bank_stmt_field", "bank_statement_balance")
        tolerance = config.get("tolerance_amount", 0.01)
        on_diff = config.get("on_difference", "FLAG_ONLY")
        require_recon = config.get("require_recon_file", False)
        recon_field = config.get("recon_file_field", "recon_file_reference")
        flag_field = config.get("flag_field", "recon_status")
        diff_field = config.get("diff_field", "recon_difference")
        intransit_field = config.get("intransit_flag_field", "intransit_status")

        # Parse balances
        gl_bal = self._parse_num(record.get(gl_field))
        bank_bal = self._parse_num(record.get(bank_field))

        if gl_bal is None:
            record[flag_field] = "MISSING_GL_BALANCE"
            return False, f"Cannot parse GL balance: {record.get(gl_field)}"

        if bank_bal is None:
            record[flag_field] = "MISSING_BANK_BALANCE"
            return False, f"Cannot parse bank statement balance: {record.get(bank_field)}"

        diff = round(gl_bal - bank_bal, 2)
        record[diff_field] = diff
        abs_diff = abs(diff)

        # Check recon file if required
        recon_missing = False
        if require_recon:
            recon_ref = str(record.get(recon_field, "") or "").strip()
            if not recon_ref:
                recon_missing = True

        if abs_diff <= tolerance:
            record[flag_field] = "RECONCILED"
            if on_diff == "DOCUMENT_AS_IN_TRANSIT" and diff != 0:
                record[intransit_field] = "IN_TRANSIT_MINOR"
            msg = f"Reconciled: GL={gl_bal}, Bank={bank_bal}, diff={diff}"
            if recon_missing:
                record[flag_field] = "RECONCILED_NO_RECON_FILE"
                msg += " (recon file reference missing)"
                return False, msg
            return True, msg

        # Outside tolerance
        record[flag_field] = "OUTSIDE_TOLERANCE"
        if on_diff == "DOCUMENT_AS_IN_TRANSIT":
            record[intransit_field] = "IN_TRANSIT"
        msg = f"Outside tolerance: GL={gl_bal}, Bank={bank_bal}, diff={diff}, tolerance={tolerance}"
        if recon_missing:
            msg += " (recon file reference missing)"
        return False, msg

    @staticmethod
    def _parse_num(value: Any):
        if value is None:
            return None
        try:
            s = str(value).strip()
            return float(s) if s else None
        except (ValueError, TypeError):
            return None


class DebitCreditNormalizationHandler(TransformationRuleHandler):
    """
    Normalize debit/credit indicators and apply sign convention.

    Matches DR/CR indicator against configurable pattern lists, normalizes
    the indicator, and applies sign convention to amounts. Flags ambiguous
    records where indicator cannot be determined.

    Rules: CASH-BS-002
    """

    def __init__(self):
        super().__init__(
            rule_code="DC_NORM",
            rule_name="Debit Credit Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        dc_field = config.get("dc_indicator_field", "dc_indicator")
        amount_field = config.get("amount_field", "amount")
        norm_dc_field = config.get("normalized_dc_field", "normalized_dc")
        norm_amt_field = config.get("normalized_amount_field", "normalized_amount")
        dr_patterns = config.get("dr_patterns", ["DR", "D", "DEBIT"])
        cr_patterns = config.get("cr_patterns", ["CR", "C", "CREDIT"])
        sign_conv = config.get("sign_convention", {"DR": -1, "CR": 1})
        flag_ambiguous = config.get("flag_ambiguous", True)
        ambiguous_field = config.get("ambiguous_flag_field", "dc_status")

        raw_indicator = str(record.get(dc_field, "") or "").strip().upper()
        raw_amount = record.get(amount_field)

        # Parse amount
        try:
            amount = float(raw_amount) if raw_amount is not None and str(raw_amount).strip() else None
        except (ValueError, TypeError):
            amount = None

        if amount is None:
            return RuleExecutionResult(
                success=False, field_name=amount_field,
                value_before=str(raw_amount), value_after=str(raw_amount),
                message=f"Cannot parse amount: {raw_amount}",
                confidence=0.0
            )

        # Match indicator
        dc_type = None
        if any(raw_indicator == p.upper() for p in dr_patterns):
            dc_type = "DR"
        elif any(raw_indicator == p.upper() for p in cr_patterns):
            dc_type = "CR"

        # Infer from amount sign if indicator not matched
        if dc_type is None and raw_indicator:
            # Try partial match
            if any(p.upper() in raw_indicator for p in dr_patterns):
                dc_type = "DR"
            elif any(p.upper() in raw_indicator for p in cr_patterns):
                dc_type = "CR"

        if dc_type is None:
            # Infer from sign
            if amount < 0:
                dc_type = "DR"
            elif amount > 0:
                dc_type = "CR"
            else:
                # Truly ambiguous
                if flag_ambiguous:
                    record[ambiguous_field] = "AMBIGUOUS"
                record[norm_dc_field] = ""
                record[norm_amt_field] = 0.0
                return RuleExecutionResult(
                    success=True, field_name=norm_dc_field,
                    value_before=raw_indicator, value_after="AMBIGUOUS",
                    message="Cannot determine DR/CR for zero amount with no indicator",
                    confidence=30.0, transformations=["flagged_ambiguous"],
                    metadata={"ambiguous": True}
                )

        # Apply normalization
        multiplier = sign_conv.get(dc_type, 1)
        normalized_amount = round(abs(amount) * multiplier, 2)

        record[norm_dc_field] = dc_type
        record[norm_amt_field] = normalized_amount
        if flag_ambiguous:
            record[ambiguous_field] = "RESOLVED"

        return RuleExecutionResult(
            success=True, field_name=norm_dc_field,
            value_before=raw_indicator, value_after=dc_type,
            message=f"Normalized: {raw_indicator} -> {dc_type}, amount {amount} -> {normalized_amount}",
            confidence=100.0 if raw_indicator else 70.0,
            transformations=["dc_normalized", "amount_signed"],
            metadata={"dc_type": dc_type, "multiplier": multiplier, "original_amount": amount}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]):
        pass


class AuditTrailEnforcementHandler(ValidationRuleHandler):
    """
    Validate presence and quality of audit metadata fields.

    Checks that required audit fields (created_by, approved_by, etc.) are
    present and not filled with sentinel values (N/A, TBD, UNKNOWN).

    Rules: CASH-CONTROL-003, GL-AUD-001 (Phase 7)
    """

    def __init__(self):
        super().__init__(
            rule_code="AUDIT_TRAIL",
            rule_name="Audit Trail Enforcement"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        audit_fields = config.get("audit_fields", ["created_by", "created_date", "approved_by", "approved_date"])
        require_all = config.get("require_all_fields", True)
        flag_field = config.get("flag_field", "audit_status")
        sentinels = config.get("empty_sentinels", ["N/A", "TBD", "UNKNOWN", "NA", "NONE", "-", ""])

        sentinel_set = {s.upper().strip() for s in sentinels}

        missing = []
        present = []
        for field in audit_fields:
            raw = str(record.get(field, "") or "").strip()
            if raw.upper() in sentinel_set:
                missing.append(field)
            else:
                present.append(field)

        if not missing:
            record[flag_field] = "COMPLETE_AUDIT_TRAIL"
            return True, f"All {len(audit_fields)} audit fields present"

        all_missing = len(missing) == len(audit_fields)

        if require_all and missing:
            flag = "NO_AUDIT_TRAIL" if all_missing else "INCOMPLETE_AUDIT_TRAIL"
            record[flag_field] = flag
            record["missing_audit_fields"] = missing
            return False, f"{flag}: missing {', '.join(missing)}"

        # require_all = False: only flag if ALL are missing
        if all_missing:
            record[flag_field] = "NO_AUDIT_TRAIL"
            record["missing_audit_fields"] = missing
            return False, f"NO_AUDIT_TRAIL: all {len(audit_fields)} audit fields missing"

        record[flag_field] = "PARTIAL_AUDIT_TRAIL"
        record["missing_audit_fields"] = missing
        return True, f"Partial audit trail: {len(present)}/{len(audit_fields)} fields present"
