"""
Unit tests for QualificationScoringService.

Tests dimension computations, weight normalization, decision matrix, confidence.
"""
import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal


class MockProfile:
    """Mock QualificationProfile for testing."""
    def __init__(self, **kwargs):
        defaults = {
            'id': 'profile-001',
            'file_id': 'file-001',
            'entity_type_id': 'entity-001',
            'project_id': 'project-001',
            'profiling_status': 'completed',
            'row_count': 1000,
            'column_count': 10,
            'column_profiles': [],
            'total_null_pct': Decimal('0'),
            'total_duplicate_pct': Decimal('0'),
            'total_duplicate_rows': 0,
            'special_char_pct': Decimal('0'),
            'multiline_pct': Decimal('0'),
            'comma_in_cell_pct': Decimal('0'),
            'empty_column_count': 0,
            'malformed_row_count': 0,
            'row_shift_count': 0,
            'encoding_errors': 0,
        }
        defaults.update(kwargs)
        for k, v in defaults.items():
            setattr(self, k, v)


class MockRule:
    """Mock QualificationRule for testing."""
    def __init__(self, dim_code, weight, is_stub=False, is_active=True, config=None):
        self.dimension_code = dim_code
        self.weight = weight
        self.is_stub = is_stub
        self.is_active = is_active
        self.config = config or {}


def _mock_alias_lookup(mapping=None):
    """Create a mock ColumnAliasService that returns the given alias mapping."""
    mock_svc = MagicMock()
    mock_svc.build_alias_lookup.return_value = mapping or {}
    return mock_svc


# ── D1: Structural Integrity ──────────────────────────────────

class TestComputeD1:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    def test_no_issues_score_100(self):
        svc = self._make_service()
        profile = MockProfile()
        config = {'row_shift_block_pct': 5.0, 'malformed_penalty_factor': 50,
                  'row_shift_penalty_factor': 40, 'encoding_error_penalty': 10}
        score, violations, details = svc._compute_d1(profile, config)
        assert score == 100.0
        assert violations == []
        assert details['hard_blocks'] == []

    def test_with_row_shifts(self):
        svc = self._make_service()
        profile = MockProfile(row_shift_count=20, row_count=1000)
        config = {'row_shift_block_pct': 5.0, 'row_shift_penalty_factor': 40,
                  'malformed_penalty_factor': 50, 'encoding_error_penalty': 10}
        score, violations, details = svc._compute_d1(profile, config)
        # penalty = (20/1000)*40 = 0.8, score = 99.2
        assert score < 100
        assert score > 90
        assert any('row-shift' in v for v in violations)

    def test_hard_block_row_shift(self):
        svc = self._make_service()
        profile = MockProfile(row_shift_count=60, row_count=1000)
        config = {'row_shift_block_pct': 5.0, 'row_shift_penalty_factor': 40,
                  'malformed_penalty_factor': 50, 'encoding_error_penalty': 10}
        score, violations, details = svc._compute_d1(profile, config)
        assert len(details['hard_blocks']) > 0
        assert details['hard_blocks'][0]['rule'] == 'row_shift_block'

    def test_encoding_errors_penalty(self):
        svc = self._make_service()
        profile = MockProfile(encoding_errors=5)
        config = {'row_shift_block_pct': 5.0, 'malformed_penalty_factor': 50,
                  'row_shift_penalty_factor': 40, 'encoding_error_penalty': 10}
        score, violations, details = svc._compute_d1(profile, config)
        assert score == 90.0  # 100 - 10


# ── D2: Mandatory Completeness ────────────────────────────────

