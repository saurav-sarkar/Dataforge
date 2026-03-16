"""
Entity Name Rule Handlers
==========================

Handlers for entity name cleaning rules:
- DC_ENTITY_001: Preserve Institutional Names
- DC_ENTITY_002: Remove Dash-Separated Cities
- DC_ENTITY_003: AND → & Normalization

Extended for handbook rules:
- CUST-G-001/002, SUPP-G-001/002: Config-driven field names, search name generation
- EMP-G-001: Title extraction, field separation
- CUST-G-003, SUPP-G-003: Legal suffix standardization

Author: DataForge AI
Date: 2026-01-12
"""

from typing import Dict, List, Any, Optional
import re
from .base import RuleHandler, RuleExecutionResult, TransformationRuleHandler


class EntityNamePreservationHandler(TransformationRuleHandler):
    """
    Handler for entity name preservation and cleaning.

    Supports:
    - DC_ENTITY_001: Institutional name preservation
    - CUST-G-001/SUPP-G-001: Generic name cleanup (spaces, punctuation)
    - CUST-G-002/SUPP-G-002: Search name generation
    - EMP-G-001: Title extraction (Mr./Ms./Dr.) and field separation
    - CONT-CUST-001/CONT-SUPP-001: Contact name cleanup
    """

    def __init__(self):
        super().__init__(
            rule_code="DC_ENTITY_001",
            rule_name="Entity Name Preservation & Cleaning"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute name preservation/cleaning based on config."""

        # Config-driven source field (defaults to entity_name_original)
        source_field = config.get("source_field", "entity_name_original")
        target_field = config.get("target_field", "entity_name_clean")
        entity_name = self._safe_str(record.get(source_field, ""))

        if not entity_name:
            return RuleExecutionResult(
                success=False,
                field_name=target_field,
                value_before=entity_name,
                value_after=entity_name,
                message="Empty entity name",
                confidence=0.0
            )

        cleaned = entity_name
        transformations = []
        metadata: Dict[str, Any] = {}

        # ── Title extraction (EMP-G-001) ──
        if config.get("extract_title", False):
            title_patterns = config.get("title_patterns", ["MR", "MRS", "MS", "MISS", "DR", "PROF"])
            extracted_title, cleaned = self._extract_title(cleaned, title_patterns)
            if extracted_title:
                record["title"] = extracted_title
                transformations.append("title_extracted")
                metadata["extracted_title"] = extracted_title

        # ── Field separation (EMP-G-001: first/middle/last) ──
        separate_fields = config.get("separate_fields")
        if separate_fields:
            parts = self._separate_name_fields(cleaned, separate_fields)
            for field_name, value in parts.items():
                record[field_name] = value
            transformations.append("fields_separated")
            metadata["separated_fields"] = list(parts.keys())

        # ── Basic cleanup: trim + extra spaces ──
        if config.get("trim", True):
            cleaned = cleaned.strip()
        if config.get("remove_extra_spaces", True):
            cleaned = self._normalize_spaces(cleaned)
            transformations.append("spaces_normalized")

        # ── Remove duplicate punctuation ──
        if config.get("remove_duplicate_punctuation", False):
            cleaned = self._remove_extra_punctuation(cleaned)
            transformations.append("punctuation_cleaned")

        # ── Institutional keyword check (DC_ENTITY_001) ──
        institutional_keywords = config.get("institutional_keywords", [])
        if institutional_keywords:
            is_institutional = self._is_institutional(cleaned, institutional_keywords)
            if not is_institutional:
                return RuleExecutionResult(
                    success=False,
                    field_name=target_field,
                    value_before=entity_name,
                    value_after=entity_name,
                    message="Not an institutional entity",
                    confidence=100.0,
                    transformations=[]
                )
            transformations.append("institutional_preservation")
            metadata["entity_type"] = "INSTITUTIONAL"

        # ── Apply CAPS ──
        if config.get("apply_caps", False):
            cleaned = cleaned.upper()
            transformations.append("caps_applied")

        # ── Normalize apostrophes ──
        if config.get("normalize_apostrophes", False):
            cleaned = self._normalize_apostrophes(cleaned)
            transformations.append("apostrophes_normalized")

        # ── Search name generation (CUST-G-002, SUPP-G-002) ──
        if config.get("generate_search_name", False):
            search_name = self._generate_search_name(cleaned, config)
            record["search_name"] = search_name
            transformations.append("search_name_generated")
            metadata["search_name"] = search_name

        if cleaned == entity_name and not transformations:
            return RuleExecutionResult(
                success=True,
                field_name=target_field,
                value_before=entity_name,
                value_after=entity_name,
                message="No changes needed",
                confidence=100.0
            )

        return RuleExecutionResult(
            success=True,
            field_name=target_field,
            value_before=entity_name,
            value_after=cleaned,
            message=f"Name cleaned: {', '.join(transformations)}",
            confidence=100.0,
            transformations=transformations,
            metadata=metadata
        )

    def _is_institutional(self, entity_name: str, keywords: List[str]) -> bool:
        """Check if entity matches institutional keywords."""
        entity_upper = entity_name.upper()
        return any(keyword.upper() in entity_upper for keyword in keywords)

    def _extract_title(self, name: str, title_patterns: List[str]) -> tuple:
        """Extract title prefix (Mr./Ms./Dr.) from name. Returns (title, remaining_name)."""
        name_stripped = name.strip()
        for title in title_patterns:
            # Match title with optional period at start of string
            pattern = rf'^{re.escape(title)}\.?\s+'
            match = re.match(pattern, name_stripped, re.IGNORECASE)
            if match:
                extracted = match.group(0).strip().rstrip(".")
                remaining = name_stripped[match.end():].strip()
                # Standardize title with period
                return f"{extracted.title()}.", remaining
        return None, name_stripped

    def _separate_name_fields(self, name: str, fields: List[str]) -> Dict[str, str]:
        """Split a full name into separate fields (title, first, middle, last)."""
        parts = name.strip().split()
        result: Dict[str, str] = {}
        # Skip 'title' if present — already extracted
        name_fields = [f for f in fields if f != "title"]
        if len(parts) == 1:
            result[name_fields[-1] if name_fields else "last_name"] = parts[0]
        elif len(parts) == 2:
            if len(name_fields) >= 2:
                result[name_fields[0]] = parts[0]
                result[name_fields[-1]] = parts[1]
            else:
                result[name_fields[0]] = " ".join(parts)
        else:
            if len(name_fields) >= 3:
                result[name_fields[0]] = parts[0]  # first
                result[name_fields[1]] = " ".join(parts[1:-1])  # middle(s)
                result[name_fields[2]] = parts[-1]  # last
            elif len(name_fields) >= 2:
                result[name_fields[0]] = parts[0]
                result[name_fields[-1]] = " ".join(parts[1:])
            else:
                result[name_fields[0]] = " ".join(parts)
        return result

    def _generate_search_name(self, name: str, config: Dict[str, Any]) -> str:
        """Generate a normalized search name for matching."""
        search = name.upper()
        # Strip periods
        if config.get("strip_periods", False):
            search = search.replace(".", "")
        # Remove parenthetical text if configured
        if config.get("remove_parenthetical", True):
            search = re.sub(r'\([^)]*\)', '', search)
        # Expand abbreviations
        abbreviation_map = config.get("abbreviation_map", {})
        for abbr, expansion in abbreviation_map.items():
            search = re.sub(rf'\b{re.escape(abbr.upper())}\b', expansion.upper(), search)
        # Final cleanup
        search = self._normalize_spaces(search)
        return search

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class EntityNameCityRemovalHandler(TransformationRuleHandler):
    """
    Handler for DC_ENTITY_002 - Remove Dash-Separated Cities
    
    Removes city names that appear after separators (dash, comma, slash, pipe).
    """
    
    def __init__(self):
        super().__init__(
            rule_code="DC_ENTITY_002",
            rule_name="Remove Dash-Separated Cities"
        )
    
    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute city removal from entity names"""
        
        entity_name = self._safe_str(record.get("entity_name_clean") or record.get("entity_name_original", ""))
        
        if not entity_name:
            return RuleExecutionResult(
                success=False,
                field_name="entity_name_clean",
                value_before=entity_name,
                value_after=entity_name,
                message="Empty entity name",
                confidence=0.0
            )
        
        # Get configuration
        separators = config.get("separators", ["-", "–", "—", ",", "/", "|"])
        city_name = self._safe_str(record.get("city_original") or record.get("city", ""))
        
        # Check if name contains any separator
        has_separator = any(sep in entity_name for sep in separators)
        
        if not has_separator:
            return RuleExecutionResult(
                success=True,
                field_name="entity_name_clean",
                value_before=entity_name,
                value_after=entity_name,
                message="No separator found in entity name",
                confidence=100.0
            )
        
        # Try to remove city after separator
        cleaned, removed_part = self._remove_city_after_separator(
            entity_name,
            separators,
            city_name
        )
        
        if cleaned == entity_name:
            return RuleExecutionResult(
                success=True,
                field_name="entity_name_clean",
                value_before=entity_name,
                value_after=entity_name,
                message="No city found after separator",
                confidence=100.0
            )
        
        return RuleExecutionResult(
            success=True,
            field_name="entity_name_clean",
            value_before=entity_name,
            value_after=cleaned,
            message=f"Removed city '{removed_part}' after separator",
            confidence=95.0,
            transformations=["dash_city_removed"],
            metadata={"removed_part": removed_part}
        )
    
    def _remove_city_after_separator(
        self,
        entity_name: str,
        separators: List[str],
        city_hint: str = ""
    ) -> tuple[str, str]:
        """
        Remove city name after separator
        
        Returns: (cleaned_name, removed_part)
        """
        for separator in separators:
            if separator in entity_name:
                parts = entity_name.split(separator, 1)
                if len(parts) == 2:
                    name_part = parts[0].strip()
                    location_part = parts[1].strip()
                    
                    # Check if second part looks like a location
                    if self._is_likely_location(location_part, city_hint):
                        return name_part, location_part
        
        return entity_name, ""
    
    def _is_likely_location(self, text: str, city_hint: str = "") -> bool:
        """Check if text looks like a location"""
        # If we have a city hint and it matches, definitely a location
        if city_hint and city_hint.upper() in text.upper():
            return True
        
        # Common location indicators
        location_patterns = [
            r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b',  # Title case words (Seattle, New York)
            r'\b[A-Z]{2}\b',  # State codes (WA, CA)
            r'\b\d{5}\b',  # ZIP codes
        ]
        
        # If it's short and looks like a city name
        if len(text.split()) <= 3:
            return any(re.search(pattern, text) for pattern in location_patterns)
        
        return False
    
    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass


class TextNormalizationHandler(TransformationRuleHandler):
    """
    Handler for text normalization.

    Supports:
    - DC_ENTITY_003: AND → & conversion
    - ADDR-G-001: Extra space removal from address fields
    - ADDR-G-002: Emoji/non-printable removal
    - ADDR-G-005: Repeated/trailing punctuation removal
    - CUST-G-003/SUPP-G-003: Legal suffix standardization
    """

    def __init__(self):
        super().__init__(
            rule_code="DC_ENTITY_003",
            rule_name="Text Normalization"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        """Execute text normalization based on config."""

        # Config-driven field selection
        apply_to_fields = config.get("apply_to_fields")
        source_field = config.get("source_field", "entity_name_clean")
        target_field = config.get("target_field", "entity_name_clean")

        # Multi-field mode (ADDR-G-001/002/005)
        if apply_to_fields:
            return self._execute_multi_field(record, config, apply_to_fields)

        # Legal suffix standardization mode (CUST-G-003/SUPP-G-003)
        suffix_map = config.get("suffix_map")
        if suffix_map:
            return self._execute_suffix_standardization(record, config, source_field, target_field)

        # Single-field AND→& mode (DC_ENTITY_003)
        entity_name = self._safe_str(
            record.get(source_field) or record.get("entity_name_original", "")
        )

        if not entity_name:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=entity_name, value_after=entity_name,
                message="Empty value", confidence=0.0
            )

        pattern = config.get("pattern", r'\bAND\b|\band\b|\bAnd\b')
        replacement = config.get("replacement", "&")
        case_insensitive = config.get("case_insensitive", True)

        flags = re.IGNORECASE if case_insensitive else 0
        cleaned = re.sub(pattern, replacement, entity_name, flags=flags)

        # Clean up extra spaces around ampersand
        if "&" in cleaned:
            cleaned = re.sub(r'\s*&\s*', ' & ', cleaned)
        cleaned = self._normalize_spaces(cleaned)

        if cleaned == entity_name:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=entity_name, value_after=entity_name,
                message="No changes needed", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=entity_name, value_after=cleaned,
            message="Text normalized",
            confidence=100.0, transformations=["text_normalized"],
            metadata={"pattern": pattern}
        )

    def _execute_multi_field(
        self, record: Dict[str, Any], config: Dict[str, Any],
        fields: List[str]
    ) -> RuleExecutionResult:
        """Apply normalization to multiple fields (address rules)."""
        fields_changed = []
        for field in fields:
            for suffix in ["_clean", "_original", ""]:
                key = f"{field}{suffix}" if suffix else field
                value = record.get(key)
                if value and isinstance(value, str):
                    original = value
                    cleaned = value

                    # Trim
                    if config.get("trim", True):
                        cleaned = cleaned.strip()

                    # Space normalization (ADDR-G-001)
                    cleaned = self._normalize_spaces(cleaned)

                    # Emoji removal (ADDR-G-002)
                    if config.get("remove_emojis", False):
                        cleaned = self._remove_emojis(cleaned)

                    # Non-printable removal (ADDR-G-002)
                    if config.get("remove_non_printable", False):
                        cleaned = self._remove_non_printable(cleaned, config.get("preserve_accented", True))

                    # Repeated punctuation (ADDR-G-005)
                    if config.get("remove_repeated_punctuation", False):
                        pattern_rep = config.get("pattern_repeated", r'([.,;:\-!?])\1+')
                        cleaned = re.sub(pattern_rep, r'\1', cleaned)

                    # Trailing punctuation (ADDR-G-005)
                    if config.get("remove_trailing_punctuation", False):
                        pattern_trail = config.get("pattern_trailing", r'[.,;:\-]+$')
                        cleaned = re.sub(pattern_trail, '', cleaned)

                    if cleaned != original:
                        record[key] = cleaned
                        fields_changed.append(key)
                    break  # only process first matching suffix

        if not fields_changed:
            return RuleExecutionResult(
                success=True, field_name="text_normalization",
                value_before="NO_CHANGES", value_after="NO_CHANGES",
                message="No fields needed normalization", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name="text_normalization",
            value_before=f"{len(fields_changed)} fields",
            value_after="normalized",
            message=f"Normalized {len(fields_changed)} field(s): {', '.join(fields_changed)}",
            confidence=100.0,
            transformations=["multi_field_normalized"],
            metadata={"fields_changed": fields_changed}
        )

    def _execute_suffix_standardization(
        self, record: Dict[str, Any], config: Dict[str, Any],
        source_field: str, target_field: str
    ) -> RuleExecutionResult:
        """Standardize legal suffixes (CUST-G-003, SUPP-G-003)."""
        entity_name = self._safe_str(
            record.get(source_field) or record.get("entity_name_clean")
            or record.get("entity_name_original", "")
        )
        if not entity_name:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=entity_name, value_after=entity_name,
                message="Empty value", confidence=0.0
            )

        suffix_map = config.get("suffix_map", {})
        cleaned = entity_name

        # Try to match and replace longest suffixes first
        for full_form, standard in sorted(suffix_map.items(), key=lambda x: -len(x[0])):
            pattern = rf'\b{re.escape(full_form)}\b'
            if re.search(pattern, cleaned, re.IGNORECASE):
                cleaned = re.sub(pattern, standard, cleaned, flags=re.IGNORECASE)
                cleaned = self._normalize_spaces(cleaned)
                break

        if cleaned == entity_name:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=entity_name, value_after=entity_name,
                message="No suffix to standardize", confidence=100.0
            )

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=entity_name, value_after=cleaned,
            message="Legal suffix standardized",
            confidence=100.0, transformations=["suffix_standardized"]
        )

    @staticmethod
    def _remove_emojis(text: str) -> str:
        """Remove emoji characters from text."""
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "\U0001F900-\U0001F9FF"  # supplemental symbols
            "\U0001FA00-\U0001FA6F"  # chess symbols
            "\U0001FA70-\U0001FAFF"  # symbols extended-A
            "]+", flags=re.UNICODE
        )
        return emoji_pattern.sub('', text)

    @staticmethod
    def _remove_non_printable(text: str, preserve_accented: bool = True) -> str:
        """Remove non-printable characters, optionally preserving accented chars."""
        if preserve_accented:
            # Keep printable ASCII + common accented characters (Latin Extended)
            return re.sub(r'[^\x20-\x7E\u00C0-\u024F\u1E00-\u1EFF]', '', text)
        return re.sub(r'[^\x20-\x7E]', '', text)

    def _transform(self, value: str, config: Dict[str, Any], record: Dict[str, Any]) -> tuple[str, List[str]]:
        """Not used - execute() implements full logic"""
        pass
