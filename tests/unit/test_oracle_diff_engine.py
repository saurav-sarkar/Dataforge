"""
Unit tests for OracleDiffEngine.
"""

import pytest
from services.oracle_diff_engine import OracleDiffEngine, FieldDiff, ResourceDiff


class TestFieldDiff:
    """Test field-level diffing logic."""

    def test_no_changes(self):
        existing = [{"name": "InvoiceId", "type": "integer", "required": True}]
        discovered = [{"name": "InvoiceId", "type": "integer", "required": True}]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 0

    def test_added_field(self):
        existing = [{"name": "InvoiceId", "type": "integer"}]
        discovered = [
            {"name": "InvoiceId", "type": "integer"},
            {"name": "NewField", "type": "string"},
        ]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 1
        assert diffs[0].change_type == "added"
        assert diffs[0].field_name == "NewField"
        assert diffs[0].is_breaking is False

    def test_removed_required_field_is_breaking(self):
        existing = [
            {"name": "InvoiceId", "type": "integer", "required": True},
            {"name": "Amount", "type": "number", "required": True},
        ]
        discovered = [{"name": "InvoiceId", "type": "integer", "required": True}]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 1
        assert diffs[0].change_type == "removed"
        assert diffs[0].is_breaking is True

    def test_removed_optional_field_not_breaking(self):
        existing = [
            {"name": "InvoiceId", "type": "integer"},
            {"name": "Description", "type": "string", "required": False},
        ]
        discovered = [{"name": "InvoiceId", "type": "integer"}]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 1
        assert diffs[0].is_breaking is False

    def test_type_change_is_breaking(self):
        existing = [{"name": "Amount", "type": "number"}]
        discovered = [{"name": "Amount", "type": "string"}]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 1
        assert diffs[0].change_type == "modified"
        assert diffs[0].is_breaking is True

    def test_required_added_is_breaking(self):
        existing = [{"name": "Status", "type": "string", "required": False}]
        discovered = [{"name": "Status", "type": "string", "required": True}]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 1
        assert diffs[0].is_breaking is True

    def test_multiple_changes(self):
        existing = [
            {"name": "A", "type": "string"},
            {"name": "B", "type": "integer"},
        ]
        discovered = [
            {"name": "A", "type": "string"},
            {"name": "B", "type": "number"},
            {"name": "C", "type": "string"},
        ]
        diffs = OracleDiffEngine._diff_fields(existing, discovered)
        assert len(diffs) == 2  # B modified + C added

    def test_empty_existing(self):
        diffs = OracleDiffEngine._diff_fields(
            [], [{"name": "NewField", "type": "string"}]
        )
        assert len(diffs) == 1
        assert diffs[0].change_type == "added"

    def test_empty_discovered(self):
        diffs = OracleDiffEngine._diff_fields(
            [{"name": "OldField", "type": "string"}], []
        )
        assert len(diffs) == 1
        assert diffs[0].change_type == "removed"


class TestBuildDiffSummary:
    """Test diff summary generation."""

    def test_summary_with_changes(self):
        diffs = [
            FieldDiff("A", "added"),
            FieldDiff("B", "removed", is_breaking=True),
            FieldDiff("C", "modified"),
        ]
        summary = OracleDiffEngine._build_diff_summary(diffs)
        assert "+1" in summary
        assert "-1" in summary
        assert "~1" in summary
        assert "breaking" in summary

    def test_empty_summary(self):
        summary = OracleDiffEngine._build_diff_summary([])
        assert summary == "No changes"


class TestExtractResourceFromUrl:
    """Test URL resource name extraction."""

    def test_simple_url(self):
        result = OracleDiffEngine._extract_resource_from_url(
            "{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices"
        )
        assert result == "invoices"

    def test_child_url(self):
        result = OracleDiffEngine._extract_resource_from_url(
            "{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines"
        )
        assert result == "lines"

    def test_empty_url(self):
        assert OracleDiffEngine._extract_resource_from_url("") is None
        assert OracleDiffEngine._extract_resource_from_url(None) is None
