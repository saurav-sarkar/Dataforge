"""
Thesaurus-Based Field Mapping Service

Zero-cost synonym/abbreviation matching for source→target field mapping.
Runs before AI to handle obvious matches cheaply.

Covers ~60-70% of common mappings without any AI Gateway calls.

Location: services/thesaurus_mapping_service.py
"""
import re
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)


# =============================================================================
# RESULT TYPES
# =============================================================================

@dataclass
class ThesaurusMatch:
    """A single thesaurus-based field mapping match."""
    source_field: str
    target_field: str
    confidence: float          # 0.0–1.0
    match_type: str            # exact, abbreviation, synonym, pattern
    reasoning: str
    mapping_type: str = "direct"


@dataclass
class ThesaurusResult:
    """Result of thesaurus matching run."""
    matches: List[ThesaurusMatch] = field(default_factory=list)
    unmatched_source: List[str] = field(default_factory=list)
    unmatched_target: List[str] = field(default_factory=list)


# =============================================================================
# BUILT-IN DICTIONARIES (starter set — expandable)
# =============================================================================

# Abbreviation → Full Form (bidirectional)
ABBREVIATIONS: Dict[str, str] = {
    "ADDR": "ADDRESS",
    "AMT": "AMOUNT",
    "QTY": "QUANTITY",
    "DESC": "DESCRIPTION",
    "NO": "NUMBER",
    "NUM": "NUMBER",
    "NBR": "NUMBER",
    "DT": "DATE",
    "CD": "CODE",
    "NM": "NAME",
    "ST": "STATE",
    "CTY": "CITY",
    "CTRY": "COUNTRY",
    "PH": "PHONE",
    "TEL": "TELEPHONE",
    "FAX": "FACSIMILE",
    "ORG": "ORGANIZATION",
    "DEPT": "DEPARTMENT",
    "DIV": "DIVISION",
    "MGR": "MANAGER",
    "EMP": "EMPLOYEE",
    "CUST": "CUSTOMER",
    "SUPP": "SUPPLIER",
    "VEND": "VENDOR",
    "INV": "INVOICE",
    "PO": "PURCHASE_ORDER",
    "SO": "SALES_ORDER",
    "WO": "WORK_ORDER",
    "GL": "GENERAL_LEDGER",
    "AP": "ACCOUNTS_PAYABLE",
    "AR": "ACCOUNTS_RECEIVABLE",
    "FA": "FIXED_ASSET",
    "BU": "BUSINESS_UNIT",
    "CC": "COST_CENTER",
    "ACCT": "ACCOUNT",
    "BAL": "BALANCE",
    "CUR": "CURRENCY",
    "CURR": "CURRENCY",
    "FY": "FISCAL_YEAR",
    "YR": "YEAR",
    "MO": "MONTH",
    "TXN": "TRANSACTION",
    "TRANS": "TRANSACTION",
    "STS": "STATUS",
    "STAT": "STATUS",
    "CAT": "CATEGORY",
    "CLS": "CLASS",
    "GRP": "GROUP",
    "LVL": "LEVEL",
    "PCT": "PERCENT",
    "PERC": "PERCENTAGE",
    "REF": "REFERENCE",
    "SEQ": "SEQUENCE",
    "IDX": "INDEX",
    "LOC": "LOCATION",
    "SITE": "SITE",
    "WH": "WAREHOUSE",
    "WHSE": "WAREHOUSE",
    "UOM": "UNIT_OF_MEASURE",
    "ATTR": "ATTRIBUTE",
    "PARAM": "PARAMETER",
    "CFG": "CONFIGURATION",
    "CONFIG": "CONFIGURATION",
    "MSG": "MESSAGE",
    "ERR": "ERROR",
    "SRC": "SOURCE",
    "TGT": "TARGET",
    "DEST": "DESTINATION",
    "ORIG": "ORIGIN",
    "CRTD": "CREATED",
    "UPDT": "UPDATED",
    "MOD": "MODIFIED",
    "DEL": "DELETED",
    "ACTV": "ACTIVE",
    "INACTV": "INACTIVE",
    "FLG": "FLAG",
    "IND": "INDICATOR",
    # EBS / Legacy ERP abbreviations
    "VNDR": "VENDOR",
    "SUPPL": "SUPPLIER",
    "LN": "LINE",
    "PROV": "PROVINCE",
    "RGN": "REGION",
    "CNTCT": "CONTACT",
    "PROCURE": "PROCUREMENT",
    "PURCH": "PURCHASING",
    "PYMNT": "PAYMENT",
    "PYMNT_TERMS": "PAYMENT_TERMS",
    "OU": "OPERATING_UNIT",
    "ORGN": "ORGANIZATION",
    "ALT": "ALTERNATE",
}

