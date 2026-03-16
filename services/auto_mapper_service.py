"""
Auto Mapper Service — Intelligent Source-to-Load Field Mapping Engine

Analyses source table columns and load table columns to automatically
suggest field mappings based on:
1. Exact name match (highest confidence)
2. Thesaurus / column alias group match (ERP domain synonyms)
3. Normalized name match (snake_case ↔ camelCase ↔ lowercase)
4. String similarity (SequenceMatcher)
5. Substring / token overlap
6. Data type compatibility

Returns a list of suggested FieldMappingBulkItem entries with confidence scores.
"""
import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


# ─── Normalization helpers ───────────────────────────────────────────────────

def _normalize(name: str) -> str:
    """Normalize a field name for comparison: lowercase, strip underscores/hyphens, collapse."""
    # camelCase → snake_case
    s = re.sub(r'(?<=[a-z0-9])([A-Z])', r'_\1', name)
    # Remove leading underscores, hyphens → underscore, lowercase
    s = s.lower().replace('-', '_').strip('_')
    # Collapse multiple underscores
    s = re.sub(r'_+', '_', s)
    return s


def _tokenize(name: str) -> set:
    """Split name into meaningful tokens."""
    normalized = _normalize(name)
    return set(normalized.split('_'))


def _similarity(a: str, b: str) -> float:
    """String similarity using SequenceMatcher (0.0 – 1.0)."""
    return SequenceMatcher(None, a, b).ratio()


# Standard columns to skip during auto-mapping
STANDARD_PREFIXES = ('_load_', '_src_', '_oracle_', '_error_', '_retry_',
                     '_created_', '_updated_', '_validation_', '_execution_',
                     '_ref_', '_extracted_')


def _is_standard(name: str) -> bool:
    return any(name.startswith(p) for p in STANDARD_PREFIXES)


# ─── Type compatibility ─────────────────────────────────────────────────────

_COMPATIBLE_TYPES = {
    'VARCHAR': {'TEXT', 'VARCHAR', 'CHAR', 'STRING'},
    'TEXT': {'TEXT', 'VARCHAR', 'CHAR', 'STRING'},
    'INTEGER': {'INTEGER', 'INT', 'BIGINT', 'SMALLINT', 'NUMERIC', 'NUMBER'},
    'BIGINT': {'INTEGER', 'INT', 'BIGINT', 'SMALLINT', 'NUMERIC', 'NUMBER'},
    'NUMERIC': {'NUMERIC', 'NUMBER', 'FLOAT', 'DOUBLE PRECISION', 'REAL', 'INTEGER', 'BIGINT'},
    'BOOLEAN': {'BOOLEAN', 'BOOL'},
    'TIMESTAMP': {'TIMESTAMP', 'DATE', 'TIMESTAMPTZ', 'DATETIME'},
    'DATE': {'DATE', 'TIMESTAMP', 'DATETIME'},
    'JSONB': {'JSONB', 'JSON'},
    'UUID': {'UUID'},
}


def _types_compatible(source_type: str, target_type: str) -> bool:
    """Check if two data types are broadly compatible."""
    s = re.sub(r'\(.*\)', '', source_type or '').strip().upper()
    t = re.sub(r'\(.*\)', '', target_type or '').strip().upper()
    if s == t:
        return True
    # TEXT source is always compatible (source tables store everything as TEXT)
    if s == 'TEXT':
        return True
    compat = _COMPATIBLE_TYPES.get(t, set())
    return s in compat


# ─── Core Auto-Mapping Engine ───────────────────────────────────────────────

