"""
DFSecure — Railguard Service Tests (7.14)
Tests for policy evaluation logic using mock DB.
"""
from unittest.mock import MagicMock, PropertyMock, patch
from datetime import datetime, timezone

from src.services.railguard_service import RailguardService, DEFAULT_POLICIES


class TestRailguardDefaults:
    def test_default_policies_count(self):
        assert len(DEFAULT_POLICIES) == 9

    def test_all_have_required_fields(self):
        for dp in DEFAULT_POLICIES:
            assert "operation_type" in dp
            assert "policy" in dp
            assert "risk_level" in dp

    def test_known_risk_levels(self):
        valid_levels = {"LOW", "MEDIUM", "HIGH"}
        for dp in DEFAULT_POLICIES:
            assert dp["risk_level"] in valid_levels

    def test_get_defaults(self, mock_db):
        svc = RailguardService(mock_db)
        defaults = svc.get_defaults()
        assert defaults == DEFAULT_POLICIES


class TestRailguardEvaluation:
    def test_blocked_returns_blocked(self, mock_db):
        policy = MagicMock()
        policy.policy = "BLOCKED"
        policy.id = "p1"
        mock_db.query.return_value.filter_by.return_value.first.return_value = policy

        svc = RailguardService(mock_db)
        result = svc.evaluate(
            connection_id="c1",
            operation_type="ASSIGN_ROLE",
            requester_id="u1",
        )
        assert result["action"] == "BLOCKED"
        assert result["approval_request"] is None

    def test_auto_approve_creates_request(self, mock_db):
        policy = MagicMock()
        policy.policy = "AUTO_APPROVE"
        policy.id = "p1"
        policy.max_auto_approve_count = None
        mock_db.query.return_value.filter_by.return_value.first.return_value = policy

        svc = RailguardService(mock_db)
        result = svc.evaluate(
            connection_id="c1",
            operation_type="SUBMIT_ESS_JOB",
            requester_id="u1",
        )
        assert result["action"] == "AUTO_APPROVE"
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()

    def test_require_approval_creates_pending(self, mock_db):
        policy = MagicMock()
        policy.policy = "REQUIRE_APPROVAL"
        policy.id = "p1"
        policy.approver_user_ids = ["admin1"]
        mock_db.query.return_value.filter_by.return_value.first.return_value = policy

        svc = RailguardService(mock_db)
        result = svc.evaluate(
            connection_id="c1",
            operation_type="ASSIGN_ROLE",
            requester_id="u1",
            justification="Need for AP tasks",
        )
        assert result["action"] == "PENDING_APPROVAL"
        mock_db.add.assert_called_once()

    def test_no_policy_defaults_to_require_approval(self, mock_db):
        mock_db.query.return_value.filter_by.return_value.first.return_value = None

        svc = RailguardService(mock_db)
        result = svc.evaluate(
            connection_id="c1",
            operation_type="ASSIGN_ROLE",
            requester_id="u1",
        )
        assert result["action"] == "PENDING_APPROVAL"


class TestRailguardAutoApproveRateLimit:
    def test_rate_limit_triggers_approval(self, mock_db):
        policy = MagicMock()
        policy.policy = "AUTO_APPROVE"
        policy.id = "p1"
        policy.max_auto_approve_count = 5
        policy.approver_user_ids = None
        mock_db.query.return_value.filter_by.return_value.first.return_value = policy

        # Simulate count >= max
        mock_db.query.return_value.filter.return_value.filter.return_value.filter.return_value.filter.return_value.scalar.return_value = 5

        svc = RailguardService(mock_db)
        result = svc.evaluate(
            connection_id="c1",
            operation_type="SUBMIT_ESS_JOB",
            requester_id="u1",
        )
        # Should fall through to PENDING_APPROVAL
        assert result["action"] == "PENDING_APPROVAL"
