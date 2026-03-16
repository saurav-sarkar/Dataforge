"""
DFSecure — Connection Service Integration Tests (7.15)
"""
from unittest.mock import MagicMock, patch

from src.services.connection_service import ConnectionService


class TestConnectionServiceList:
    def test_list_all(self, mock_db):
        mock_db.query.return_value.count.return_value = 3
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = ConnectionService(mock_db)
        items, total = svc.list()
        assert total == 3

    def test_list_with_project_filter(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 1
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = ConnectionService(mock_db)
        items, total = svc.list(project_id="proj-1")
        assert total == 1


class TestConnectionServiceGet:
    def test_get_existing(self, mock_db):
        conn = MagicMock()
        conn.id = "c1"
        mock_db.query.return_value.filter.return_value.first.return_value = conn

        svc = ConnectionService(mock_db)
        result = svc.get("c1")
        assert result is not None

    def test_get_nonexistent(self, mock_db):
        mock_db.query.return_value.filter.return_value.first.return_value = None

        svc = ConnectionService(mock_db)
        result = svc.get("bad-id")
        assert result is None


class TestConnectionServiceCreate:
    @patch("src.services.connection_service.encrypt_value", return_value="encrypted")
    def test_create(self, mock_encrypt, mock_db):
        from src.schemas.connection import ConnectionCreate
        data = ConnectionCreate(
            name="Test Connection",
            pod_url="https://oracle.example.com",
            environment="TEST",
            username="admin",
            password="secret",
            auth_type="BASIC",
        )
        svc = ConnectionService(mock_db)
        svc.create(data, user_id="user-1")
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        conn = mock_db.add.call_args[0][0]
        assert conn.name == "Test Connection"
        assert conn.auth_type == "BASIC"
