"""
Qualification Scoring Service — Dimension-based file readiness scoring.

Scores files using entity-specific qualification dimensions (D1-D8):
  D1: Structural Integrity
  D2: Mandatory Field Completeness
  D3: Domain Validity
  D4: Reference Data Validity (stub)
  D5: Uniqueness & Duplicates
  D6: Mapping Coverage (stub)
  D7: Date Effectivity (HCM only)
  D8: Business Rule Compliance

Computes weighted readiness score, confidence, decision, and auto-creates issues.
"""
import logging
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.qualification_models import (
    QualificationProfile,
    QualificationScore,
    QualificationRule,
)
from src.models.file_model import FileCatalog
from src.models.governance_models import IssueSource, IssueSeverity, IssueType, IssueStatus

logger = logging.getLogger(__name__)


class QualificationScoringService:
    """Scores profiled files across qualification dimensions."""

    def __init__(self, db: Session):
        self.db = db

    def score_file(self, file_id: UUID, load_method: Optional[str] = None) -> QualificationScore:
        """
        Score a profiled file across all qualification dimensions.

        1. Load profile (fail if not profiled)
        2. Load rules for entity type
        3. Compute each dimension score
        4. Normalize weights (exclude stubs)
        5. Calculate readiness as weighted average
        6. Check hard blocks
        7. Compute confidence
        8. Apply decision matrix
        9. Persist score & update file_catalog
        10. Auto-create issues if needed
        """
        # Load profile
        profile = self.db.query(QualificationProfile).filter(
            QualificationProfile.file_id == file_id
        ).first()
        if not profile:
            raise ValueError(f"No profile found for file {file_id}. Run profiling first.")
        if profile.profiling_status != 'completed':
            raise ValueError(f"Profiling not completed for file {file_id} (status={profile.profiling_status})")

        # Load file record
        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        if not file_rec:
            raise ValueError(f"File {file_id} not found in file_catalog")

        entity_type_id = profile.entity_type_id
        if not entity_type_id:
            raise ValueError(f"No entity_type_id on profile for file {file_id}")

        # Resolve load_method: param → file record → default
        resolved_load_method = load_method or getattr(file_rec, 'load_method', None) or 'REST_API'

        # Load rules for this entity
        from services.qualification_rule_service import QualificationRuleService
        rule_svc = QualificationRuleService(self.db)
        rules = rule_svc.get_rules_for_entity(entity_type_id, load_method=resolved_load_method)
        if not rules:
            raise ValueError(f"No qualification rules found for entity {entity_type_id}")

        # Build rules dict keyed by dimension_code
        rules_by_dim = {r.dimension_code: r for r in rules}

        # Compute each dimension
        all_hard_blocks = []
        dimension_details = {}
        dimension_scores = {}

        for dim_code, rule in rules_by_dim.items():
            if not rule.is_active:
                continue
            if rule.is_stub:
                dimension_scores[dim_code] = 100.0
                dimension_details[dim_code] = {'score': 100.0, 'is_stub': True}
                continue

            config = rule.config or {}
            score_val, violations, details = self._compute_dimension(
                dim_code, profile, config
            )

            dimension_scores[dim_code] = score_val
            dimension_details[dim_code] = {
                'score': score_val,
                'violations': violations,
                **details,
            }

            # Collect hard blocks from details
            for hb in details.get('hard_blocks', []):
                all_hard_blocks.append({
                    'dimension': dim_code,
                    'rule': hb.get('rule', ''),
                    'threshold': hb.get('threshold'),
                    'actual': hb.get('actual'),
                    'message': hb.get('message', ''),
                })

        # Normalize weights (exclude stubs)
        weights = self._normalize_weights(rules)

        # Calculate readiness as weighted average
        readiness = 0.0
        for dim_code, w in weights.items():
            readiness += dimension_scores.get(dim_code, 100.0) * w

        # Hard block cap
        if all_hard_blocks:
            readiness = min(readiness, 49.0)

        readiness = round(readiness, 4)

        # Confidence
        confidence, confidence_penalties = self._compute_confidence(
            readiness, dimension_scores, all_hard_blocks, dimension_details,
            rules_by_dim
        )

        # Decision
        decision, decision_reason = self._apply_decision(
            readiness, confidence, all_hard_blocks
        )

        # Recommended actions
        recommended_actions = self._build_recommendations(
            dimension_scores, dimension_details, all_hard_blocks, decision
        )

        # Weights snapshot
        weights_snapshot = {k: round(v, 4) for k, v in weights.items()}

        # Persist score
        scored_at = datetime.now(timezone.utc)
        score = self.db.query(QualificationScore).filter(
            QualificationScore.file_id == file_id
        ).first()

        if not score:
            score = QualificationScore(file_id=file_id)
            self.db.add(score)

        score.profile_id = profile.id
        score.entity_type_id = entity_type_id
        score.project_id = profile.project_id
        score.d1_structural_integrity = dimension_scores.get('D1')
        score.d2_mandatory_completeness = dimension_scores.get('D2')
        score.d3_domain_validity = dimension_scores.get('D3')
        score.d4_reference_validity = dimension_scores.get('D4')
        score.d5_uniqueness_duplicates = dimension_scores.get('D5')
        score.d6_mapping_coverage = dimension_scores.get('D6')
        score.d7_date_effectivity = dimension_scores.get('D7')
        score.d8_business_rule_compliance = dimension_scores.get('D8')
        score.dimension_details = dimension_details
        score.readiness_score = readiness
        score.confidence_score = confidence
        score.decision = decision
        score.decision_reason = decision_reason
        score.hard_blocks = all_hard_blocks
        score.confidence_penalties = confidence_penalties
        score.weights_snapshot = weights_snapshot
        score.recommended_actions = recommended_actions
        score.scored_at = scored_at

        # Update file_catalog
        file_rec.qualification_status = 'completed'
        file_rec.qualification_score = Decimal(str(readiness))
        file_rec.qualification_decision = decision
        file_rec.qualification_completed_at = scored_at

        self.db.flush()

        # Auto-create issues if not READY_FOR_LOAD
        issue_ids = []
        if decision != 'READY_FOR_LOAD':
            issue_ids = self._create_issues(file_id, score, profile, file_rec)
            score.issues_created_count = len(issue_ids)
            score.issue_ids = [str(i) for i in issue_ids]

            # Set file processing_status to 'review'
            file_rec.processing_status = 'review'

        self.db.commit()
        self.db.refresh(score)

        logger.info(
            f"Scoring completed for file {file_id}: "
            f"readiness={readiness}, confidence={confidence}, decision={decision}"
        )
        return score

    # =========================================================================
    # Dimension Computations
    # =========================================================================

    def _compute_dimension(self, dim_code: str, profile, config: dict):
        """Route to the correct dimension computation."""
        dispatch = {
            'D1': self._compute_d1,
            'D2': self._compute_d2,
            'D3': self._compute_d3,
            'D5': self._compute_d5,
            'D7': self._compute_d7,
            'D8': self._compute_d8,
        }
        fn = dispatch.get(dim_code)
        if not fn:
            return 100.0, [], {}
        return fn(profile, config)

    def _resolve_column(self, col_name: str, cp_by_name: dict, alias_lookup: dict):
        """
        Resolve a column name to its profile entry via direct match or alias.

        Returns (column_profile, matched_as, via_alias, aliases_searched).
        """
        col_key = col_name.lower().strip()

        # Direct match
        cp = cp_by_name.get(col_key)
        if cp:
            return cp, col_key, False, []

        # Alias match
        aliases = alias_lookup.get(col_key, set())
        aliases_list = sorted(aliases)
        for alias in aliases_list:
            if alias in cp_by_name:
                return cp_by_name[alias], alias, True, aliases_list

        # Not found
        return None, None, False, aliases_list

    def _compute_d1(self, profile, config: dict):
        """
        D1: Structural Integrity.

        penalty = (malformed/total)*penalty_factor + (row_shift/total)*penalty_factor
                + (encoding_errors>0 ? penalty : 0)
                + special_char/multiline/comma-in-cell penalties
        score = max(0, 100 - penalty)
        Hard block: row_shift_rate > row_shift_block_pct
        """
        total = profile.row_count or 1
        violations = []
        hard_blocks = []

        malformed = profile.malformed_row_count or 0
        row_shifts = profile.row_shift_count or 0
        encoding_err = profile.encoding_errors or 0

        malformed_factor = config.get('malformed_penalty_factor', 50)
        shift_factor = config.get('row_shift_penalty_factor', 40)
        encoding_penalty = config.get('encoding_error_penalty', 10)

        penalty = 0.0
        penalty += (malformed / total) * malformed_factor
        penalty += (row_shifts / total) * shift_factor
        if encoding_err > 0:
            penalty += encoding_penalty

        # Special char penalty
        spec_pct = float(profile.special_char_pct or 0)
        spec_threshold = config.get('special_char_threshold_pct', 10.0)
        if spec_pct > spec_threshold:
            penalty += (spec_pct - spec_threshold) * 0.5
            violations.append(f"Special chars {spec_pct:.1f}% exceeds threshold {spec_threshold}%")

        # Multiline penalty
        ml_pct = float(profile.multiline_pct or 0)
        ml_threshold = config.get('multiline_threshold_pct', 5.0)
        if ml_pct > ml_threshold:
            penalty += (ml_pct - ml_threshold) * 0.5
            violations.append(f"Multiline data {ml_pct:.1f}% exceeds threshold {ml_threshold}%")

        # Comma-in-cell penalty
        cic_pct = float(profile.comma_in_cell_pct or 0)
        cic_threshold = config.get('comma_in_cell_threshold_pct', 10.0)
        if cic_pct > cic_threshold:
            penalty += (cic_pct - cic_threshold) * 0.3
            violations.append(f"Comma-in-cell {cic_pct:.1f}% exceeds threshold {cic_threshold}%")

        if malformed > 0:
            violations.append(f"{malformed} malformed rows detected")
        if row_shifts > 0:
            violations.append(f"{row_shifts} row-shift rows detected")
        if encoding_err > 0:
            violations.append(f"{encoding_err} encoding errors detected")

        # Hard block: row shift rate
        row_shift_block_pct = config.get('row_shift_block_pct', 5.0)
        row_shift_rate = (row_shifts / total * 100) if total > 0 else 0
        if row_shift_rate > row_shift_block_pct:
            hard_blocks.append({
                'rule': 'row_shift_block',
                'threshold': row_shift_block_pct,
                'actual': round(row_shift_rate, 2),
                'message': f"Row shift rate {row_shift_rate:.1f}% exceeds block threshold {row_shift_block_pct}%",
            })

        score = max(0.0, 100.0 - penalty)
        return round(score, 4), violations, {'hard_blocks': hard_blocks}

    def _compute_d2(self, profile, config: dict):
        """
        D2: Mandatory Field Completeness.

        For each mandatory column **that exists in the file**, check
        completeness = non_null / total * 100.
        Columns not found directly are checked against column alias groups.
        Remaining unmapped columns are a mapping concern (D6), not a
        completeness concern — they are skipped with an informational note.
        Hard block: any matched mandatory column below min_completeness_pct.
        If no mandatory columns match, neutral 75.0 score.
        """
        mandatory_cols = config.get('mandatory_columns', [])
        min_completeness = config.get('min_completeness_pct', 95.0)
        unmapped_fallback = config.get('unmapped_fallback_score', 75.0)
        violations = []
        hard_blocks = []
        col_profiles = profile.column_profiles or []

        # Build lookup by column name (case-insensitive)
        cp_by_name = {}
        for cp in col_profiles:
            name = str(cp.get('col_name', '')).lower().strip()
            cp_by_name[name] = cp

        # Build alias lookup for resolving column name variants
        from services.column_alias_service import ColumnAliasService
        alias_svc = ColumnAliasService(self.db)
        alias_lookup = alias_svc.build_alias_lookup()

        completeness_scores = []
        unmapped_cols = []
        column_matches = []

        for col_name in mandatory_cols:
            cp, matched_as, via_alias, aliases_searched = self._resolve_column(
                col_name, cp_by_name, alias_lookup
            )

            if not cp:
                # Column not found — mapping issue, not a completeness issue
                unmapped_cols.append(col_name)
                column_matches.append({
                    'col': col_name,
                    'matched_as': None,
                    'via_alias': False,
                    'found': False,
                    'aliases_searched': aliases_searched,
                })
                continue

            column_matches.append({
                'col': col_name,
                'matched_as': matched_as,
                'via_alias': via_alias,
                'found': True,
            })

            null_pct = cp.get('null_pct', 0)
            completeness = 100.0 - float(null_pct)
            completeness_scores.append(completeness)

            if completeness < min_completeness:
                display_name = (
                    f"'{col_name}' (matched as '{matched_as}')"
                    if via_alias else f"'{col_name}'"
                )
                violations.append(
                    f"Column {display_name} completeness {completeness:.1f}% "
                    f"below threshold {min_completeness}%"
                )
                hard_blocks.append({
                    'rule': 'mandatory_completeness',
                    'threshold': min_completeness,
                    'actual': round(completeness, 2),
                    'message': (
                        f"Mandatory column {display_name} completeness {completeness:.1f}% "
                        f"is below minimum {min_completeness}%"
                    ),
                })

        if unmapped_cols:
            violations.append(
                f"{len(unmapped_cols)} mandatory column(s) not found in file "
                f"(mapping issue — excluded from scoring): "
                + ', '.join(unmapped_cols)
            )

        if completeness_scores:
            # Score matched mandatory columns
            score = sum(completeness_scores) / len(completeness_scores)
        else:
            # No mandatory columns matched — configurable neutral score
            score = unmapped_fallback
            violations.append(
                "No mandatory columns matched file columns — "
                f"neutral score {unmapped_fallback} applied (check column name mapping)"
            )

        return round(score, 4), violations, {
            'hard_blocks': hard_blocks,
            'column_matches': column_matches,
        }

    def _compute_d3(self, profile, config: dict):
        """
        D3: Domain Validity.

        Checks patterns/regex, max_lengths, valid_values for configured columns.
        Uses alias resolution to find columns by alternative names.
        Score = average compliance across checked columns.
        """
        violations = []
        col_profiles = profile.column_profiles or []
        cp_by_name = {
            str(cp.get('col_name', '')).lower().strip(): cp for cp in col_profiles
        }

        # Build alias lookup for column resolution
        from services.column_alias_service import ColumnAliasService
        alias_svc = ColumnAliasService(self.db)
        alias_lookup = alias_svc.build_alias_lookup()

        max_lengths = config.get('max_lengths', {})
        patterns = config.get('patterns', {})
        valid_values = config.get('valid_values', {})

        checks_total = 0
        checks_passed = 0

        # Max length checks
        for col_name, max_len in max_lengths.items():
            cp, _, _, _ = self._resolve_column(col_name, cp_by_name, alias_lookup)
            if not cp:
                continue
            checks_total += 1
            actual_max = cp.get('max_length', 0)
            if actual_max <= max_len:
                checks_passed += 1
            else:
                violations.append(
                    f"Column '{col_name}' max length {actual_max} exceeds limit {max_len}"
                )

        # Pattern validation (regex against top_values)
        for col_name, pattern_str in patterns.items():
            cp, _, _, _ = self._resolve_column(col_name, cp_by_name, alias_lookup)
            if not cp:
                continue
            checks_total += 1
            top_vals = cp.get('top_values', [])
            if not top_vals:
                checks_passed += 1  # No data to validate
                continue
            try:
                regex = re.compile(pattern_str)
                invalid = [
                    tv['val'] for tv in top_vals
                    if tv.get('val') and not regex.match(str(tv['val']))
                ]
                if not invalid:
                    checks_passed += 1
                else:
                    violations.append(
                        f"Column '{col_name}' has {len(invalid)} value(s) not matching "
                        f"pattern '{pattern_str}': {invalid[:3]}"
                    )
            except re.error:
                checks_passed += 1  # Invalid regex — skip gracefully

        # Valid values checks (check if top values are within allowed set)
        for col_name, allowed in valid_values.items():
            cp, _, _, _ = self._resolve_column(col_name, cp_by_name, alias_lookup)
            if not cp:
                continue
            checks_total += 1
            top_vals = cp.get('top_values', [])
            allowed_lower = {v.lower() for v in allowed}
            invalid = [
                tv['val'] for tv in top_vals
                if tv.get('val') and tv['val'].lower().strip() not in allowed_lower
            ]
            if not invalid:
                checks_passed += 1
            else:
                violations.append(
                    f"Column '{col_name}' has invalid values: {invalid[:5]}"
                )

        score = (checks_passed / checks_total * 100) if checks_total > 0 else 100.0
        return round(score, 4), violations, {'hard_blocks': []}

    def _compute_d5(self, profile, config: dict):
        """
        D5: Uniqueness & Duplicates.

        D5 = 100 - (duplicate_rate * 100)
        Hard block: duplicate_rate > block_threshold_pct
        """
        violations = []
        hard_blocks = []

        dup_pct = float(profile.total_duplicate_pct or 0)
        dup_rows = profile.total_duplicate_rows or 0
        block_threshold = config.get('block_threshold_pct', 1.0)

        score = max(0.0, 100.0 - dup_pct)

        if dup_rows > 0:
            violations.append(f"{dup_rows} duplicate rows ({dup_pct:.2f}%)")

        if dup_pct > block_threshold:
            hard_blocks.append({
                'rule': 'duplicate_block',
                'threshold': block_threshold,
                'actual': round(dup_pct, 2),
                'message': f"Duplicate rate {dup_pct:.2f}% exceeds block threshold {block_threshold}%",
            })

        return round(score, 4), violations, {'hard_blocks': hard_blocks}

    def _compute_d7(self, profile, config: dict):
        """
        D7: Date Effectivity (HCM only).

        Check date columns for: valid format compliance, null dates, future dates.
        Auto-discovers additional date columns from file profiles.
        Uses alias resolution to find columns by alternative names.
        """
        date_columns = config.get('date_columns', [])
        col_profiles = profile.column_profiles or []
        cp_by_name = {
            str(cp.get('col_name', '')).lower().strip(): cp for cp in col_profiles
        }

        # Build alias lookup for column resolution
        from services.column_alias_service import ColumnAliasService
        alias_svc = ColumnAliasService(self.db)
        alias_lookup = alias_svc.build_alias_lookup()

        # Build set of file columns that configured date_columns resolve to
        configured_lower = {d.lower().strip() for d in date_columns}
        resolved_file_cols = set(configured_lower)
        for d in date_columns:
            _, matched_as, _, _ = self._resolve_column(d, cp_by_name, alias_lookup)
            if matched_as:
                resolved_file_cols.add(matched_as)

        # Auto-discover date columns from file profiles (inferred as date type)
        # Exclude columns already covered by configured date_columns (direct or alias)
        discovered_dates = []
        for cp in col_profiles:
            col_name = str(cp.get('col_name', '')).lower().strip()
            if cp.get('dtype_inferred') == 'date' and col_name not in resolved_file_cols:
                discovered_dates.append(col_name)

        all_date_columns = list(date_columns) + discovered_dates

        if not all_date_columns:
            return None, [], {}

        violations = []
        hard_blocks = []
        checks_total = 0
        checks_passed = 0
        resolution_info = []

        for col_name in all_date_columns:
            cp, matched_as, via_alias, aliases_searched = self._resolve_column(
                col_name, cp_by_name, alias_lookup
            )

            resolution_info.append({
                'col': col_name,
                'matched_as': matched_as,
                'via_alias': via_alias,
                'found': cp is not None,
                'discovered': col_name in discovered_dates,
            })

            if not cp:
                continue

            checks_total += 1
            dtype = cp.get('dtype_inferred', '')
            null_pct = float(cp.get('null_pct', 0))

            # Check if column was inferred as date type
            if dtype == 'date' and null_pct < 5.0:
                checks_passed += 1
            else:
                if dtype != 'date':
                    violations.append(
                        f"Date column '{col_name}' inferred as '{dtype}' — possible format issues"
                    )
                if null_pct >= 5.0:
                    violations.append(
                        f"Date column '{col_name}' has {null_pct:.1f}% null values"
                    )

        if violations:
            hard_blocks.append({
                'rule': 'date_effectivity',
                'threshold': 0,
                'actual': len(violations),
                'message': f"{len(violations)} date effectivity issues found",
            })

        score = (checks_passed / checks_total * 100) if checks_total > 0 else 100.0
        return round(score, 4), violations, {
            'hard_blocks': hard_blocks,
            'column_resolution': resolution_info,
            'discovered_dates': discovered_dates,
        }

    def _compute_d8(self, profile, config: dict):
        """
        D8: Business Rule Compliance.

        Pre-checks source data against Oracle Fusion business rules using
        profile-level statistics. Rules are fully configurable per entity type
        via the config JSONB column.

        Supported rule types:
          cross_column_not_null — if col A populated, col B must be too
          expected_cardinality  — distinct_count within [min, max] range
          not_all_same          — distinct_count > 1 (data variety)
          value_present         — required value must appear in top_values
          numeric_format        — top_values should parse as numeric
        """
        business_rules = config.get('business_rules', [])
        block_on_fail_count = config.get('block_on_fail_count', 3)
        if not business_rules:
            return 100.0, [], {'hard_blocks': []}

        col_profiles = profile.column_profiles or []
        cp_by_name = {
            str(cp.get('col_name', '')).lower().strip(): cp for cp in col_profiles
        }

        # Build alias lookup for column resolution
        from services.column_alias_service import ColumnAliasService
        alias_svc = ColumnAliasService(self.db)
        alias_lookup = alias_svc.build_alias_lookup()

        violations = []
        hard_blocks = []
        checks_total = 0
        checks_passed = 0
        rule_results = []

        for rule in business_rules:
            rule_type = rule.get('type', '')
            rule_id = rule.get('rule_id', rule_type)
            passed = False

            if rule_type == 'cross_column_not_null':
                passed = self._d8_cross_column_not_null(
                    rule, cp_by_name, alias_lookup, violations
                )

            elif rule_type == 'expected_cardinality':
                passed = self._d8_expected_cardinality(
                    rule, cp_by_name, alias_lookup, violations
                )

            elif rule_type == 'not_all_same':
                passed = self._d8_not_all_same(
                    rule, cp_by_name, alias_lookup, violations
                )

            elif rule_type == 'value_present':
                passed = self._d8_value_present(
                    rule, cp_by_name, alias_lookup, violations
                )

            elif rule_type == 'numeric_format':
                passed = self._d8_numeric_format(
                    rule, cp_by_name, alias_lookup, violations
                )

            else:
                # Unknown rule type — skip gracefully
                rule_results.append({
                    'rule_id': rule_id, 'type': rule_type,
                    'passed': None, 'skipped': True,
                })
                continue

            checks_total += 1
            if passed:
                checks_passed += 1
            rule_results.append({
                'rule_id': rule_id, 'type': rule_type,
                'passed': passed, 'skipped': False,
            })

        fail_count = checks_total - checks_passed
        if fail_count >= block_on_fail_count:
            hard_blocks.append({
                'rule': 'business_rule_compliance',
                'threshold': block_on_fail_count,
                'actual': fail_count,
                'message': (
                    f"{fail_count} business rule(s) failed "
                    f"(block threshold: {block_on_fail_count})"
                ),
            })

        score = (checks_passed / checks_total * 100) if checks_total > 0 else 100.0
        return round(score, 4), violations, {
            'hard_blocks': hard_blocks,
            'rule_results': rule_results,
        }

    # ── D8 rule evaluators ─────────────────────────────────────

    def _d8_cross_column_not_null(self, rule, cp_by_name, alias_lookup, violations):
        """If primary_col populated, dependent_col should also be populated."""
        primary = rule.get('primary_col', '')
        dependent = rule.get('dependent_col', '')
        max_gap = rule.get('max_gap_pct', 10.0)

        cp_p, _, _, _ = self._resolve_column(primary, cp_by_name, alias_lookup)
        cp_d, _, _, _ = self._resolve_column(dependent, cp_by_name, alias_lookup)
        if not cp_p or not cp_d:
            return True  # Can't evaluate — pass

        null_p = float(cp_p.get('null_pct', 0))
        null_d = float(cp_d.get('null_pct', 0))

        # If primary is mostly populated but dependent has high nulls
        gap = null_d - null_p
        if gap > max_gap:
            violations.append(
                f"Business rule: '{dependent}' null rate ({null_d:.1f}%) "
                f"exceeds '{primary}' by {gap:.1f}% (max gap: {max_gap}%)"
            )
            return False
        return True

    def _d8_expected_cardinality(self, rule, cp_by_name, alias_lookup, violations):
        """Column distinct_count should be within [min_distinct, max_distinct]."""
        col = rule.get('column', '')
        min_d = rule.get('min_distinct', 1)
        max_d = rule.get('max_distinct', 999999)

        cp, _, _, _ = self._resolve_column(col, cp_by_name, alias_lookup)
        if not cp:
            return True  # Can't evaluate

        distinct = cp.get('distinct_count', 0)
        if distinct < min_d:
            violations.append(
                f"Business rule: '{col}' has {distinct} distinct values "
                f"(expected at least {min_d})"
            )
            return False
        if distinct > max_d:
            violations.append(
                f"Business rule: '{col}' has {distinct} distinct values "
                f"(expected at most {max_d})"
            )
            return False
        return True

    def _d8_not_all_same(self, rule, cp_by_name, alias_lookup, violations):
        """Column should have more than 1 distinct value (data variety)."""
        col = rule.get('column', '')
        cp, _, _, _ = self._resolve_column(col, cp_by_name, alias_lookup)
        if not cp:
            return True

        distinct = cp.get('distinct_count', 0)
        if distinct <= 1:
            violations.append(
                f"Business rule: '{col}' has only {distinct} distinct value(s) "
                f"— expected variety in data"
            )
            return False
        return True

    def _d8_value_present(self, rule, cp_by_name, alias_lookup, violations):
        """Required value must appear in column's top_values."""
        col = rule.get('column', '')
        required_val = rule.get('required_value', '')
        cp, _, _, _ = self._resolve_column(col, cp_by_name, alias_lookup)
        if not cp:
            return True

        top_vals = cp.get('top_values', [])
        top_val_set = {str(tv.get('val', '')).lower().strip() for tv in top_vals}
        if required_val.lower().strip() not in top_val_set:
            violations.append(
                f"Business rule: '{col}' does not contain required value "
                f"'{required_val}' in top values"
            )
            return False
        return True

    def _d8_numeric_format(self, rule, cp_by_name, alias_lookup, violations):
        """Top values in column should parse as numeric (for amount columns)."""
        col = rule.get('column', '')
        cp, _, _, _ = self._resolve_column(col, cp_by_name, alias_lookup)
        if not cp:
            return True

        top_vals = cp.get('top_values', [])
        if not top_vals:
            return True

        non_numeric = []
        for tv in top_vals:
            val = str(tv.get('val', '')).strip()
            if not val:
                continue
            # Remove common formatting (commas, currency symbols)
            cleaned = val.replace(',', '').replace('$', '').replace('£', '').replace('€', '')
            try:
                float(cleaned)
            except (ValueError, TypeError):
                non_numeric.append(val)

        if non_numeric:
            violations.append(
                f"Business rule: '{col}' has non-numeric values: "
                f"{non_numeric[:3]}"
            )
            return False
        return True

    # =========================================================================
    # Weight Normalization, Confidence, Decision
    # =========================================================================

    def _normalize_weights(self, rules: list) -> dict:
        """Exclude stub dimensions and renormalize active weights to sum=1.0."""
        active = {
            r.dimension_code: float(r.weight)
            for r in rules if r.is_active and not r.is_stub
        }
        total = sum(active.values())
        if total == 0:
            return active
        return {k: v / total for k, v in active.items()}

    def _compute_confidence(self, readiness, dimension_scores, hard_blocks,
                             dimension_details=None, rules_by_dim=None):
        """
        Confidence penalty model with dimension-differentiated penalties.

        base = readiness / 100
        Hard block penalties read from each rule's config.confidence_penalty
        (defaults: D1=-0.30, D2=-0.15, D5=-0.25, D7=-0.15, other=-0.25).
        Alias-match awareness: slight penalty if columns resolved via alias.
        confidence = clamp(base - penalties, 0, 1)
        """
        base = readiness / 100.0
        penalties = []
        rules_by_dim = rules_by_dim or {}

        # Default penalties (used if rule config doesn't specify)
        default_dim_penalty = {
            'D1': -0.30,
            'D2': -0.15,
            'D5': -0.25,
            'D7': -0.15,
            'D8': -0.20,
        }
        for hb in hard_blocks:
            dim = hb.get('dimension', '')
            # Read from rule config, fall back to defaults
            rule = rules_by_dim.get(dim)
            rule_config = (rule.config or {}) if rule else {}
            impact = rule_config.get(
                'confidence_penalty',
                default_dim_penalty.get(dim, -0.25)
            )
            # Ensure negative
            if impact > 0:
                impact = -impact
            penalties.append({
                'type': 'hard_block',
                'dimension': dim,
                'impact': impact,
                'reason': hb.get('message', 'Hard block detected'),
            })

        # Alias-match awareness: slight penalty if columns resolved via alias
        if dimension_details:
            d2_details = dimension_details.get('D2', {})
            if isinstance(d2_details, dict):
                column_matches = d2_details.get('column_matches', [])
                alias_count = sum(1 for m in column_matches if m.get('via_alias'))
                if alias_count > 0:
                    penalties.append({
                        'type': 'alias_resolution',
                        'impact': -0.05,
                        'reason': (
                            f"{alias_count} mandatory column(s) resolved via alias "
                            f"— names differ from expected"
                        ),
                    })

        # Structural score penalty
        d1 = dimension_scores.get('D1', 100)
        if d1 < 90:
            penalties.append({
                'type': 'low_structural',
                'impact': -0.10,
                'reason': f"D1 Structural Integrity score {d1:.1f} is below 90",
            })

        # Duplicate penalty
        d5 = dimension_scores.get('D5', 100)
        if d5 < 95:
            penalties.append({
                'type': 'duplicates_detected',
                'impact': -0.10,
                'reason': f"D5 Uniqueness score {d5:.1f} indicates duplicate records",
            })

        total_penalty = sum(p['impact'] for p in penalties)
        confidence = max(0.0, min(1.0, base + total_penalty))
        return round(confidence, 4), penalties

    def _apply_decision(self, readiness, confidence, hard_blocks):
        """
        Decision matrix:
        - Any hard_block -> BLOCKED
        - readiness >= 85 AND confidence >= 0.85 -> READY_FOR_LOAD
        - readiness >= 70 AND confidence >= 0.65 -> READY_WITH_FIXES
        - else -> BLOCKED
        """
        if hard_blocks:
            block_dims = list({hb['dimension'] for hb in hard_blocks})
            return (
                'BLOCKED',
                f"Hard blocks in dimensions: {', '.join(block_dims)}"
            )

        if readiness >= 85 and confidence >= 0.85:
            return ('READY_FOR_LOAD', 'All quality thresholds met')

        if readiness >= 70 and confidence >= 0.65:
            return (
                'READY_WITH_FIXES',
                f"Readiness {readiness:.1f}% and confidence {confidence:.2f} — minor fixes needed"
            )

        return (
            'BLOCKED',
            f"Readiness {readiness:.1f}% or confidence {confidence:.2f} below minimum thresholds"
        )

    def _build_recommendations(self, dimension_scores, dimension_details, hard_blocks, decision):
        """Build list of recommended actions based on scoring results."""
        actions = []

        if decision == 'READY_FOR_LOAD':
            actions.append("File is ready for Oracle Fusion load")
            return actions

        for hb in hard_blocks:
            actions.append(f"[BLOCKING] {hb['message']}")

        for dim_code, details in dimension_details.items():
            if isinstance(details, dict) and details.get('is_stub'):
                continue
            score = dimension_scores.get(dim_code, 100)
            if score < 85:
                viols = details.get('violations', []) if isinstance(details, dict) else []
                for v in viols[:3]:
                    actions.append(f"[{dim_code}] {v}")

        return actions

    # =========================================================================
    # Decision Override
    # =========================================================================

    def override_decision(
        self,
        file_id: UUID,
        decision: str,
        reason: str,
        overridden_by: str = "system",
    ) -> QualificationScore:
        """Apply a manual decision override to an existing score."""
        score = self.db.query(QualificationScore).filter(
            QualificationScore.file_id == file_id
        ).first()
        if not score:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"No score for file {file_id}")

        score.decision_override = decision
        score.decision_override_reason = reason
        score.decision_overridden_by = overridden_by
        score.decision_overridden_at = datetime.now(timezone.utc)

        # Update file_catalog effective decision
        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        if file_rec:
            file_rec.qualification_decision = decision

        self.db.commit()
        self.db.refresh(score)

        logger.info(
            f"Decision override for file {file_id}: {decision} by {overridden_by}"
        )
        return score

    # =========================================================================
    # Issue Auto-Creation
    # =========================================================================

    @staticmethod
    def _remediation_for_block(hb: dict) -> str:
        """Return remediation suggestion for a hard block."""
        dim = hb.get('dimension', '')
        rule = hb.get('rule', '')

        if dim == 'D1':
            if rule == 'row_shift_block':
                return (
                    "Fix row-shift issues: check for missing delimiters, "
                    "unescaped quotes, or merged cells in the source file. "
                    "Re-export from source system with consistent formatting."
                )
            return (
                "Review structural integrity issues in the source file. "
                "Check encoding, special characters, and row formatting."
            )
        elif dim == 'D2':
            return (
                "Populate missing mandatory fields or verify column name mapping. "
                "Check if the source system uses different column names (thesaurus aliases)."
            )
        elif dim == 'D5':
            return (
                "Remove or merge duplicate records. Check natural key columns for "
                "unintended duplicates caused by trailing spaces or case differences."
            )
        elif dim == 'D7':
            return (
                "Fix date format issues. Ensure date columns use consistent "
                "YYYY-MM-DD format and reduce null date percentages below threshold."
            )
        elif dim == 'D8':
            return (
                "Review business rule violations. Ensure cross-column consistency, "
                "expected data variety, and Oracle Fusion validation prerequisites are met."
            )
        return "Review the flagged data quality issue and apply corrections before requalifying."

    def _create_issues(self, file_id, score, profile, file_rec):
        """
        Auto-create governance issues for qualification failures.

        Creates a parent issue + child issues per dimension failure.
        Child severity is dimension-aware: D1/D5=CRITICAL, D2/D7=HIGH.
        """
        from services.issue_service import IssueService

        issue_svc = IssueService(self.db)
        created_ids = []

        severity = (
            IssueSeverity.CRITICAL if score.decision == 'BLOCKED'
            else IssueSeverity.HIGH
        )

        # Build dimension summary for validation_context
        dimension_summary = {}
        for k, v in (score.dimension_details or {}).items():
            if isinstance(v, dict) and not v.get('is_stub'):
                dimension_summary[k] = {
                    'score': v.get('score'),
                    'violation_count': len(v.get('violations', [])),
                }

        # Parent issue
        parent = issue_svc.create_issue(
            project_id=UUID(str(profile.project_id)),
            title=f"Qualification: {score.decision} — {file_rec.original_filename}",
            description=(
                f"Data qualification scoring result: {score.decision}\n"
                f"Readiness: {score.readiness_score}%, "
                f"Confidence: {score.confidence_score}\n"
                f"File: {file_rec.original_filename}\n"
                f"Hard blocks: {len(score.hard_blocks or [])}\n"
                f"Recommended actions:\n" +
                "\n".join(f"- {a}" for a in (score.recommended_actions or []))
            ),
            issue_type=IssueType.DATA_QUALITY,
            severity=severity,
            raised_by="SYSTEM",
            source=IssueSource.AUTO_PROFILING,
            is_auto_generated=True,
            assigned_to=str(file_rec.uploaded_by) if file_rec.uploaded_by else None,
            affected_records=profile.row_count or 0,
            validation_context={
                'readiness_score': float(score.readiness_score) if score.readiness_score else 0,
                'confidence_score': float(score.confidence_score) if score.confidence_score else 0,
                'decision': score.decision,
                'file_id': str(file_id),
                'dimensions_evaluated': list((score.dimension_details or {}).keys()),
                'hard_block_count': len(score.hard_blocks or []),
                'dimension_summary': dimension_summary,
            },
        )
        created_ids.append(parent.id)

        # Dimension-aware child severity
        dim_severity_map = {
            'D1': IssueSeverity.CRITICAL,
            'D5': IssueSeverity.CRITICAL,
            'D2': IssueSeverity.HIGH,
            'D7': IssueSeverity.HIGH,
            'D8': IssueSeverity.HIGH,
        }

        # Child issues per hard block
        for hb in (score.hard_blocks or []):
            child_severity = dim_severity_map.get(
                hb['dimension'], IssueSeverity.CRITICAL
            )
            remediation = self._remediation_for_block(hb)

            child = issue_svc.create_issue(
                project_id=UUID(str(profile.project_id)),
                title=f"[{hb['dimension']}] {hb['message'][:100]}",
                description=(
                    f"Hard block in dimension {hb['dimension']}:\n"
                    f"Rule: {hb.get('rule', 'N/A')}\n"
                    f"Threshold: {hb.get('threshold')}\n"
                    f"Actual: {hb.get('actual')}\n"
                    f"Message: {hb['message']}\n\n"
                    f"Remediation: {remediation}"
                ),
                issue_type=IssueType.DATA_QUALITY,
                severity=child_severity,
                raised_by="SYSTEM",
                source=IssueSource.AUTO_PROFILING,
                is_auto_generated=True,
                parent_issue_id=UUID(str(parent.id)),
                assigned_to=str(file_rec.uploaded_by) if file_rec.uploaded_by else None,
                validation_context={
                    'dimension': hb['dimension'],
                    'rule': hb.get('rule'),
                    'threshold': hb.get('threshold'),
                    'actual': hb.get('actual'),
                    'remediation': remediation,
                },
            )
            created_ids.append(child.id)

        return created_ids