class TestComputeD2:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_all_complete(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'null_pct': 0},
            {'col_name': 'country', 'null_pct': 0},
        ])
        config = {'mandatory_columns': ['supplier_name', 'country'], 'min_completeness_pct': 95}
        score, violations, details = svc._compute_d2(profile, config)
        assert score == 100.0
        assert violations == []

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_missing_mandatory_column_excluded_from_scoring(self, MockAliasCls):
        """Missing columns are excluded (mapping issue) — only matched columns scored."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'null_pct': 0},
        ])
        config = {'mandatory_columns': ['supplier_name', 'country'], 'min_completeness_pct': 95}
        score, violations, details = svc._compute_d2(profile, config)
        # Only supplier_name matched (100%), country excluded → score = 100
        assert score == 100.0
        assert any('country' in v and 'not found' in v for v in violations)
        # Unmapped column has aliases_searched info
        unmapped = [m for m in details['column_matches'] if not m['found']]
        assert len(unmapped) == 1
        assert 'aliases_searched' in unmapped[0]

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_alias_resolution(self, MockAliasCls):
        """Column resolved via alias when direct name doesn't match."""
        MockAliasCls.return_value = _mock_alias_lookup({
            'vendor_name': {'vendor_name', 'supplier_name'},
            'supplier_name': {'vendor_name', 'supplier_name'},
        })
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'vendor_name', 'null_pct': 2},
        ])
        config = {'mandatory_columns': ['supplier_name'], 'min_completeness_pct': 95}
        score, violations, details = svc._compute_d2(profile, config)
        assert score == 98.0  # 100 - 2
        matched = [m for m in details['column_matches'] if m['found']]
        assert len(matched) == 1
        assert matched[0]['via_alias'] is True
        assert matched[0]['matched_as'] == 'vendor_name'

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_neutral_fallback_when_no_columns_match(self, MockAliasCls):
        """When NO mandatory columns match, neutral fallback score (configurable)."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'some_other_col', 'null_pct': 5},
        ])
        config = {
            'mandatory_columns': ['supplier_name', 'country'],
            'min_completeness_pct': 95,
            'unmapped_fallback_score': 75.0,
        }
        score, violations, details = svc._compute_d2(profile, config)
        assert score == 75.0
        assert any('neutral score' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_below_threshold(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'null_pct': 10},  # 90% completeness
        ])
        config = {'mandatory_columns': ['supplier_name'], 'min_completeness_pct': 95}
        score, violations, details = svc._compute_d2(profile, config)
        assert score == 90.0
        assert len(details['hard_blocks']) > 0


# ── D3: Domain Validity ──────────────────────────────────────

class TestComputeD3:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_pattern_validation_pass(self, MockAliasCls):
        """Pattern regex passes when top_values match."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {
                'col_name': 'email',
                'max_length': 50,
                'top_values': [
                    {'val': 'user@example.com', 'count': 10},
                    {'val': 'admin@test.org', 'count': 5},
                ],
            },
        ])
        config = {
            'max_lengths': {},
            'patterns': {'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'},
            'valid_values': {},
        }
        score, violations, details = svc._compute_d3(profile, config)
        assert score == 100.0
        assert violations == []

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_pattern_validation_fail(self, MockAliasCls):
        """Pattern regex fails when top_values don't match."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {
                'col_name': 'email',
                'max_length': 50,
                'top_values': [
                    {'val': 'not-an-email', 'count': 10},
                    {'val': 'user@example.com', 'count': 5},
                ],
            },
        ])
        config = {
            'max_lengths': {},
            'patterns': {'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'},
            'valid_values': {},
        }
        score, violations, details = svc._compute_d3(profile, config)
        assert score == 0.0  # 0 of 1 checks passed
        assert any('not matching pattern' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_max_length_check(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'max_length': 300},
        ])
        config = {
            'max_lengths': {'supplier_name': 240},
            'patterns': {},
            'valid_values': {},
        }
        score, violations, details = svc._compute_d3(profile, config)
        assert score == 0.0
        assert any('max length' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_alias_resolution_in_d3(self, MockAliasCls):
        """D3 resolves columns via alias lookup."""
        MockAliasCls.return_value = _mock_alias_lookup({
            'vendor_name': {'vendor_name', 'supplier_name'},
            'supplier_name': {'vendor_name', 'supplier_name'},
        })
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'vendor_name', 'max_length': 100},
        ])
        config = {
            'max_lengths': {'supplier_name': 240},
            'patterns': {},
            'valid_values': {},
        }
        score, violations, details = svc._compute_d3(profile, config)
        assert score == 100.0  # resolved via alias, max_length 100 < 240


# ── D5: Uniqueness & Duplicates ───────────────────────────────

class TestComputeD5:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    def test_no_duplicates(self):
        svc = self._make_service()
        profile = MockProfile(total_duplicate_pct=Decimal('0'), total_duplicate_rows=0)
        config = {'block_threshold_pct': 1.0}
        score, violations, details = svc._compute_d5(profile, config)
        assert score == 100.0
        assert violations == []

    def test_high_duplicates_hard_block(self):
        svc = self._make_service()
        profile = MockProfile(total_duplicate_pct=Decimal('5.0'), total_duplicate_rows=50)
        config = {'block_threshold_pct': 1.0}
        score, violations, details = svc._compute_d5(profile, config)
        assert score == 95.0
        assert len(details['hard_blocks']) > 0


# ── D7: Date Effectivity ──────────────────────────────────────

class TestComputeD7:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_valid_dates(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'start_date', 'dtype_inferred': 'date', 'null_pct': 0},
            {'col_name': 'hire_date', 'dtype_inferred': 'date', 'null_pct': 1.0},
        ])
        config = {'date_columns': ['start_date', 'hire_date']}
        score, violations, details = svc._compute_d7(profile, config)
        assert score == 100.0

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_no_date_columns(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile()
        config = {'date_columns': []}
        score, violations, details = svc._compute_d7(profile, config)
        assert score is None

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_skipped_for_non_hcm(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile()
        config = {}  # no date_columns
        score, violations, details = svc._compute_d7(profile, config)
        assert score is None

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_auto_discovery_date_columns(self, MockAliasCls):
        """D7 auto-discovers date columns from file profiles even if not configured."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'effective_date', 'dtype_inferred': 'date', 'null_pct': 0},
            {'col_name': 'name', 'dtype_inferred': 'string', 'null_pct': 0},
        ])
        # date_columns empty but file has a date-inferred column
        config = {'date_columns': []}
        score, violations, details = svc._compute_d7(profile, config)
        # Should auto-discover effective_date
        assert score == 100.0
        assert 'effective_date' in details.get('discovered_dates', [])

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_alias_resolution_in_d7(self, MockAliasCls):
        """D7 resolves date columns via alias when direct name doesn't match."""
        MockAliasCls.return_value = _mock_alias_lookup({
            'start_date': {'start_date', 'effective_start_date'},
            'effective_start_date': {'start_date', 'effective_start_date'},
        })
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'effective_start_date', 'dtype_inferred': 'date', 'null_pct': 0},
        ])
        config = {'date_columns': ['start_date']}
        score, violations, details = svc._compute_d7(profile, config)
        assert score == 100.0
        resolution = details.get('column_resolution', [])
        matched = [r for r in resolution if r['found']]
        assert len(matched) == 1
        assert matched[0]['via_alias'] is True


