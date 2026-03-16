"""
Unit tests for ProfilingService.

Tests column profiling, special char detection, multiline, row shifts, aggregates.
"""
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch


class TestProfilingServiceHelpers:
    """Test the private helper methods of ProfilingService."""

    def _make_service(self):
        from services.profiling_service import ProfilingService
        return ProfilingService(MagicMock())

    # ── Column Profiling ──────────────────────────────────────

    def test_profile_column_nulls(self):
        svc = self._make_service()
        series = pd.Series(['a', None, 'b', None, 'c'])
        result = svc._profile_column(series, 'test_col', 5)
        assert result['null_count'] == 2
        assert result['null_pct'] == 40.0
        assert result['col_name'] == 'test_col'

    def test_profile_column_all_filled(self):
        svc = self._make_service()
        series = pd.Series(['a', 'b', 'c', 'd', 'e'])
        result = svc._profile_column(series, 'test_col', 5)
        assert result['null_count'] == 0
        assert result['null_pct'] == 0.0
        assert result['distinct_count'] == 5

    def test_profile_column_distinct_count(self):
        svc = self._make_service()
        series = pd.Series(['a', 'a', 'b', 'b', 'c'])
        result = svc._profile_column(series, 'test_col', 5)
        assert result['distinct_count'] == 3

    def test_profile_column_top_values(self):
        svc = self._make_service()
        series = pd.Series(['apple'] * 10 + ['banana'] * 5 + ['cherry'] * 3)
        result = svc._profile_column(series, 'fruit', 18)
        assert len(result['top_values']) <= 10
        assert result['top_values'][0]['val'] == 'apple'
        assert result['top_values'][0]['count'] == 10

    # ── Special Characters ────────────────────────────────────

    def test_detect_special_chars(self):
        svc = self._make_service()
        series = pd.Series(['hello', 'world!', 'test$', 'normal', 'ok%'])
        result = svc._detect_special_chars(series)
        # !, $, % are special chars
        assert result['count'] == 3
        assert result['pct'] == 60.0

    def test_detect_special_chars_none(self):
        svc = self._make_service()
        series = pd.Series(['hello', 'world', 'test-ok', 'normal', 'ok@email.com'])
        result = svc._detect_special_chars(series)
        assert result['count'] == 0

    def test_detect_special_chars_empty(self):
        svc = self._make_service()
        series = pd.Series([], dtype=str)
        result = svc._detect_special_chars(series)
        assert result['count'] == 0
        assert result['pct'] == 0.0

    # ── Multiline Detection ───────────────────────────────────

    def test_detect_multiline(self):
        svc = self._make_service()
        series = pd.Series(['line1', 'line1\nline2', 'ok', 'multi\r\nline'])
        result = svc._detect_multiline(series)
        assert result['count'] == 2
        assert result['pct'] == 50.0

    def test_detect_multiline_none(self):
        svc = self._make_service()
        series = pd.Series(['a', 'b', 'c'])
        result = svc._detect_multiline(series)
        assert result['count'] == 0

    # ── Comma in Cell ─────────────────────────────────────────

    def test_detect_comma_in_cell(self):
        svc = self._make_service()
        series = pd.Series(['hello', 'hello, world', 'ok', 'a,b,c'])
        result = svc._detect_comma_in_cell(series)
        assert result['count'] == 2
        assert result['pct'] == 50.0

    # ── Row Shift Detection ───────────────────────────────────

    def test_detect_row_shifts(self):
        svc = self._make_service()
        # Create a DataFrame where one row has most values null (simulating shift)
        df = pd.DataFrame({
            'a': ['1', '2', None, '4'],
            'b': ['x', 'y', None, 'w'],
            'c': ['m', 'n', None, 'p'],
            'd': ['q', 'r', None, 's'],
            'e': ['u', 'v', None, 't'],
        })
        result = svc._detect_structural_issues(df, None, MagicMock())
        # Row 2 has 5/5 nulls = 100% > 80% threshold
        assert result['row_shift_count'] == 1

    def test_detect_row_shifts_no_shifts(self):
        svc = self._make_service()
        df = pd.DataFrame({
            'a': ['1', '2', '3'],
            'b': ['x', 'y', 'z'],
        })
        result = svc._detect_structural_issues(df, None, MagicMock())
        assert result['row_shift_count'] == 0

    # ── Data Type Inference ───────────────────────────────────

    def test_infer_integer(self):
        svc = self._make_service()
        series = pd.Series(['1', '2', '3', '42', '100'])
        assert svc._infer_data_type(series) == 'integer'

    def test_infer_decimal(self):
        svc = self._make_service()
        series = pd.Series(['1.5', '2.3', '3.7'])
        assert svc._infer_data_type(series) == 'decimal'

    def test_infer_string(self):
        svc = self._make_service()
        series = pd.Series(['hello', 'world', 'test'])
        assert svc._infer_data_type(series) == 'string'

    def test_infer_boolean(self):
        svc = self._make_service()
        series = pd.Series(['true', 'false', 'yes', 'no'])
        assert svc._infer_data_type(series) == 'boolean'

    def test_infer_empty(self):
        svc = self._make_service()
        series = pd.Series([], dtype=object)
        assert svc._infer_data_type(series) == 'empty'
