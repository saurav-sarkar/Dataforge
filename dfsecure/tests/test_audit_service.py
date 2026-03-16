"""
DFSecure — Audit Service Integration Tests (7.15)
"""
from unittest.mock import MagicMock

from src.services.audit_service import AuditService


class TestAuditServiceLog:
    def test_log_creates_entry(self, mock_db):
        svc = AuditService(mock_db)
        svc.log(
            user_id="user-1",
            action="ASSIGN_ROLE",
            resource_type="role_assignment",
            resource_id="ra-1",
            connection_id="conn-1",
            detail={"role_code": "ORA_AP_MANAGER"},
            ip_address="10.0.0.1",
        )
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        entry = mock_db.add.call_args[0][0]
        assert entry.action == "ASSIGN_ROLE"
        assert entry.user_id == "user-1"
        assert entry.ip_address == "10.0.0.1"
        assert entry.detail == {"role_code": "ORA_AP_MANAGER"}

    def test_log_with_minimal_fields(self, mock_db):
        svc = AuditService(mock_db)
        svc.log(user_id=None, action="SYSTEM_EVENT")
        entry = mock_db.add.call_args[0][0]
        assert entry.user_id is None
        assert entry.action == "SYSTEM_EVENT"
        assert entry.resource_type is None

    def test_log_returns_entry(self, mock_db):
        svc = AuditService(mock_db)
        result = svc.log(user_id="u1", action="TEST")
        assert result is not None
        assert result.action == "TEST"


class TestAuditServiceList:
    def test_list_logs_with_filters(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 5
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = AuditService(mock_db)
        items, total = svc.list_logs(
            action="ASSIGN_ROLE",
            user_id="user-1",
            skip=0,
            limit=50,
        )
        assert total == 5
        assert items == []

    def test_get_distinct_actions(self, mock_db):
        mock_db.query.return_value.distinct.return_value.order_by.return_value.all.return_value = [
            ("ASSIGN_ROLE",),
            ("REMOVE_ROLE",),
            ("SEED_ROLES",),
        ]
        svc = AuditService(mock_db)
        actions = svc.get_distinct_actions()
        assert actions == ["ASSIGN_ROLE", "REMOVE_ROLE", "SEED_ROLES"]