# ── Weight Normalization ──────────────────────────────────────

class TestNormalizeWeights:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    def test_stubs_excluded(self):
        svc = self._make_service()
        rules = [
            MockRule('D1', 0.15),
            MockRule('D2', 0.30),
            MockRule('D3', 0.10),
            MockRule('D4', 0.20, is_stub=True),
            MockRule('D5', 0.15),
            MockRule('D6', 0.10, is_stub=True),
        ]
        weights = svc._normalize_weights(rules)
        assert 'D4' not in weights
        assert 'D6' not in weights
        assert abs(sum(weights.values()) - 1.0) < 0.01

    def test_inactive_excluded(self):
        svc = self._make_service()
        rules = [
            MockRule('D1', 0.50),
            MockRule('D2', 0.50, is_active=False),
        ]
        weights = svc._normalize_weights(rules)
        assert 'D2' not in weights
        assert weights['D1'] == 1.0


# ── Decision Matrix ───────────────────────────────────────────

class TestDecisionMatrix:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    def test_blocked_with_hard_blocks(self):
        svc = self._make_service()
        decision, reason = svc._apply_decision(90, 0.90, [{'dimension': 'D1', 'message': 'test'}])
        assert decision == 'BLOCKED'

    def test_ready_for_load(self):
        svc = self._make_service()
        decision, reason = svc._apply_decision(90, 0.90, [])
        assert decision == 'READY_FOR_LOAD'

    def test_ready_with_fixes(self):
        svc = self._make_service()
        decision, reason = svc._apply_decision(75, 0.70, [])
        assert decision == 'READY_WITH_FIXES'

    def test_blocked_low_scores(self):
        svc = self._make_service()
        decision, reason = svc._apply_decision(50, 0.40, [])
        assert decision == 'BLOCKED'


# ── Confidence Penalties ──────────────────────────────────────

