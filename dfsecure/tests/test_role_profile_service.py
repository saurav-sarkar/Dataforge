"""
DFSecure — Role Profile Service Integration Tests (7.15)
"""
from unittest.mock import MagicMock, patch

import pytest

from src.services.role_profile_service import RoleProfileService


class TestRoleProfileList:
    def test_list_all(self, mock_db):
        mock_db.query.return_value.count.return_value = 13
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = RoleProfileService(mock_db)
        items, total = svc.list()
        assert total == 13

    def test_list_with_module_filter(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 3
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = RoleProfileService(mock_db)
        items, total = svc.list(module="AP")
        assert total == 3


class TestRoleProfileGet:
    def test_get_existing(self, mock_db):
        profile = MagicMock()
        profile.id = "p1"
        mock_db.query.return_value.filter.return_value.first.return_value = profile

        svc = RoleProfileService(mock_db)
        result = svc.get_by_id("p1")
        assert result is not None

    def test_get_nonexistent_raises_404(self, mock_db):
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = RoleProfileService(mock_db)
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc:
            svc.get_by_id("bad-id")
        assert exc.value.status_code == 404


class TestRoleProfileCreate:
    def test_create_profile(self, mock_db):
        svc = RoleProfileService(mock_db)
        data = {
            "name": "AP Specialist",
            "module": "AP",
            "description": "Standard AP specialist profile",
            "role_codes": ["ORA_AP_INVOICES_MANAGER", "ORA_AP_PAYMENTS_MANAGER"],
        }
        svc.create(data, user_id="admin")
        mock_db.add.assert_called()
        mock_db.flush.assert_called()


class TestRoleProfileSeed:
    @patch("pathlib.Path.exists", return_value=False)
    def test_seed_missing_file(self, mock_exists, mock_db):
        svc = RoleProfileService(mock_db)
        result = svc.seed()
        assert result == {"created": 0, "updated": 0}
