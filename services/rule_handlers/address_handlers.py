"""
Address Rule Handlers
====================

Handlers for address cleaning rules:
- DC_ADDR_001: Parse Multi-line Addresses
- DC_ADDR_002: Extract Suite/Unit to Address2
- DC_ADDR_003: Country Code Standardization (NEW - Handbook ADDR-G-004)
- DC_ADDR_004: Address Validation & Flagging (NEW - Handbook ADDR-G-007/008)

Author: DataForge AI
Date: 2026-01-12
"""

from typing import Dict, List, Any, Optional, Tuple
import re
from .base import (
    RuleHandler,
    RuleExecutionResult,
    TransformationRuleHandler,
    ValidationRuleHandler
)


class AddressMultilineParserHandler(TransformationRuleHandler):
    """
    Handler for DC_ADDR_001 - Parse Multi-line Addresses
    
    Splits multi-line addresses and extracts attention lines (C/o, Attn:).
    """
    
    def __init__(self):
        super().__init__(
            rule_code="DC_ADDR_001",
            rule_name="Parse Multi-line Addresses"
        )
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute multi-line address parsing"""
        
        address1 = self._safe_str(record.get("address1_original", ""))
        
        if not address1:
            return RuleExecutionResult(
                success=False,
                field_name="address1_clean",
                value_before=address1,
                value_after=address1,
                message="Empty address",
                confidence=0.0
            )
        
        # Check if multi-line (contains newline)
        split_on = config.get("split_on", "\\n")
        if split_on not in address1 and "\n" not in address1:
            return RuleExecutionResult(
                success=True,
                field_name="address1_clean",
                value_before=address1,
                value_after=address1,
                message="Single-line address, no parsing needed",
                confidence=100.0
            )
        
        # Split lines
        lines = [line.strip() for line in address1.split("\n") if line.strip()]
        
        if len(lines) < 2:
            return RuleExecutionResult(
                success=False,
                field_name="address1_clean",
                value_before=address1,
                value_after=address1,
                message="Only one line found",
                confidence=100.0
            )
        
        # Extract attention line if present
        attention_patterns = config.get("attention_patterns", ["C/O", "ATTN:", "ATTENTION:", "CARE OF"])
        attention_line = None
        street_lines = []
        
        for line in lines:
            if self._is_attention_line(line, attention_patterns):
                attention_line = line
            else:
                street_lines.append(line)
        
        # Combine remaining lines as street address
        cleaned_address = " ".join(street_lines)
        
        # Store attention in record if found
        transformations = ["multiline_split"]
        metadata = {"lines_found": len(lines)}
        
        if attention_line:
            record["attention"] = attention_line.upper()
            transformations.append("attention_extracted")
            metadata["attention"] = attention_line
        
        return RuleExecutionResult(
            success=True,
            field_name="address1_clean",
            value_before=address1,
            value_after=cleaned_address,
            message=f"Split {len(lines)} lines" + (", extracted attention" if attention_line else ""),
            confidence=100.0,
            transformations=transformations,
            metadata=metadata
        )
    
    def _is_attention_line(self, line: str, patterns: List[str]) -> bool:
        """Check if line is an attention line"""
        line_upper = line.upper()
        return any(pattern.upper() in line_upper for pattern in patterns)
    
    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class AddressComponentParserHandler(TransformationRuleHandler):
    """
    Handler for DC_ADDR_002 - Extract Suite/Unit to Address2
    
    Extracts suite, unit, apartment, floor from address1.
    """
    
    def __init__(self):
        super().__init__(
            rule_code="DC_ADDR_002",
            rule_name="Extract Suite/Unit to Address2"
        )
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute suite/unit extraction"""
        
        address1 = self._safe_str(
            record.get("address1_clean") or record.get("address1_original", "")
        )
        
        if not address1:
            return RuleExecutionResult(
                success=False,
                field_name="address1_clean",
                value_before=address1,
                value_after=address1,
                message="Empty address",
                confidence=0.0
            )
        
        # Get extraction patterns
        patterns = config.get("extract_patterns", [
            r'Suite\s*#?\s*(\d+)',
            r'Ste\.?\s*(\w+)',
            r'Unit\s*(\d+)',
            r'Apt\.?\s*(\w+)',
            r'Floor\s*(\d+)',
            r'Fl\.?\s*(\d+)',
            r'#\s*(\d+)'
        ])
        
        # Try to extract suite/unit
        extracted_component = None
        cleaned_address = address1
        
        for pattern in patterns:
            match = re.search(pattern, address1, re.IGNORECASE)
            if match:
                # Extract the component
                full_match = match.group(0)
                component_value = match.group(1)
                
                # Determine component type
                component_type = self._determine_component_type(full_match)
                
                # Format component
                if config.get("normalize_format", True):
                    extracted_component = f"{component_type} {component_value}".upper()
                else:
                    extracted_component = full_match.upper()
                
                # Remove from address1
                cleaned_address = address1.replace(full_match, "").strip()
                cleaned_address = self._normalize_spaces(cleaned_address)
                
                break
        
        if not extracted_component:
            return RuleExecutionResult(
                success=False,
                field_name="address1_clean",
                value_before=address1,
                value_after=address1,
                message="No suite/unit found",
                confidence=100.0
            )
        
        # Store in address2
        record["address2_clean"] = extracted_component
        
        return RuleExecutionResult(
            success=True,
            field_name="address1_clean",
            value_before=address1,
            value_after=cleaned_address,
            message=f"Extracted {extracted_component} to address2",
            confidence=100.0,
            transformations=["suite_extracted"],
            metadata={"extracted_component": extracted_component}
        )
    
    def _determine_component_type(self, match_text: str) -> str:
        """Determine the type of component (Suite, Unit, Apt, Floor)"""
        match_upper = match_text.upper()
        if "SUITE" in match_upper or "STE" in match_upper:
            return "SUITE"
        elif "UNIT" in match_upper:
            return "UNIT"
        elif "APT" in match_upper:
            return "APT"
        elif "FLOOR" in match_upper or "FL" in match_upper:
            return "FLOOR"
        else:
            return "UNIT"  # Default

    def _standardize_suffixes(self, address: str, suffix_map: Dict[str, str]) -> tuple:
        """Standardize street suffixes (ADDR-US-001). Returns (cleaned, changes)."""
        changes = []
        for full, abbr in suffix_map.items():
            pattern = rf'\b{re.escape(full)}\b'
            if re.search(pattern, address, re.IGNORECASE):
                address = re.sub(pattern, abbr, address, flags=re.IGNORECASE)
                changes.append(f"{full}→{abbr}")
        return address, changes

    def _standardize_directions(self, address: str, direction_map: Dict[str, str]) -> tuple:
        """Standardize directional abbreviations (ADDR-US-001). Returns (cleaned, changes)."""
        changes = []
        for full, abbr in direction_map.items():
            pattern = rf'\b{re.escape(full)}\b'
            if re.search(pattern, address, re.IGNORECASE):
                address = re.sub(pattern, abbr, address, flags=re.IGNORECASE)
                changes.append(f"{full}→{abbr}")
        return address, changes

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute suite/unit extraction and optional street suffix standardization."""

        address1 = self._safe_str(
            record.get("address1_clean") or record.get("address1_original", "")
        )

        if not address1:
            return RuleExecutionResult(
                success=False, field_name="address1_clean",
                value_before=address1, value_after=address1,
                message="Empty address", confidence=0.0
            )

        cleaned = address1
        transformations = []

        # ── Street suffix standardization (ADDR-US-001) ──
        suffix_map = config.get("suffix_map")
        if suffix_map:
            cleaned, suffix_changes = self._standardize_suffixes(cleaned, suffix_map)
            if suffix_changes:
                transformations.append("suffixes_standardized")

        direction_map = config.get("direction_map")
        if direction_map:
            cleaned, dir_changes = self._standardize_directions(cleaned, direction_map)
            if dir_changes:
                transformations.append("directions_standardized")

        # ── Suite/Unit extraction (DC_ADDR_002) ──
        patterns = config.get("extract_patterns", [
            r'Suite\s*#?\s*(\d+)', r'Ste\.?\s*(\w+)',
            r'Unit\s*(\d+)', r'Apt\.?\s*(\w+)',
            r'Floor\s*(\d+)', r'Fl\.?\s*(\d+)', r'#\s*(\d+)'
        ])

        extracted_component = None
        for pattern in patterns:
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                full_match = match.group(0)
                component_value = match.group(1)
                component_type = self._determine_component_type(full_match)
                if config.get("normalize_format", True):
                    extracted_component = f"{component_type} {component_value}".upper()
                else:
                    extracted_component = full_match.upper()
                cleaned = cleaned.replace(full_match, "").strip()
                cleaned = self._normalize_spaces(cleaned)
                transformations.append("suite_extracted")
                break

        if extracted_component:
            record["address2_clean"] = extracted_component

        if not transformations:
            return RuleExecutionResult(
                success=True, field_name="address1_clean",
                value_before=address1, value_after=address1,
                message="No changes applied", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name="address1_clean",
            value_before=address1, value_after=cleaned,
            message=f"Address processed: {', '.join(transformations)}",
            confidence=100.0, transformations=transformations,
            metadata={"extracted_component": extracted_component} if extracted_component else {}
        )

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class CountryCodeStandardizationHandler(TransformationRuleHandler):
    """
    Handler for country/state/province code standardization.

    Supports:
    - DC_ADDR_003 / ADDR-G-004: Country name → ISO 3166-1 alpha-2
    - ADDR-US-002: US state name → 2-letter code
    - ADDR-CA-002: Canadian province → 2-letter code
    - ADDR-AU-002: Australian state → abbreviation
    """

    # Built-in US state mappings
    US_STATE_MAP = {
        "ALABAMA": "AL", "ALASKA": "AK", "ARIZONA": "AZ", "ARKANSAS": "AR",
        "CALIFORNIA": "CA", "COLORADO": "CO", "CONNECTICUT": "CT", "DELAWARE": "DE",
        "FLORIDA": "FL", "GEORGIA": "GA", "HAWAII": "HI", "IDAHO": "ID",
        "ILLINOIS": "IL", "INDIANA": "IN", "IOWA": "IA", "KANSAS": "KS",
        "KENTUCKY": "KY", "LOUISIANA": "LA", "MAINE": "ME", "MARYLAND": "MD",
        "MASSACHUSETTS": "MA", "MICHIGAN": "MI", "MINNESOTA": "MN", "MISSISSIPPI": "MS",
        "MISSOURI": "MO", "MONTANA": "MT", "NEBRASKA": "NE", "NEVADA": "NV",
        "NEW HAMPSHIRE": "NH", "NEW JERSEY": "NJ", "NEW MEXICO": "NM", "NEW YORK": "NY",
        "NORTH CAROLINA": "NC", "NORTH DAKOTA": "ND", "OHIO": "OH", "OKLAHOMA": "OK",
        "OREGON": "OR", "PENNSYLVANIA": "PA", "RHODE ISLAND": "RI", "SOUTH CAROLINA": "SC",
        "SOUTH DAKOTA": "SD", "TENNESSEE": "TN", "TEXAS": "TX", "UTAH": "UT",
        "VERMONT": "VT", "VIRGINIA": "VA", "WASHINGTON": "WA", "WEST VIRGINIA": "WV",
        "WISCONSIN": "WI", "WYOMING": "WY", "DISTRICT OF COLUMBIA": "DC",
    }

    CA_PROVINCE_MAP = {
        "ALBERTA": "AB", "BRITISH COLUMBIA": "BC", "MANITOBA": "MB",
        "NEW BRUNSWICK": "NB", "NEWFOUNDLAND AND LABRADOR": "NL",
        "NOVA SCOTIA": "NS", "ONTARIO": "ON", "PRINCE EDWARD ISLAND": "PE",
        "QUEBEC": "QC", "SASKATCHEWAN": "SK",
        "NORTHWEST TERRITORIES": "NT", "NUNAVUT": "NU", "YUKON": "YT",
    }

    AU_STATE_MAP = {
        "NEW SOUTH WALES": "NSW", "VICTORIA": "VIC", "QUEENSLAND": "QLD",
        "SOUTH AUSTRALIA": "SA", "WESTERN AUSTRALIA": "WA", "TASMANIA": "TAS",
        "NORTHERN TERRITORY": "NT", "AUSTRALIAN CAPITAL TERRITORY": "ACT",
    }

    def __init__(self):
        super().__init__(
            rule_code="DC_ADDR_003",
            rule_name="Country/State Code Standardization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute country or state code standardization."""

        # State/province mode (ADDR-US-002, ADDR-CA-002, ADDR-AU-002)
        state_mappings = config.get("state_mappings")
        province_mappings = config.get("province_mappings")
        if state_mappings or province_mappings:
            return self._standardize_state(record, config, state_mappings or province_mappings)

        # Country mode (default)
        country = self._safe_str(
            record.get("country_clean") or record.get("country_original", "")
        )

        if not country:
            default_country = config.get("default_country", "US")
            return RuleExecutionResult(
                success=True, field_name="country_clean",
                value_before=country, value_after=default_country,
                message=f"Empty country, set to default: {default_country}",
                confidence=50.0,
                transformations=["default_applied"],
                metadata={"default_country": default_country}
            )

        country_mappings = config.get("country_mappings", {})

        # Merge built-in valid codes with config
        valid_codes = set(country_mappings.values())
        valid_codes.update({"US", "CA", "GB", "IN", "AU", "DE", "FR", "JP", "CN"})

        # Already a valid 2-letter code
        if len(country) == 2 and country.upper() in valid_codes:
            return RuleExecutionResult(
                success=True, field_name="country_clean",
                value_before=country, value_after=country.upper(),
                message="Already a valid country code", confidence=100.0
            )

        country_code = self._map_country_to_code(country, country_mappings)

        if not country_code:
            if config.get("fail_on_invalid", False):
                return RuleExecutionResult(
                    success=False, field_name="country_clean",
                    value_before=country, value_after=country,
                    message=f"Unknown country: {country}", confidence=0.0,
                    metadata={"validation_status": "INVALID_COUNTRY"}
                )
            record["validation_status"] = "INVALID_COUNTRY"
            return RuleExecutionResult(
                success=True, field_name="country_clean",
                value_before=country, value_after=country,
                message=f"Unknown country, kept original: {country}",
                confidence=0.0, transformations=["flagged_invalid"],
                metadata={"validation_status": "INVALID_COUNTRY"}
            )

        return RuleExecutionResult(
            success=True, field_name="country_clean",
            value_before=country, value_after=country_code,
            message=f"Standardized to ISO 3166-1 code: {country_code}",
            confidence=100.0, transformations=["country_standardized"],
            metadata={"iso_code": country_code}
        )

    def _standardize_state(
        self, record: Dict[str, Any], config: Dict[str, Any],
        mappings: Dict[str, str]
    ) -> RuleExecutionResult:
        """Standardize state/province names to codes."""
        source_field = config.get("source_field", "state_clean")
        target_field = config.get("target_field", "state_clean")
        state = self._safe_str(
            record.get(source_field) or record.get("state_original", "")
        )

        if not state:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=state, value_after=state,
                message="Empty state", confidence=0.0
            )

        # Already a short code
        if len(state) <= 3 and state.upper() == state:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=state, value_after=state,
                message="Already a state code", confidence=100.0
            )

        # Use built-in maps merged with config overrides
        builtin_maps = {**self.US_STATE_MAP, **self.CA_PROVINCE_MAP, **self.AU_STATE_MAP}
        all_mappings = {**builtin_maps, **{k.upper(): v for k, v in mappings.items()}}

        code = all_mappings.get(state.upper().strip())
        if code:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=state, value_after=code,
                message=f"State standardized: {state} → {code}",
                confidence=100.0, transformations=["state_standardized"]
            )

        return RuleExecutionResult(
            success=False, field_name=target_field,
            value_before=state, value_after=state,
            message=f"Unknown state: {state}", confidence=0.0,
            metadata={"validation_status": "UNKNOWN_STATE"}
        )

    def _map_country_to_code(self, country: str, mappings: Dict[str, str]) -> Optional[str]:
        """Map country name to ISO code."""
        country_clean = country.strip().title()
        if country_clean in mappings:
            return mappings[country_clean]
        for name, code in mappings.items():
            if name.upper() == country.upper():
                return code
        return None

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> Tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class AddressValidationHandler(ValidationRuleHandler):
    """
    Handler for address validation and flagging.

    Supports:
    - DC_ADDR_004 / ADDR-G-007: Required field completeness
    - ADDR-G-008: Flag invalid with reason
    - ADDR-US-003/004, ADDR-CA-001, ADDR-UK-001, ADDR-IN-001, ADDR-AU-001:
      Country-specific postal code validation and normalization
    - SITE-BILLTO-*, SITE-SHIPTO-*, SITE-DROP-*: Address purpose validation
    """

    # Built-in postal code patterns by country
    POSTAL_PATTERNS = {
        "US": r'^\d{5}(-\d{4})?$',
        "CA": r'^[A-Z]\d[A-Z]\s?\d[A-Z]\d$',
        "GB": r'^[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}$',
        "IN": r'^\d{6}$',
        "AU": r'^\d{4}$',
        "DE": r'^\d{5}$',
        "FR": r'^\d{5}$',
    }

    PO_BOX_PATTERNS = [
        r'\bP\.?O\.?\s*BOX\b',
        r'\bPOST\s*OFFICE\s*BOX\b',
        r'\bPO\s*BOX\b',
    ]

    def __init__(self):
        super().__init__(
            rule_code="DC_ADDR_004",
            rule_name="Address Validation & Flagging"
        )

    def _validate(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Validate address completeness, postal codes, and purpose-specific rules."""

        issues = []

        # ── Required field check (ADDR-G-007) ──
        required_fields = config.get("required_fields", {})
        for field, is_required in required_fields.items():
            if is_required:
                value = record.get(f"{field}_clean") or record.get(f"{field}_original", "")
                if not value or not str(value).strip():
                    issues.append(f"missing:{field}")

        # ── Purpose-specific required fields (SITE-BILLTO, SITE-SHIPTO) ──
        address_purpose = config.get("address_purpose")
        if address_purpose:
            purpose_fields_key = f"required_for_{address_purpose.lower().replace('-', '_')}"
            purpose_fields = config.get(purpose_fields_key, config.get("required_for_shipping", []))
            for field in purpose_fields:
                value = record.get(f"{field}_clean") or record.get(f"{field}_original", "")
                if not value or not str(value).strip():
                    if f"missing:{field}" not in issues:
                        issues.append(f"missing:{field}")

        # ── Recommended fields (warning-level) ──
        recommended_fields = config.get("recommended_fields", [])
        for field in recommended_fields:
            value = record.get(f"{field}_clean") or record.get(f"{field}_original", "")
            if not value or not str(value).strip():
                record.setdefault("validation_warnings", []).append(f"recommended_missing:{field}")

        # ── Postal code validation ──
        country = (record.get("country_clean") or record.get("country_original", "")).upper()
        postal_code = self._safe_str(
            record.get("postal_code_clean") or record.get("zip_clean", "")
        )

        if country and postal_code:
            # Get pattern from config or built-in
            validation_rules = config.get("validation_rules", {})
            postal_patterns = validation_rules.get("postal_code_pattern", {})
            pattern = postal_patterns.get(country) or self.POSTAL_PATTERNS.get(country)

            if pattern and not re.match(pattern, postal_code, re.IGNORECASE):
                # Postal code normalization mode
                if config.get("normalize", False):
                    normalized = self._normalize_postal(postal_code, country)
                    if normalized and re.match(pattern, normalized, re.IGNORECASE):
                        record["postal_code_clean"] = normalized
                        record["zip_clean"] = normalized
                    else:
                        issues.append(f"invalid_postal:{country}:{postal_code}")
                else:
                    issues.append(f"invalid_postal:{country}:{postal_code}")

        # ── PO Box detection ──
        if config.get("detect_po_box", False):
            address1 = self._safe_str(
                record.get("address1_clean") or record.get("address1_original", "")
            )
            if address1 and any(re.search(p, address1, re.IGNORECASE) for p in self.PO_BOX_PATTERNS):
                flag_field = config.get("flag_field", "address_type")
                record[flag_field] = "PO_BOX"
                # For shipping purposes, PO Box may be invalid
                if address_purpose in ("SHIP_TO", "DROP_SHIP"):
                    issues.append("po_box_not_allowed_for_shipping")

        # ── Store reason if configured (ADDR-G-008) ──
        if issues and config.get("store_reason", False):
            record["validation_reason"] = "; ".join(issues)

        if issues:
            return False, "; ".join(issues)

        return True, "Address is valid"

    @staticmethod
    def _normalize_postal(postal_code: str, country: str) -> Optional[str]:
        """Attempt to normalize a postal code. Returns None if un-normalizable."""
        cleaned = postal_code.strip()
        if country == "US":
            digits = re.sub(r'\D', '', cleaned)
            if len(digits) == 9:
                return f"{digits[:5]}-{digits[5:]}"
            if len(digits) == 5:
                return digits
        elif country == "CA":
            cleaned = cleaned.upper().replace(" ", "")
            if len(cleaned) == 6:
                return f"{cleaned[:3]} {cleaned[3:]}"
        elif country == "GB":
            cleaned = cleaned.upper().replace(" ", "")
            if len(cleaned) >= 5:
                return f"{cleaned[:-3]} {cleaned[-3:]}"
        elif country == "IN":
            digits = re.sub(r'\D', '', cleaned)
            if len(digits) == 6:
                return digits
        elif country == "AU":
            digits = re.sub(r'\D', '', cleaned)
            if len(digits) == 4:
                return digits
        return None