class TestConfidence:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    def test_no_penalties(self):
        svc = self._make_service()
        conf, penalties = svc._compute_confidence(90, {'D1': 95, 'D5': 100}, [])
        assert conf == 0.9
        assert len(penalties) == 0

    def test_hard_block_penalty_from_config(self):
        """Hard block penalty read from rule config.confidence_penalty."""
        svc = self._make_service()
        hard_blocks = [{'dimension': 'D2', 'message': 'test block'}]
        rules_by_dim = {'D2': MockRule('D2', 0.30, config={'confidence_penalty': 0.20})}
        conf, penalties = svc._compute_confidence(
            90, {'D1': 95, 'D5': 100}, hard_blocks,
            rules_by_dim=rules_by_dim
        )
        # base=0.9, D2 penalty=-0.20 → 0.7
        assert conf == 0.7
        assert any(p['type'] == 'hard_block' for p in penalties)

    def test_hard_block_default_penalty(self):
        """Without config, uses default penalty per dimension."""
        svc = self._make_service()
        hard_blocks = [{'dimension': 'D1', 'message': 'test block'}]
        conf, penalties = svc._compute_confidence(
            90, {'D1': 95, 'D5': 100}, hard_blocks
        )
        # base=0.9, D1 default=-0.30 → 0.6
        assert conf == 0.6
        assert any(p['type'] == 'hard_block' for p in penalties)

    def test_alias_match_penalty(self):
        """Confidence penalized when D2 columns resolved via alias."""
        svc = self._make_service()
        dimension_details = {
            'D2': {
                'score': 95.0,
                'column_matches': [
                    {'col': 'supplier_name', 'via_alias': True, 'found': True},
                ],
            },
        }
        conf, penalties = svc._compute_confidence(
            90, {'D1': 95, 'D5': 100}, [],
            dimension_details=dimension_details,
        )
        alias_pen = [p for p in penalties if p['type'] == 'alias_resolution']
        assert len(alias_pen) == 1
        assert alias_pen[0]['impact'] == -0.05

    def test_low_structural_penalty(self):
        svc = self._make_service()
        conf, penalties = svc._compute_confidence(90, {'D1': 70, 'D5': 100}, [])
        assert any(p['type'] == 'low_structural' for p in penalties)

    def test_confidence_clamped(self):
        svc = self._make_service()
        hard_blocks = [
            {'dimension': 'D1', 'message': 'b1'},
            {'dimension': 'D2', 'message': 'b2'},
            {'dimension': 'D5', 'message': 'b3'},
            {'dimension': 'D7', 'message': 'b4'},
            {'dimension': 'D1', 'message': 'b5'},
        ]
        conf, penalties = svc._compute_confidence(10, {'D1': 50, 'D5': 50}, hard_blocks)
        assert conf >= 0.0


# ── Remediation Helper ───────────────────────────────────────

class TestRemediation:
    def test_d1_row_shift(self):
        from services.qualification_scoring_service import QualificationScoringService
        result = QualificationScoringService._remediation_for_block(
            {'dimension': 'D1', 'rule': 'row_shift_block'}
        )
        assert 'row-shift' in result.lower()

    def test_d2_mandatory(self):
        from services.qualification_scoring_service import QualificationScoringService
        result = QualificationScoringService._remediation_for_block(
            {'dimension': 'D2', 'rule': 'mandatory_completeness'}
        )
        assert 'mandatory' in result.lower() or 'column name' in result.lower()

    def test_d5_duplicates(self):
        from services.qualification_scoring_service import QualificationScoringService
        result = QualificationScoringService._remediation_for_block(
            {'dimension': 'D5', 'rule': 'duplicate_block'}
        )
        assert 'duplicate' in result.lower()

    def test_d7_date(self):
        from services.qualification_scoring_service import QualificationScoringService
        result = QualificationScoringService._remediation_for_block(
            {'dimension': 'D7', 'rule': 'date_effectivity'}
        )
        assert 'date' in result.lower()

    def test_d8_business_rule(self):
        from services.qualification_scoring_service import QualificationScoringService
        result = QualificationScoringService._remediation_for_block(
            {'dimension': 'D8', 'rule': 'business_rule_compliance'}
        )
        assert 'business rule' in result.lower()


# ── D8: Business Rule Compliance ────────────────────────────

