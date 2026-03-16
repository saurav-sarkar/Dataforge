"""
Unit tests for Hierarchy Validation Rule Handlers
===================================================

Tests HierarchyValidationHandler from
services/rule_handlers/hierarchy_handlers.py.

Pure logic tests -- no database fixtures required.
"""

import pytest
from services.rule_handlers.hierarchy_handlers import HierarchyValidationHandler


class TestHierarchyValidationHandler:
    """Tests for HierarchyValidationHandler (RuleHandler with batch support)."""

    def setup_method(self):
        self.handler = HierarchyValidationHandler()

    # ------------------------------------------------------------------
    # Constructor / class attributes
    # ------------------------------------------------------------------

    def test_init_no_args(self):
        """Handler initialises with no arguments."""
        handler = HierarchyValidationHandler()
        assert handler.rule_code == "HIER_VALID"
        assert handler.rule_name == "Hierarchy Validation"

    def test_supports_batch(self):
        """Class-level flag advertises batch support."""
        assert self.handler.supports_batch is True

    # ------------------------------------------------------------------
    # Single-record mode  (execute)
    # ------------------------------------------------------------------

    def test_single_no_self_reference_ok(self):
        """Employee with a different manager passes single-record check."""
        record = {"employee_id": "E001", "manager_id": "E002"}
        config = {}

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "OK"
        assert "No self-reference" in result.message

    def test_single_self_reference_flagged(self):
        """Employee whose manager is themselves is flagged SELF_REFERENCE."""
        record = {"employee_id": "E001", "manager_id": "E001"}
        config = {}

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "SELF_REFERENCE"
        assert "own manager" in result.message
        assert record["hierarchy_status"] == "SELF_REFERENCE"
        assert "flagged_self_reference" in result.transformations

    def test_single_missing_employee_id(self):
        """Missing employee ID yields MISSING_ID."""
        record = {"employee_id": "", "manager_id": "E002"}
        config = {}

        result = self.handler.execute(record, config)

        assert result.success is False
        assert result.value_after == "MISSING_ID"
        assert result.confidence == 0.0

    def test_single_self_reference_check_disabled(self):
        """When check_self_reference=False the self-ref is ignored."""
        record = {"employee_id": "E001", "manager_id": "E001"}
        config = {"check_self_reference": False}

        result = self.handler.execute(record, config)

        assert result.success is True
        assert result.value_after == "OK"

    # ------------------------------------------------------------------
    # Batch mode  (execute_batch)
    # ------------------------------------------------------------------

    def test_batch_valid_hierarchy_all_ok(self):
        """A->B->C linear hierarchy: all records are OK."""
        records = [
            {"employee_id": "A", "manager_id": "B"},
            {"employee_id": "B", "manager_id": "C"},
            {"employee_id": "C", "manager_id": ""},
        ]
        config = {"flag_orphans": False}

        results = self.handler.execute_batch(records, config)

        assert len(results) == 3
        assert all(r.success is True for r in results)
        assert all(r.value_after == "OK" for r in results)

    def test_batch_circular_reference_flagged(self):
        """A->B->C->A cycle: all three records flagged circular_reference."""
        records = [
            {"employee_id": "A", "manager_id": "B"},
            {"employee_id": "B", "manager_id": "C"},
            {"employee_id": "C", "manager_id": "A"},
        ]
        config = {"check_circular": True, "flag_orphans": False}

        results = self.handler.execute_batch(records, config)

        assert len(results) == 3
        for r in results:
            assert r.success is False
            assert "circular_reference" in r.value_after

    def test_batch_orphan_manager_flagged(self):
        """Manager ID not found in the dataset is flagged orphan_manager."""
        records = [
            {"employee_id": "A", "manager_id": "UNKNOWN"},
        ]
        config = {"flag_orphans": True, "check_circular": False}

        results = self.handler.execute_batch(records, config)

        assert len(results) == 1
        assert results[0].success is False
        assert "orphan_manager" in results[0].value_after

    def test_batch_depth_exceeded(self):
        """A chain longer than max_depth is flagged depth_exceeded."""
        # Build chain: E0 -> E1 -> E2 -> E3 -> E4 (depth = 4 hops)
        records = [
            {"employee_id": f"E{i}", "manager_id": f"E{i+1}"}
            for i in range(5)
        ]
        # Add a terminal node so E4's manager exists
        records.append({"employee_id": "E5", "manager_id": ""})

        config = {
            "max_depth": 3,
            "check_circular": True,
            "flag_orphans": False,
        }

        results = self.handler.execute_batch(records, config)

        # At least the deepest record(s) should have depth_exceeded
        depth_flags = [r for r in results if "depth_exceeded" in r.value_after]
        assert len(depth_flags) > 0

    def test_batch_self_reference_in_batch(self):
        """Self-reference is detected even in batch mode."""
        records = [
            {"employee_id": "A", "manager_id": "A"},
            {"employee_id": "B", "manager_id": ""},
        ]
        config = {"check_self_reference": True, "flag_orphans": False}

        results = self.handler.execute_batch(records, config)

        assert results[0].success is False
        assert "self_reference" in results[0].value_after
        assert results[1].success is True

    def test_batch_metadata_contains_ids(self):
        """Flagged records include employee_id and manager_id in metadata."""
        records = [
            {"employee_id": "A", "manager_id": "MISSING"},
        ]
        config = {"flag_orphans": True}

        results = self.handler.execute_batch(records, config)

        assert results[0].metadata["employee_id"] == "A"
        assert results[0].metadata["manager_id"] == "MISSING"