# Synonym pairs (each pair is bidirectional)
SYNONYMS: Dict[str, str] = {
    "VENDOR": "SUPPLIER",
    "CUSTOMER": "PARTY",
    "EMPLOYEE": "WORKER",
    "WORKER": "PERSON",
    "PERSON": "EMPLOYEE",
    "INVOICE": "PAYABLE",
    "BILL": "INVOICE",
    "PURCHASE": "PROCUREMENT",
    "SALES": "REVENUE",
    "PRODUCT": "ITEM",
    "GOODS": "ITEM",
    "MATERIAL": "ITEM",
    "SHIP": "DELIVERY",
    "DISPATCH": "SHIPMENT",
    "RECEIPT": "RECEIVING",
    "PAYMENT": "REMITTANCE",
    "REMIT": "PAYMENT",
    "BANK": "FINANCIAL_INSTITUTION",
    "CHECK": "CHEQUE",
    "TAX": "TAXATION",
    "DUTY": "TAX",
    "PRICE": "RATE",
    "COST": "EXPENSE",
    "CHARGE": "FEE",
    "DISCOUNT": "REBATE",
    "COUNTRY": "NATION",
    "STATE": "PROVINCE",
    "PROVINCE": "REGION",
    "ZIP": "POSTAL_CODE",
    "POSTCODE": "POSTAL_CODE",
    "PHONE": "TELEPHONE",
    "MOBILE": "CELL_PHONE",
    "EMAIL": "ELECTRONIC_MAIL",
    "HIRE": "START",
    "TERMINATE": "END",
    "MANAGER": "SUPERVISOR",
    "POSITION": "JOB",
    "GRADE": "LEVEL",
    "SALARY": "COMPENSATION",
    "WAGE": "SALARY",
    "DEPARTMENT": "ORGANIZATION",
    # EBS → Fusion Supplier synonyms
    "CONTACT": "FIRST_NAME",       # EBS single "Contact" → Fusion FirstName
    "SITE": "SUPPLIER_SITE",       # EBS "Site" → Fusion SupplierSite
    "LOCATION": "ADDRESS_NAME",    # EBS "Location" → Fusion AddressName
    "OPERATING_UNIT": "PROCUREMENT_BU",  # EBS OU → Fusion ProcurementBU
    "ORG_TYPE": "TAX_ORGANIZATION_TYPE",  # EBS → Fusion TaxOrganizationType
    "VENDOR_TYPE": "TAX_ORGANIZATION_TYPE",  # EBS vendor type → Fusion
}