class TestComputeD8:
    def _make_service(self):
        from services.qualification_scoring_service import QualificationScoringService
        return QualificationScoringService(MagicMock())

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_no_rules_score_100(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[])
        config = {'business_rules': []}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0
        assert violations == []

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_cross_column_not_null_pass(self, MockAliasCls):
        """Dependent column is populated when primary is populated."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'null_pct': 2},
            {'col_name': 'country', 'null_pct': 3},
        ])
        config = {'business_rules': [{
            'type': 'cross_column_not_null',
            'primary_col': 'supplier_name',
            'dependent_col': 'country',
            'max_gap_pct': 10.0,
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0
        assert details['rule_results'][0]['passed'] is True

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_cross_column_not_null_fail(self, MockAliasCls):
        """Dependent column has much higher null rate than primary."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_name', 'null_pct': 2},
            {'col_name': 'country', 'null_pct': 50},
        ])
        config = {'business_rules': [{
            'type': 'cross_column_not_null',
            'primary_col': 'supplier_name',
            'dependent_col': 'country',
            'max_gap_pct': 10.0,
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert details['rule_results'][0]['passed'] is False
        assert any('country' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_expected_cardinality_pass(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_type', 'distinct_count': 5},
        ])
        config = {'business_rules': [{
            'type': 'expected_cardinality',
            'column': 'supplier_type',
            'min_distinct': 2,
            'max_distinct': 20,
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_expected_cardinality_too_low(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'supplier_type', 'distinct_count': 1},
        ])
        config = {'business_rules': [{
            'type': 'expected_cardinality',
            'column': 'supplier_type',
            'min_distinct': 2,
            'max_distinct': 20,
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert any('at least 2' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_not_all_same_pass(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'country', 'distinct_count': 5},
        ])
        config = {'business_rules': [{
            'type': 'not_all_same',
            'column': 'country',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_not_all_same_fail(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'country', 'distinct_count': 1},
        ])
        config = {'business_rules': [{
            'type': 'not_all_same',
            'column': 'country',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert any('variety' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_value_present_pass(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'status', 'top_values': [
                {'val': 'Active', 'count': 80},
                {'val': 'Inactive', 'count': 20},
            ]},
        ])
        config = {'business_rules': [{
            'type': 'value_present',
            'column': 'status',
            'required_value': 'Active',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_value_present_fail(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'status', 'top_values': [
                {'val': 'Inactive', 'count': 100},
            ]},
        ])
        config = {'business_rules': [{
            'type': 'value_present',
            'column': 'status',
            'required_value': 'Active',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert any('Active' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_numeric_format_pass(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'amount', 'top_values': [
                {'val': '1,234.56', 'count': 10},
                {'val': '$500.00', 'count': 5},
                {'val': '99.9', 'count': 3},
            ]},
        ])
        config = {'business_rules': [{
            'type': 'numeric_format',
            'column': 'amount',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_numeric_format_fail(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'amount', 'top_values': [
                {'val': 'N/A', 'count': 10},
                {'val': 'TBD', 'count': 5},
            ]},
        ])
        config = {'business_rules': [{
            'type': 'numeric_format',
            'column': 'amount',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert any('non-numeric' in v for v in violations)

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_block_threshold(self, MockAliasCls):
        """Hard block triggered when fail count >= block_on_fail_count."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'col_a', 'distinct_count': 1},
            {'col_name': 'col_b', 'distinct_count': 1},
            {'col_name': 'col_c', 'distinct_count': 1},
        ])
        config = {
            'block_on_fail_count': 2,
            'business_rules': [
                {'type': 'not_all_same', 'column': 'col_a'},
                {'type': 'not_all_same', 'column': 'col_b'},
                {'type': 'not_all_same', 'column': 'col_c'},
            ],
        }
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 0.0
        assert len(details['hard_blocks']) > 0
        assert details['hard_blocks'][0]['actual'] == 3

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_unknown_rule_type_skipped(self, MockAliasCls):
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[])
        config = {'business_rules': [
            {'type': 'future_rule_type', 'column': 'foo'},
        ]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0
        assert details['rule_results'][0]['skipped'] is True

    @patch('services.column_alias_service.ColumnAliasService', autospec=False)
    def test_missing_column_passes_gracefully(self, MockAliasCls):
        """If a rule references a column not in the file, it passes (can't evaluate)."""
        MockAliasCls.return_value = _mock_alias_lookup()
        svc = self._make_service()
        profile = MockProfile(column_profiles=[
            {'col_name': 'other_col', 'distinct_count': 5},
        ])
        config = {'business_rules': [{
            'type': 'not_all_same',
            'column': 'missing_col',
        }]}
        score, violations, details = svc._compute_d8(profile, config)
        assert score == 100.0
