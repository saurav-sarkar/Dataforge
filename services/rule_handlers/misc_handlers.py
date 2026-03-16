"""
Phone, Geocoding, and Formatting Rule Handlers
===============================================

Handlers for:
- DC_PHONE_001: Phone E.164 Standardization
- DC_GEO_001: OSM Geocoding & Validation
- DC_FMT_001: CAPS Formatting

Author: DataForge AI
Date: 2026-01-12
"""

from typing import Dict, List, Any, Optional, Tuple
import re
from .base import (
    RuleHandler,
    RuleExecutionResult,
    ValidationRuleHandler,
    TransformationRuleHandler,
    EnrichmentRuleHandler
)


class PhoneStandardizationHandler(TransformationRuleHandler):
    """
    Handler for phone number standardization.

    Supports:
    - DC_PHONE_001: E.164 formatting
    - CUST-COMM-002/003, SUPP-COMM-003, EMP-CONTACT-002, CONT-G-002:
      Config-driven source/target fields, comment extraction, on_invalid behavior
    """

    def __init__(self):
        super().__init__(
            rule_code="DC_PHONE_001",
            rule_name="Standardize Phone Numbers to E.164"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute phone number standardization."""

        source_field = config.get("source_field", "phone_original")
        target_field = config.get("target_field", "phone_clean")
        phone = self._safe_str(record.get(source_field, ""))

        if not phone:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=phone, value_after=phone,
                message="Empty phone number", confidence=0.0
            )

        original_phone = phone

        # Strip and optionally preserve comments
        extracted_comment = None
        if config.get("strip_comments", True):
            phone, extracted_comment = self._strip_comments_with_capture(phone)

        # Store extracted comment if configured
        move_comments_to = config.get("move_comments_to")
        if move_comments_to and extracted_comment:
            record[move_comments_to] = extracted_comment

        # Extract digits only
        digits = re.sub(r'\D', '', phone)

        # Validate length
        min_length = config.get("min_length", 10)
        max_length = config.get("max_length", 15)
        on_invalid = config.get("on_invalid", "REJECT")

        if len(digits) < min_length or len(digits) > max_length:
            msg = f"Phone {'too short' if len(digits) < min_length else 'too long'}: {len(digits)} digits"
            if on_invalid == "FLAG_AND_STORE":
                record["phone_validation_status"] = "INVALID_LENGTH"
                return RuleExecutionResult(
                    success=True, field_name=target_field,
                    value_before=original_phone, value_after=original_phone,
                    message=f"{msg} (flagged)", confidence=30.0,
                    transformations=["flagged_invalid_length"],
                    metadata={"digits": len(digits), "validation_status": "INVALID_LENGTH"}
                )
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=original_phone, value_after=original_phone,
                message=msg, confidence=0.0
            )

        # Format to E.164
        country_code = config.get("default_country_code", "+1")
        if len(digits) > 10:
            formatted = f"+{digits}"
        else:
            cc_digits = country_code.lstrip("+")
            formatted = f"+{cc_digits}{digits}"

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=original_phone, value_after=formatted,
            message="Standardized to E.164 format",
            confidence=95.0, transformations=["e164_formatted"],
            metadata={"digits": len(digits), "comment": extracted_comment}
        )

    @staticmethod
    def _strip_comments_with_capture(phone: str) -> Tuple[str, Optional[str]]:
        """Remove comments, return (cleaned_phone, extracted_comment)."""
        comment = None
        # Capture text in parentheses (not digits-only like area codes)
        paren_match = re.search(r'\(([^)]*[a-zA-Z][^)]*)\)', phone)
        if paren_match:
            comment = paren_match.group(1).strip()
            phone = phone.replace(paren_match.group(0), '')

        # Capture extension/comment after keywords
        ext_match = re.search(r'\b(ask for|ext\.?|extension)\b\s*(.*)', phone, re.IGNORECASE)
        if ext_match:
            ext_text = ext_match.group(0).strip()
            comment = ext_text if not comment else f"{comment}; {ext_text}"
            phone = phone[:ext_match.start()]

        return phone.strip(), comment

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class OSMGeocodingHandler(EnrichmentRuleHandler):
    """
    Handler for DC_GEO_001 - OSM Geocoding & Validation
    
    Uses OpenStreetMap Nominatim API for geocoding.
    Implements ADDR-US-004 PO Box detection.
    """
    
    def __init__(self):
        super().__init__(
            rule_code="DC_GEO_001",
            rule_name="OSM Geocoding & Validation"
        )
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute OSM geocoding"""
        
        # Build address string
        address_parts = []
        
        address1 = self._safe_str(record.get("address1_clean") or record.get("address1_original", ""))
        city = self._safe_str(record.get("city_clean") or record.get("city_original", ""))
        state = self._safe_str(record.get("state_clean") or record.get("state_original", ""))
        postal_code = self._safe_str(record.get("postal_code_clean") or record.get("zip_clean", ""))
        country = self._safe_str(record.get("country_clean", "US"))
        
        if not address1 or not city:
            return RuleExecutionResult(
                success=False,
                field_name="geocoding_status",
                value_before="NOT_ATTEMPTED",
                value_after="INSUFFICIENT_DATA",
                message="Missing address1 or city for geocoding",
                confidence=0.0
            )
        
        # Check if PO Box (skip geocoding if configured)
        if config.get("detect_po_box", True):
            if self._is_po_box(address1):
                record["address_type"] = "PO_BOX"
                
                if config.get("skip_po_boxes", False):
                    return RuleExecutionResult(
                        success=True,
                        field_name="geocoding_status",
                        value_before="NOT_ATTEMPTED",
                        value_after="SKIPPED_PO_BOX",
                        message="PO Box detected, geocoding skipped",
                        confidence=100.0,
                        transformations=["po_box_detected"],
                        metadata={"address_type": "PO_BOX"}
                    )
        
        # Build full address string
        address_parts = [address1, city]
        if state:
            address_parts.append(state)
        if postal_code:
            address_parts.append(postal_code)
        if country:
            address_parts.append(country)
        
        full_address = ", ".join(address_parts)
        
        # NOTE: Actual OSM API call would go here
        # For now, we'll return a placeholder result
        # The actual implementation should use the OSM service
        
        return RuleExecutionResult(
            success=True,
            field_name="geocoding_status",
            value_before="NOT_ATTEMPTED",
            value_after="READY_FOR_GEOCODING",
            message=f"Address prepared for geocoding: {full_address}",
            confidence=100.0,
            transformations=["address_formatted"],
            metadata={
                "full_address": full_address,
                "requires_api_call": True
            }
        )
    
    def _is_po_box(self, address: str) -> bool:
        """Detect if address is a PO Box"""
        address_upper = address.upper()
        po_box_patterns = [
            r'\bP\.?O\.?\s*BOX\b',
            r'\bPOST\s*OFFICE\s*BOX\b',
            r'\bPO\s*BOX\b',
        ]
        return any(re.search(pattern, address_upper) for pattern in po_box_patterns)
    
    def _enrich(self, record: Dict[str, Any], config: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
        """Not used - execute() implements full logic"""
        pass


class TextCaseConversionHandler(TransformationRuleHandler):
    """
    Handler for DC_FMT_001 - Convert Text to UPPER CASE
    
    Implements ADDR-G-006, CUST-G-004, SUPP-G-004.
    """
    
    def __init__(self):
        super().__init__(
            rule_code="DC_FMT_001",
            rule_name="Convert Text to UPPER CASE"
        )
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute CAPS conversion"""
        
        # Get fields to apply CAPS to
        apply_to_fields = config.get("apply_to_fields", [
            "entity_name_clean",
            "attention",
            "address1_clean",
            "address2_clean",
            "city_clean",
            "state_clean"
        ])
        
        exclude_fields = config.get("exclude_fields", ["email", "website"])
        
        # Track transformations
        fields_transformed = []
        
        for field in apply_to_fields:
            if field in exclude_fields:
                continue
            
            value = record.get(field)
            if value and isinstance(value, str):
                original_value = value
                
                # Apply transformations
                transformed = value.upper()
                
                # Remove extra spaces if configured
                if config.get("remove_extra_spaces", True):
                    transformed = self._normalize_spaces(transformed)
                
                # Normalize apostrophes if configured
                if config.get("normalize_apostrophes", True):
                    transformed = self._normalize_apostrophes(transformed)
                
                # Update record
                if transformed != original_value:
                    record[field] = transformed
                    fields_transformed.append(field)
        
        if not fields_transformed:
            # Already compliant — pass with identical before/after (no detail record created)
            return RuleExecutionResult(
                success=True,
                field_name="formatting_status",
                value_before="NO_CHANGES",
                value_after="NO_CHANGES",
                message="All fields already uppercase",
                confidence=100.0
            )

        # Use 'fields_changed' key — executor reads this for multi-field detail records
        return RuleExecutionResult(
            success=True,
            field_name="formatting_status",
            value_before="NOT_APPLIED",
            value_after="CAPS_APPLIED",
            message=f"Applied CAPS to {len(fields_transformed)} field(s): {', '.join(fields_transformed)}",
            confidence=100.0,
            transformations=["caps_applied", "spaces_normalized", "apostrophes_normalized"],
            metadata={"fields_changed": fields_transformed}
        )
    
    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class MissingFieldDetectionHandler(ValidationRuleHandler):
    """
    Handler for detecting missing required fields in source records.

    Config:
        required_fields: List of field names the rule needs
        flag_field: Field name to report against (default: "missing_field")
    """

    def __init__(self):
        super().__init__(
            rule_code="DC_MISSING_FIELD",
            rule_name="Missing Field Detection"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        required_fields = config.get("required_fields", [])
        flag_field = config.get("flag_field", "missing_field")

        if not required_fields:
            return RuleExecutionResult(
                success=True, field_name=flag_field,
                value_before=None, value_after="NO_REQUIRED_FIELDS",
                message="No required fields configured", confidence=100.0
            )

        missing = []
        for field in required_fields:
            val = record.get(field)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing.append(field)

        if not missing:
            return RuleExecutionResult(
                success=True, field_name=flag_field,
                value_before=None, value_after="FIELD_PRESENT",
                message="All required fields present", confidence=100.0
            )

        return RuleExecutionResult(
            success=False, field_name=flag_field,
            value_before=None,
            value_after=f"FIELD_MISSING: {', '.join(missing)}",
            message=f"Missing required fields: {', '.join(missing)}",
            confidence=0.0,
            metadata={"missing_fields": missing}
        )

    def _validate(self, record: Dict[str, Any], config: Dict[str, Any]) -> tuple:
        # Not used — execute() implements full logic
        pass


class EmailNormalizationHandler(TransformationRuleHandler):
    """
    Handler for email normalization.

    Supports:
    - DC_EMAIL_001: Basic domain lowercasing
    - CUST-COMM-001, SUPP-COMM-001, CONT-G-001: Format validation, on_invalid flag
    - EMP-CONTACT-001: Primary email identification by domain priority
    """

    # Basic email validation pattern
    EMAIL_PATTERN = re.compile(
        r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    )

    def __init__(self):
        super().__init__(
            rule_code="DC_EMAIL_001",
            rule_name="Normalize Email Addresses"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute email normalization."""

        source_field = config.get("source_field", "email_original")
        target_field = config.get("target_field", "email_clean")
        email = self._safe_str(record.get(source_field, ""))

        if not email:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=email, value_after=email,
                message="Empty email", confidence=0.0
            )

        cleaned = email.strip()
        transformations = []
        metadata: Dict[str, Any] = {}

        # Check for @ symbol
        if "@" not in cleaned:
            on_invalid = config.get("on_invalid", "REJECT")
            if on_invalid == "FLAG_AND_STORE":
                record["email_validation_status"] = "INVALID_FORMAT"
                return RuleExecutionResult(
                    success=True, field_name=target_field,
                    value_before=email, value_after=email,
                    message="Invalid email format (no @), flagged",
                    confidence=0.0, transformations=["flagged_invalid"],
                    metadata={"validation_status": "INVALID_FORMAT"}
                )
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=email, value_after=email,
                message="Invalid email format (no @)", confidence=0.0
            )

        local, domain = cleaned.rsplit("@", 1)

        # Lowercase domain
        if config.get("lowercase_domain", True):
            domain = domain.lower()
            transformations.append("domain_lowercased")

        cleaned = f"{local}@{domain}"
        metadata["domain"] = domain

        # Format validation (CUST-COMM-001, SUPP-COMM-001)
        if config.get("validate_format", False):
            if not self.EMAIL_PATTERN.match(cleaned):
                on_invalid = config.get("on_invalid", "REJECT")
                if on_invalid == "FLAG_AND_STORE":
                    record["email_validation_status"] = "INVALID_FORMAT"
                    transformations.append("flagged_invalid_format")
                else:
                    return RuleExecutionResult(
                        success=False, field_name=target_field,
                        value_before=email, value_after=email,
                        message="Invalid email format", confidence=0.0
                    )

        # Primary email identification (EMP-CONTACT-001)
        if config.get("identify_primary", False):
            priority_domains = config.get("primary_domain_priority", [])
            is_primary = any(domain.endswith(d.lower()) for d in priority_domains)
            if is_primary:
                record["is_primary_email"] = True
                transformations.append("primary_identified")
                metadata["is_primary"] = True

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=email, value_after=cleaned,
            message="Email normalized",
            confidence=100.0, transformations=transformations or ["email_normalized"],
            metadata=metadata
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass
