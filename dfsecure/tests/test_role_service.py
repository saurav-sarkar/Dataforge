"""
DFSecure — Role Service Integration Tests (7.15)
"""
from unittest.mock import MagicMock

from src.services.role_service import RoleService


class TestRoleServiceList:
    def test_list_all(self, mock_db):
        mock_db.query.return_value.count.return_value = 23
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = RoleService(mock_db)
        items, total = svc.list()
        assert total == 23

    def test_list_with_module_filter(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 5
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = RoleService(mock_db)
        items, total = svc.list(module="AP")
        assert total == 5

    def test_list_with_search(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 2
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = RoleService(mock_db)
        items, total = svc.list(search="invoice")
        assert total == 2


class TestRoleServiceGet:
    def test_get_existing(self, mock_db):
        role = MagicMock()
        role.id = "r1"
        mock_db.query.return_value.filter.return_value.first.return_value = role

        svc = RoleService(mock_db)
        result = svc.get("r1")
        assert result is not None

    def test_get_nonexistent(self, mock_db):
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = RoleService(mock_db)
        result = svc.get("bad-id")
        assert result is None

    def test_get_by_code(self, mock_db):
        role = MagicMock()
        role.role_code = "ORA_AP_MANAGER"
        mock_db.query.return_value.filter.return_value.first.return_value = role

        svc = RoleService(mock_db)
        result = svc.get_by_code("ORA_AP_MANAGER")
        assert result is not None


class TestRoleServiceSeed:
    def test_seed_creates_new_roles(self, mock_db):
        # No existing roles found
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = RoleService(mock_db)
        roles_data = [
            {"role_code": "AP_MANAGER", "role_name": "AP Manager", "module": "AP"},
            {"role_code": "GL_ACCOUNTANT", "role_name": "GL Accountant", "module": "GL"},
        ]
        stats = svc.seed_from_data(roles_data)
        assert stats["created"] == 2
        assert stats["updated"] == 0
        assert stats["total"] == 2
        assert mock_db.add.call_count == 2

    def test_seed_updates_existing(self, mock_db):
        existing = MagicMock()
        existing.role_code = "AP_MANAGER"
        mock_db.query.return_value.filter.return_value.first.return_value = existing

        svc = RoleService(mock_db)
        stats = svc.seed_from_data([
            {"role_code": "AP_MANAGER", "role_name": "AP Manager Updated"},
        ])
        assert stats["created"] == 0
        assert stats["updated"] == 1
        assert existing.is_seeded is True

    def test_seed_skips_empty_role_code(self, mock_db):
        svc = RoleService(mock_db)
        stats = svc.seed_from_data([{"role_code": "", "role_name": "Empty"}])
        assert stats["created"] == 0
        assert stats["updated"] == 0