class AutoMapperService:
    """
    Auto-maps source columns to load (target) columns.

    Input:
      - source_columns: list of dicts with {name, data_type, ...}
      - target_columns: list of dicts with {name, data_type, api_field_name, is_required, ...}
      - alias_lookup: optional thesaurus dict from ColumnAliasService.build_alias_lookup()

    Output:
      - list of mapping suggestions per target column, each with:
        target_field_name, source_field_name, mapping_type, confidence, reasoning
    """

    # Confidence thresholds
    EXACT_MATCH = 0.98
    THESAURUS_MATCH = 0.95
    COMPOUND_MATCH = 0.92
    NORMALIZED_MATCH = 0.90
    HIGH_SIMILARITY = 0.75
    TOKEN_OVERLAP = 0.60
    MIN_CONFIDENCE = 0.40  # Below this, leave as unmapped

    def __init__(self, alias_lookup: Optional[Dict[str, set]] = None):
        self.alias_lookup = alias_lookup or {}
        # Import compound mappings from thesaurus
        from services.thesaurus_mapping_service import COMPOUND_MAPPINGS
        self._compound_map: Dict[str, set] = {}
        for a, b in COMPOUND_MAPPINGS.items():
            self._compound_map.setdefault(a.upper(), set()).add(b.upper())
            self._compound_map.setdefault(b.upper(), set()).add(a.upper())

    def auto_map(
        self,
        source_columns: List[Dict[str, Any]],
        target_columns: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Generate auto-mapping suggestions.

        Returns list of dicts per target column:
        {
            target_field_name, target_field_type, is_required,
            source_field_name (or None), mapping_type,
            ai_confidence, ai_reasoning, ai_suggested
        }
        """
        # Build source lookup structures
        source_by_exact = {}       # exact lowercase name → source col
        source_by_normalized = {}  # normalized name → source col
        source_list = []

        for col in source_columns:
            name = col.get('name', '')
            if _is_standard(name):
                continue
            dtype = col.get('data_type') or col.get('type') or 'TEXT'
            entry = {'name': name, 'data_type': dtype}
            source_by_exact[name.lower()] = entry
            source_by_normalized[_normalize(name)] = entry
            source_list.append(entry)

        # Track which source columns have been used (prevent double-assignment)
        used_sources = set()
        results = []

        # Score all candidates for each target, then greedily assign best matches
        target_candidates: List[Tuple[Dict, List[Tuple[float, str, str]]]] = []

        for tcol in target_columns:
            tname = tcol.get('name', '')
            if _is_standard(tname):
                continue

            ttype = tcol.get('data_type') or tcol.get('type') or 'VARCHAR'
            is_required = tcol.get('is_required', False)
            api_field = tcol.get('api_field_name', tname)

            # Collect scored candidates
            candidates: List[Tuple[float, str, str]] = []  # (confidence, source_name, reasoning)

            for scol in source_list:
                sname = scol['name']
                stype = scol['data_type']

                conf, reason = self._score_match(sname, stype, tname, ttype, api_field)
                if conf >= self.MIN_CONFIDENCE:
                    candidates.append((conf, sname, reason))

            # Sort by confidence descending
            candidates.sort(key=lambda x: -x[0])

            target_candidates.append((
                {'name': tname, 'type': ttype, 'is_required': is_required},
                candidates,
            ))

        # Greedy assignment: process targets by their best candidate confidence (desc)
        target_candidates.sort(key=lambda x: -x[1][0][0] if x[1] else 0)

        for tcol_info, candidates in target_candidates:
            tname = tcol_info['name']
            ttype = tcol_info['type']
            is_required = tcol_info['is_required']

            matched = False
            for conf, sname, reason in candidates:
                if sname not in used_sources:
                    used_sources.add(sname)
                    results.append({
                        'target_field_name': tname,
                        'target_field_type': ttype,
                        'is_required': is_required,
                        'source_field_name': sname,
                        'mapping_type': 'direct',
                        'ai_confidence': round(conf * 100),
                        'ai_reasoning': reason,
                        'ai_suggested': True,
                    })
                    matched = True
                    break

            if not matched:
                results.append({
                    'target_field_name': tname,
                    'target_field_type': ttype,
                    'is_required': is_required,
                    'source_field_name': None,
                    'mapping_type': 'unmapped',
                    'ai_confidence': 0,
                    'ai_reasoning': 'No matching source column found',
                    'ai_suggested': False,
                })

        # Sort by target_field_name for consistent output
        results.sort(key=lambda r: r['target_field_name'])
        return results

    def _score_match(
        self,
        source_name: str,
        source_type: str,
        target_name: str,
        target_type: str,
        api_field_name: str,
    ) -> Tuple[float, str]:
        """
        Score how well a source column matches a target column.
        Returns (confidence 0.0-1.0, reasoning string).
        """
        # 1. Exact match (case-insensitive)
        if source_name.lower() == target_name.lower():
            conf = self.EXACT_MATCH
            reason = f"Exact name match: {source_name} = {target_name}"
            if not _types_compatible(source_type, target_type):
                conf -= 0.10
                reason += f" (type mismatch: {source_type} → {target_type})"
            return conf, reason

        # 2. Match against api_field_name (Oracle REST field name)
        if api_field_name and source_name.lower() == api_field_name.lower():
            conf = self.EXACT_MATCH
            reason = f"Exact match to API field: {source_name} = {api_field_name}"
            return conf, reason

        # 3. Thesaurus / column alias group match
        if self.alias_lookup:
            s_lower = source_name.lower()
            t_lower = target_name.lower()
            s_aliases = self.alias_lookup.get(s_lower, set())
            if t_lower in s_aliases:
                conf = self.THESAURUS_MATCH
                reason = f"Thesaurus match: {source_name} ↔ {target_name} (same alias group)"
                if not _types_compatible(source_type, target_type):
                    conf -= 0.08
                    reason += f" (type mismatch: {source_type} → {target_type})"
                return conf, reason
            # Also check normalized names against thesaurus
            s_norm_key = _normalize(source_name)
            t_norm_key = _normalize(target_name)
            s_norm_aliases = self.alias_lookup.get(s_norm_key, set())
            if t_norm_key in s_norm_aliases:
                conf = self.THESAURUS_MATCH - 0.02  # Slightly lower for normalized thesaurus
                reason = f"Thesaurus match (normalized): {source_name} ↔ {target_name}"
                if not _types_compatible(source_type, target_type):
                    conf -= 0.08
                return conf, reason
            # Check api_field_name against thesaurus
            if api_field_name:
                a_lower = api_field_name.lower()
                if a_lower in s_aliases or _normalize(api_field_name) in s_norm_aliases:
                    conf = self.THESAURUS_MATCH - 0.02
                    reason = f"Thesaurus match to API field: {source_name} ↔ {api_field_name}"
                    return conf, reason

        # 3b. Compound field mapping (EBS multi-word → Fusion single-word)
        s_upper = _normalize(source_name).upper().replace('_', '')
        t_upper_raw = target_name.upper().replace('_', '').replace('-', '')
        s_norm_upper = _normalize(source_name).upper()
        t_norm_upper = _normalize(target_name).upper()
        # Check compound map both directions
        targets_set = self._compound_map.get(s_norm_upper, set())
        for mapped_name in targets_set:
            # Direct match or collapsed match (handles "ALTERNATE_NAME" vs "ALTERNATENAME")
            if mapped_name == t_norm_upper or mapped_name.replace('_', '') == t_upper_raw:
                return self.COMPOUND_MATCH, f"Compound mapping: {source_name} → {target_name}"
        # Also check reverse direction
        sources_set = self._compound_map.get(t_norm_upper, set())
        for mapped_name in sources_set:
            if mapped_name == s_norm_upper or mapped_name.replace('_', '') == s_upper:
                return self.COMPOUND_MATCH, f"Compound mapping (reverse): {source_name} → {target_name}"

        # 4. Normalized match
        s_norm = _normalize(source_name)
        t_norm = _normalize(target_name)
        if s_norm == t_norm:
            conf = self.NORMALIZED_MATCH
            reason = f"Normalized match: {source_name} → {target_name}"
            if not _types_compatible(source_type, target_type):
                conf -= 0.08
            return conf, reason

        # Also compare against normalized api_field_name
        if api_field_name:
            a_norm = _normalize(api_field_name)
            if s_norm == a_norm:
                conf = self.NORMALIZED_MATCH
                reason = f"Normalized match to API field: {source_name} → {api_field_name}"
                return conf, reason

        # 5. String similarity (SequenceMatcher)
        sim = max(
            _similarity(s_norm, t_norm),
            _similarity(s_norm, _normalize(api_field_name)) if api_field_name else 0,
        )
        if sim >= 0.80:
            conf = self.HIGH_SIMILARITY * sim
            reason = f"High similarity ({sim:.0%}): {source_name} ≈ {target_name}"
            if not _types_compatible(source_type, target_type):
                conf -= 0.08
            return conf, reason

        # 6. Token overlap
        s_tokens = _tokenize(source_name)
        t_tokens = _tokenize(target_name)
        if s_tokens and t_tokens:
            overlap = s_tokens & t_tokens
            union = s_tokens | t_tokens
            jaccard = len(overlap) / len(union) if union else 0
            if jaccard >= 0.5:
                conf = self.TOKEN_OVERLAP * jaccard
                reason = f"Token overlap ({jaccard:.0%}): {overlap}"
                if not _types_compatible(source_type, target_type):
                    conf -= 0.10
                return conf, reason

        # No match
        return 0.0, ""
