"""
Bank & Payment Rule Handlers
==============================

Handlers for bank account normalization and validation:
- SUPP-BANK-001: Bank field separation (IBAN, BIC, routing, IFSC extraction)
- SUPP-BANK-002/003: Bank format validation (IBAN length, IFSC pattern, completeness)

Author: DataForge AI
Date: 2026-02-20
"""

from typing import Dict, List, Any, Optional, Tuple
import re
from .base import RuleExecutionResult, TransformationRuleHandler, ValidationRuleHandler


class BankFieldSeparationHandler(TransformationRuleHandler):
    """
    Parse mixed bank account fields and extract into separate named fields.

    Extracts IBAN, BIC/SWIFT, routing numbers, and IFSC codes from
    combined or free-text bank information fields.

    Rules: SUPP-BANK-001
    """

    IBAN_PATTERN = re.compile(r'\b([A-Z]{2}\d{2}[A-Z0-9]{4,30})\b')
    BIC_PATTERN = re.compile(r'\b([A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?)\b')
    ROUTING_PATTERN = re.compile(r'\b(\d{9})\b')
    IFSC_PATTERN = re.compile(r'\b([A-Z]{4}0[A-Z0-9]{6})\b')

    def __init__(self):
        super().__init__(
            rule_code="BANK_SEP",
            rule_name="Bank Field Separation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        source_field = config.get("source_field", "bank_details")
        bank_text = self._safe_str(record.get(source_field, ""))

        if not bank_text:
            return RuleExecutionResult(
                success=False, field_name="bank_separation",
                value_before="", value_after="",
                message="No bank details to parse", confidence=0.0
            )

        extracted = {}
        transformations = []

        # Extract IBAN
        if config.get("extract_iban", True):
            iban = self._extract_iban(bank_text)
            if iban:
                normalized = iban.replace(" ", "") if config.get("normalize_iban", True) else iban
                record["iban"] = normalized
                extracted["iban"] = normalized
                transformations.append("iban_extracted")

        # Extract BIC/SWIFT
        if config.get("extract_bic", True):
            bic = self._extract_bic(bank_text, extracted.get("iban", ""))
            if bic:
                record["bic_swift"] = bic
                extracted["bic_swift"] = bic
                transformations.append("bic_extracted")

        # Extract routing number (US)
        if config.get("extract_routing", True):
            routing = self._extract_routing(bank_text, extracted)
            if routing:
                record["routing_number"] = routing
                extracted["routing_number"] = routing
                transformations.append("routing_extracted")

        # Extract IFSC (India)
        if config.get("extract_ifsc", True):
            ifsc = self._extract_ifsc(bank_text, extracted)
            if ifsc:
                record["ifsc_code"] = ifsc
                extracted["ifsc_code"] = ifsc
                transformations.append("ifsc_extracted")

        if not transformations:
            return RuleExecutionResult(
                success=False, field_name="bank_separation",
                value_before=bank_text, value_after=bank_text,
                message="No bank codes found in text", confidence=30.0
            )

        return RuleExecutionResult(
            success=True, field_name="bank_separation",
            value_before=bank_text,
            value_after=f"Extracted: {', '.join(extracted.keys())}",
            message=f"Separated {len(extracted)} bank field(s)",
            confidence=90.0, transformations=transformations,
            metadata={**extracted, "fields_changed": list(extracted.keys())}
        )

    def _extract_iban(self, text: str) -> Optional[str]:
        """Extract IBAN from text."""
        # Look for labeled IBAN first
        labeled = re.search(r'IBAN[:\s]*([A-Z]{2}\d{2}[\sA-Z0-9]+)', text, re.IGNORECASE)
        if labeled:
            candidate = labeled.group(1).replace(" ", "").upper()
            if 15 <= len(candidate) <= 34:
                return candidate
        # Fall back to pattern match
        match = self.IBAN_PATTERN.search(text.upper().replace(" ", ""))
        if match and len(match.group(1)) >= 15:
            return match.group(1)
        return None

    def _extract_bic(self, text: str, iban: str = "") -> Optional[str]:
        """Extract BIC/SWIFT code from text."""
        labeled = re.search(r'(?:BIC|SWIFT)[:\s]*([A-Z]{4}[A-Z]{2}[A-Z0-9]{2,5})', text, re.IGNORECASE)
        if labeled:
            return labeled.group(1).upper()
        # Pattern match — exclude the IBAN portion
        remaining = text.upper()
        if iban:
            remaining = remaining.replace(iban, "")
        match = self.BIC_PATTERN.search(remaining)
        if match:
            candidate = match.group(1)
            if 8 <= len(candidate) <= 11:
                return candidate
        return None

    def _extract_routing(self, text: str, already_extracted: Dict) -> Optional[str]:
        """Extract US routing number (9 digits)."""
        # Skip if we already got an IBAN (to avoid false positives)
        if already_extracted.get("iban"):
            return None
        labeled = re.search(r'(?:routing|ABA|RTN)[:\s#]*(\d{9})', text, re.IGNORECASE)
        if labeled:
            return labeled.group(1)
        return None

    def _extract_ifsc(self, text: str, already_extracted: Dict) -> Optional[str]:
        """Extract Indian IFSC code."""
        labeled = re.search(r'IFSC[:\s]*([A-Z]{4}0[A-Z0-9]{6})', text, re.IGNORECASE)
        if labeled:
            return labeled.group(1).upper()
        match = self.IFSC_PATTERN.search(text.upper())
        if match:
            return match.group(1)
        return None

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        pass


class BankValidationHandler(ValidationRuleHandler):
    """
    Validate bank account details (IBAN, IFSC, routing number format and completeness).

    Country-specific validation rules:
    - IBAN: Length by country, structure check
    - IFSC: Indian bank branch pattern
    - Routing: US 9-digit pattern
    - Completeness: Required fields for payment processing

    Rules: SUPP-BANK-002, SUPP-BANK-003
    """

    def __init__(self):
        super().__init__(
            rule_code="BANK_VALID",
            rule_name="Bank Validation"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        issues = []

        # IBAN validation
        iban = self._safe_str(record.get("iban", ""))
        if iban:
            iban_lengths = config.get("iban_length_by_country", {})
            country_prefix = iban[:2]
            expected_len = iban_lengths.get(country_prefix)
            if expected_len and len(iban) != expected_len:
                issues.append(f"IBAN length {len(iban)} != expected {expected_len} for {country_prefix}")

        # IFSC validation
        ifsc = self._safe_str(record.get("ifsc_code", ""))
        if ifsc:
            ifsc_pattern = config.get("ifsc_pattern", r'^[A-Z]{4}0[A-Z0-9]{6}$')
            if not re.match(ifsc_pattern, ifsc):
                issues.append(f"IFSC '{ifsc}' does not match pattern")

        # Routing number validation
        routing = self._safe_str(record.get("routing_number", ""))
        if routing:
            routing_pattern = config.get("routing_pattern", r'^\d{9}$')
            if not re.match(routing_pattern, routing):
                issues.append(f"Routing '{routing}' does not match pattern")

        # Completeness check
        required_bank_fields = config.get("required_fields", [])
        for field in required_bank_fields:
            val = self._safe_str(record.get(field, ""))
            if not val:
                issues.append(f"Missing required bank field: {field}")

        if issues:
            if config.get("flag_invalid", True):
                record["bank_validation_status"] = "INVALID"
                record["bank_validation_issues"] = issues
            return False, "; ".join(issues)

        return True, "Bank details are valid"
