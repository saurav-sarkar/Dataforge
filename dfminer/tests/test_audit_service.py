"""
Tests for DFMiner Audit Service
"""
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone

from src.models.audit_log import DFMinerAuditLog
from src.services.audit_service import AuditService


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    db = MagicMock()
    db.add = MagicMock()
    db.flush = MagicMock()
    return db


@pytest.fixture
def audit_service(mock_db):
    return AuditService(mock_db)


class TestAuditLog:
    """Tests for audit log creation."""

    def test_log_basic(self, audit_service, mock_db):
        """Test creating a basic audit log entry."""
        entry = audit_service.log(
            user_id="user-123",
            action="connection.create",
            resource_type="connection",
            resource_id="conn-456",
        )

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        added = mock_db.add.call_args[0][0]
        assert isinstance(added, DFMinerAuditLog)
        assert added.user_id == "user-123"
        assert added.action == "connection.create"
        assert added.resource_type == "connection"
        assert added.resource_id == "conn-456"
        assert added.status == "success"

    def test_log_with_details(self, audit_service, mock_db):
        """Test audit log with JSONB details."""
        details = {"name": "My Connection", "pod_url": "https://example.com"}
        audit_service.log(
            user_id="user-123",
            action="connection.create",
            resource_type="connection",
            details=details,
        )

        added = mock_db.add.call_args[0][0]
        assert added.details == details

    def test_log_with_request_context(self, audit_service, mock_db):
        """Test audit log extracts IP and user agent from request."""
        mock_request = MagicMock()
        mock_request.headers = {
            "user-agent": "Mozilla/5.0",
            "x-forwarded-for": "1.2.3.4, 10.0.0.1",
        }
        mock_request.client = MagicMock(host="127.0.0.1")

        audit_service.log(
            user_id="user-123",
            action="query.execute",
            resource_type="query",
            request=mock_request,
        )

        added = mock_db.add.call_args[0][0]
        assert added.ip_address == "1.2.3.4"
        assert added.user_agent == "Mozilla/5.0"

    def test_log_with_direct_ip(self, audit_service, mock_db):
        """Test audit log falls back to client.host when no X-Forwarded-For."""
        mock_request = MagicMock()
        mock_request.headers = {"user-agent": "TestClient"}
        mock_request.client = MagicMock(host="192.168.1.100")

        audit_service.log(
            user_id="user-123",
            action="query.execute",
            resource_type="query",
            request=mock_request,
        )

        added = mock_db.add.call_args[0][0]
        assert added.ip_address == "192.168.1.100"

    def test_log_failed_action(self, audit_service, mock_db):
        """Test audit log for a failed action."""
        audit_service.log(
            user_id="user-123",
            action="connection.test",
            resource_type="connection",
            status="failed",
            error_message="Invalid credentials",
        )

        added = mock_db.add.call_args[0][0]
        assert added.status == "failed"
        assert added.error_message == "Invalid credentials"

    def test_log_with_connection_id(self, audit_service, mock_db):
        """Test audit log with connection context."""
        audit_service.log(
            user_id="user-123",
            action="query.execute",
            resource_type="query",
            resource_id="query-789",
            connection_id="conn-456",
        )

        added = mock_db.add.call_args[0][0]
        assert added.connection_id == "conn-456"

    def test_log_no_request(self, audit_service, mock_db):
        """Test audit log without request context."""
        audit_service.log(
            user_id="user-123",
            action="connection.delete",
            resource_type="connection",
        )

        added = mock_db.add.call_args[0][0]
        assert added.ip_address is None
        assert added.user_agent is None

    def test_log_truncates_user_agent(self, audit_service, mock_db):
        """Test that very long user agent strings are truncated."""
        mock_request = MagicMock()
        mock_request.headers = {"user-agent": "A" * 1000}
        mock_request.client = MagicMock(host="127.0.0.1")

        audit_service.log(
            user_id="user-123",
            action="query.execute",
            resource_type="query",
            request=mock_request,
        )

        added = mock_db.add.call_args[0][0]
        assert len(added.user_agent) <= 500


class TestAuditLogActions:
    """Test all expected audit action types."""

    @pytest.mark.parametrize("action", [
        "connection.create",
        "connection.update",
        "connection.delete",
        "connection.test",
        "query.execute",
        "query.export",
        "bip.setup",
    ])
    def test_valid_actions(self, audit_service, mock_db, action):
        """Test that all expected action types can be logged."""
        audit_service.log(
            user_id="user-123",
            action=action,
            resource_type=action.split(".")[0],
        )

        added = mock_db.add.call_args[0][0]
        assert added.action == action

    @pytest.mark.parametrize("resource_type", [
        "connection",
        "query",
        "bip",
        "export",
    ])
    def test_valid_resource_types(self, audit_service, mock_db, resource_type):
        """Test that all expected resource types can be logged."""
        audit_service.log(
            user_id="user-123",
            action=f"{resource_type}.test",
            resource_type=resource_type,
        )

        added = mock_db.add.call_args[0][0]
        assert added.resource_type == resource_type