# Compound field mappings: full source field → full target field
# Used for EBS multi-word fields that don't decompose cleanly.
COMPOUND_MAPPINGS: Dict[str, str] = {
    "SUPPLIER_NAME_VENDOR_NAME": "SUPPLIER",
    "VENDOR_NAME": "SUPPLIER",
    "SUPPLIER_NAME": "SUPPLIER",
    "VENDOR_NAME_ALT": "ALTERNATE_NAME",
    "ALT_SUPPLIER_NAME": "ALTERNATE_NAME",
    "ALTERNATE_VENDOR_NAME": "ALTERNATE_NAME",
    "ADDRESS_1": "ADDRESS_LINE_1",
    "ADDRESS_2": "ADDRESS_LINE_2",
    "ADDRESS_3": "ADDRESS_LINE_3",
    "ADDRESS_4": "ADDRESS_LINE_4",
    "ADDRESS_LINE1": "ADDRESS_LINE_1",
    "ADDRESS_LINE2": "ADDRESS_LINE_2",
    "ADDRESS_LINE3": "ADDRESS_LINE_3",
    "ADDRESS_LINE4": "ADDRESS_LINE_4",
    "ZIP_CODE": "POSTAL_CODE",
    "ZIPCODE": "POSTAL_CODE",
    "ZIP": "POSTAL_CODE",
    "POSTCODE": "POSTAL_CODE",
    "COUNTRY_REGION_CODE": "COUNTRY",
    "COUNTRY_CODE": "COUNTRY",
    "PHONE_NO": "PHONE_NUMBER",
    "PHONE_NUM": "PHONE_NUMBER",
    "TELEPHONE": "PHONE_NUMBER",
    "PHONE": "PHONE_NUMBER",
    "EMAIL_ADDRESS": "EMAIL",
    "EMAIL_ADDR": "EMAIL",
    "FAX_NO": "FAX_NUMBER",
    "FAX_NUM": "FAX_NUMBER",
    "CONTACT_NAME": "FIRST_NAME",
    "VENDOR_SITE": "SUPPLIER_SITE",
    "VENDOR_SITE_CODE": "SUPPLIER_SITE_CODE",
    "PAYMENT_TERMS": "PAYMENT_TERM",
    "PAY_TERMS": "PAYMENT_TERM",
}


# =============================================================================
# SERVICE
# =============================================================================

class ThesaurusMappingService:
    """
    Zero-cost field mapping using synonym/abbreviation dictionaries.
    No AI calls. No external services. Pure Python matching.
    """

    def __init__(
        self,
        abbreviations: Optional[Dict[str, str]] = None,
        synonyms: Optional[Dict[str, str]] = None,
        compound_mappings: Optional[Dict[str, str]] = None,
    ):
        self.abbreviations = abbreviations or ABBREVIATIONS
        self.synonyms = synonyms or SYNONYMS
        self.compound_mappings = compound_mappings or COMPOUND_MAPPINGS

        # Build reverse lookup for abbreviations
        self._abbrev_reverse: Dict[str, str] = {
            v: k for k, v in self.abbreviations.items()
        }
        # Build bidirectional synonym map
        self._synonym_map: Dict[str, Set[str]] = {}
        for a, b in self.synonyms.items():
            self._synonym_map.setdefault(a, set()).add(b)
            self._synonym_map.setdefault(b, set()).add(a)
        # Build bidirectional compound map
        self._compound_map: Dict[str, Set[str]] = {}
        for a, b in self.compound_mappings.items():
            self._compound_map.setdefault(a, set()).add(b)
            self._compound_map.setdefault(b, set()).add(a)

    def match_fields(
        self,
        source_fields: List[str],
        target_fields: List[str],
    ) -> ThesaurusResult:
        """
        Match source fields to target fields using thesaurus.

        Returns ThesaurusResult with matches + unmatched lists.
        Each source and target can only match once (1:1).
        """
        result = ThesaurusResult()
        matched_sources: Set[str] = set()
        matched_targets: Set[str] = set()

        # Normalize all field names for comparison
        source_norm = {f: self._normalize(f) for f in source_fields}
        target_norm = {f: self._normalize(f) for f in target_fields}

        # Pass 1: Exact match (highest confidence)
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._exact_match, "exact", 1.0,
        )

        # Pass 2: Abbreviation expansion
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._abbreviation_match, "abbreviation", 0.90,
        )

        # Pass 3: Compound field mapping (EBS multi-word → Fusion single-word)
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._compound_match, "compound", 0.92,
        )

        # Pass 4: Synonym match
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._synonym_match, "synonym", 0.80,
        )

        # Pass 5: Oracle Fusion CamelCase pattern match
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._fusion_pattern_match, "pattern", 0.85,
        )

        # Pass 6: Token containment (source tokens contain target or vice-versa)
        self._match_pass(
            source_norm, target_norm,
            matched_sources, matched_targets,
            result, self._token_containment_match, "token_containment", 0.70,
        )

        # Collect unmatched
        result.unmatched_source = [
            f for f in source_fields if f not in matched_sources
        ]
        result.unmatched_target = [
            f for f in target_fields if f not in matched_targets
        ]

        logger.info(
            f"Thesaurus matching: {len(result.matches)} matched, "
            f"{len(result.unmatched_source)} source unmatched, "
            f"{len(result.unmatched_target)} target unmatched"
        )
        return result

    # ── Matching strategies ────────────────────────────────────────────────

    def _exact_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """Exact normalized name match."""
        if src_norm == tgt_norm:
            return f"Exact match after normalization: {src_norm}"
        return None

    def _abbreviation_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """Expand abbreviations in source and try matching."""
        src_expanded = self._expand_abbreviations(src_norm)
        tgt_expanded = self._expand_abbreviations(tgt_norm)

        if src_expanded == tgt_expanded and src_expanded != src_norm:
            return f"Abbreviation match: {src_norm} expands to {src_expanded}"
        if src_expanded == tgt_norm:
            return f"Source abbreviation expanded: {src_norm} → {src_expanded}"
        if src_norm == tgt_expanded:
            return f"Target abbreviation expanded: {tgt_norm} → {tgt_expanded}"
        # Collapsed comparison (handles Oracle Fusion lowered CamelCase fields like "alternatename")
        src_exp_collapsed = src_expanded.replace("_", "")
        tgt_collapsed = tgt_norm.replace("_", "")
        tgt_exp_collapsed = tgt_expanded.replace("_", "")
        if src_exp_collapsed == tgt_collapsed and src_exp_collapsed != src_norm.replace("_", ""):
            return f"Abbreviation match (collapsed): {src_norm} → {tgt_norm}"
        if src_exp_collapsed == tgt_exp_collapsed and src_exp_collapsed != src_norm.replace("_", ""):
            return f"Abbreviation match (both collapsed): {src_norm} → {tgt_norm}"
        return None

    def _synonym_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """Match using synonym dictionary."""
        src_words = set(src_norm.split("_"))
        tgt_words = set(tgt_norm.split("_"))

        # Try replacing each source word with its synonyms
        for word in src_words:
            synonyms = self._synonym_map.get(word, set())
            for syn in synonyms:
                replaced = src_norm.replace(word, syn)
                if replaced == tgt_norm:
                    return f"Synonym match: {word} ↔ {syn}"
        return None

    def _compound_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """Match using compound field mapping dictionary."""
        # Direct lookup: source compound → target
        targets = self._compound_map.get(src_norm, set())
        if tgt_norm in targets:
            return f"Compound mapping: {src_norm} → {tgt_norm}"
        # Compare without underscores (handles CamelCase fields like "alternatename" → "ALTERNATENAME")
        tgt_collapsed = tgt_norm.replace("_", "")
        for t in targets:
            if t.replace("_", "") == tgt_collapsed:
                return f"Compound mapping (collapsed): {src_norm} → {tgt_norm}"
        # Also try with abbreviation expansion on source
        src_expanded = self._expand_abbreviations(src_norm)
        if src_expanded != src_norm:
            targets = self._compound_map.get(src_expanded, set())
            if tgt_norm in targets:
                return f"Compound mapping (expanded): {src_norm} → {src_expanded} → {tgt_norm}"
            for t in targets:
                if t.replace("_", "") == tgt_collapsed:
                    return f"Compound mapping (expanded+collapsed): {src_norm} → {tgt_norm}"
        return None

    def _token_containment_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """
        Match when one field's tokens are a subset of the other's.
        e.g., SUPPLIER_NAME_VENDOR_NAME contains SUPPLIER (single-token target).
        Only matches single-token targets to avoid false positives.
        """
        src_tokens = set(src_norm.split("_"))
        tgt_tokens = set(tgt_norm.split("_"))

        # Single-token target contained in multi-token source
        if len(tgt_tokens) == 1 and len(src_tokens) > 1:
            tgt_word = next(iter(tgt_tokens))
            if tgt_word in src_tokens:
                return f"Token containment: '{tgt_word}' found in source tokens {src_tokens}"

        # Also try with synonym expansion on contained token
        if len(tgt_tokens) == 1 and len(src_tokens) > 1:
            tgt_word = next(iter(tgt_tokens))
            for src_word in src_tokens:
                synonyms = self._synonym_map.get(src_word, set())
                if tgt_word in synonyms:
                    return f"Token containment (synonym): source '{src_word}' ↔ target '{tgt_word}'"

        return None

    def _fusion_pattern_match(self, src_norm: str, tgt_norm: str) -> Optional[str]:
        """
        Match Oracle Fusion CamelCase patterns.
        Fusion uses CamelCase (SupplierName), sources use UPPER_SNAKE (SUPPLIER_NAME).
        """
        # Already normalized to UPPER_SNAKE, so check if they're equal
        # after stripping common prefixes/suffixes
        src_stripped = self._strip_common_affixes(src_norm)
        tgt_stripped = self._strip_common_affixes(tgt_norm)

        if src_stripped == tgt_stripped and src_stripped != src_norm:
            return f"Pattern match after affix removal: {src_stripped}"
        return None

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _normalize(field_name: str) -> str:
        """
        Normalize field name for comparison.
        CamelCase → UPPER_SNAKE, remove special chars, uppercase.
        """
        # CamelCase → UPPER_SNAKE: SupplierName → SUPPLIER_NAME
        name = re.sub(r'(?<=[a-z])(?=[A-Z])', '_', field_name)
        name = re.sub(r'(?<=[A-Z])(?=[A-Z][a-z])', '_', name)
        # Replace non-alphanumeric with underscore
        name = re.sub(r'[^A-Za-z0-9]', '_', name)
        # Collapse multiple underscores
        name = re.sub(r'_+', '_', name)
        # Strip leading/trailing underscores, uppercase
        return name.strip('_').upper()

    def _expand_abbreviations(self, normalized: str) -> str:
        """Expand all abbreviation tokens in a normalized name."""
        parts = normalized.split("_")
        expanded = []
        for part in parts:
            expanded_part = self.abbreviations.get(part, part)
            expanded.append(expanded_part)
        return "_".join(expanded)

    @staticmethod
    def _strip_common_affixes(normalized: str) -> str:
        """Strip common prefixes/suffixes that differ between systems."""
        prefixes = [
            "SOURCE_", "SRC_", "TGT_", "TARGET_",
            "LEGACY_", "OLD_", "NEW_", "X_", "XX_",
        ]
        suffixes = [
            "_ID", "_CODE", "_FLAG", "_IND", "_NUM",
        ]
        result = normalized
        for prefix in prefixes:
            if result.startswith(prefix) and len(result) > len(prefix):
                result = result[len(prefix):]
                break
        for suffix in suffixes:
            if result.endswith(suffix) and len(result) > len(suffix):
                result = result[:-len(suffix)]
                break
        return result

    def _match_pass(
        self,
        source_norm: Dict[str, str],
        target_norm: Dict[str, str],
        matched_sources: Set[str],
        matched_targets: Set[str],
        result: ThesaurusResult,
        match_fn,
        match_type: str,
        confidence: float,
    ) -> None:
        """Run a single matching pass."""
        for src_orig, src_n in source_norm.items():
            if src_orig in matched_sources:
                continue
            for tgt_orig, tgt_n in target_norm.items():
                if tgt_orig in matched_targets:
                    continue
                reasoning = match_fn(src_n, tgt_n)
                if reasoning:
                    result.matches.append(ThesaurusMatch(
                        source_field=src_orig,
                        target_field=tgt_orig,
                        confidence=confidence,
                        match_type=match_type,
                        reasoning=reasoning,
                    ))
                    matched_sources.add(src_orig)
                    matched_targets.add(tgt_orig)
                    break
