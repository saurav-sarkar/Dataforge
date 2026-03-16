"""
Integration Tests for Notification API Endpoints

Uses FastAPI TestClient with dependency overrides to test the
notification router without a real database connection.
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from fastapi import FastAPI

from api.v1.endpoints.notifications import router
from api.dependencies import get_db
from schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
    MarkReadResponse,
)


# ============================================================================
# App & Client Fixtures
# ============================================================================

@pytest.fixture
def mock_db():
    """Mock database session."""
    return MagicMock()


@pytest.fixture
def app(mock_db):
    """Create a minimal FastAPI app with the notification router."""
    test_app = FastAPI()
    test_app.include_router(router, prefix="/api/v1")

    # Override the DB dependency
    test_app.dependency_overrides[get_db] = lambda: mock_db

    yield test_app

    test_app.dependency_overrides.clear()


@pytest.fixture
def client(app):
    """Create a TestClient for the test app."""
    return TestClient(app)


# ============================================================================
# Shared Test Data
# ============================================================================

SAMPLE_NOTIFICATION_ID = str(uuid4())
SAMPLE_PROJECT_ID = str(uuid4())
NOW = datetime.now(timezone.utc)

SAMPLE_NOTIFICATION_RESPONSE = {
    "id": SAMPLE_NOTIFICATION_ID,
    "notification_type": "in_app",
    "severity": "info",
    "event_type": "PROJECT_CREATED",
    "title": "New project created",
    "subject": None,
    "message": "Project PROJ-001 has been created.",
    "priority": "normal",
    "icon": "folder-plus",
    "action_url": f"/projects/{SAMPLE_PROJECT_ID}",
    "is_read": False,
    "read_at": None,
    "read_by": None,
    "status": "SENT",
    "project_id": SAMPLE_PROJECT_ID,
    "wave_id": None,
    "load_job_id": None,
    "reconciliation_id": None,
    "sign_off_id": None,
    "decision_id": None,
    "created_at": NOW.isoformat(),
    "created_by": "admin",
}


# ============================================================================
# GET /notifications/ — List notifications
# ============================================================================

class TestListNotificationsEndpoint:
    """Tests for GET /api/v1/notifications/"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_list_notifications_endpoint(self, MockService, client):
        """Verify list endpoint returns paginated notifications."""
        mock_service = MockService.return_value
        mock_service.get_user_notifications.return_value = NotificationListResponse(
            items=[NotificationResponse(**SAMPLE_NOTIFICATION_RESPONSE)],
            total=1,
            unread_count=1,
            skip=0,
            limit=20,
        )

        response = client.get(
            "/api/v1/notifications/",
            params={"username": "admin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["unread_count"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["event_type"] == "PROJECT_CREATED"
        assert data["skip"] == 0
        assert data["limit"] == 20

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_list_notifications_with_filters(self, MockService, client):
        """Verify query params are forwarded to the service."""
        mock_service = MockService.return_value
        mock_service.get_user_notifications.return_value = NotificationListResponse(
            items=[], total=0, unread_count=0, skip=0, limit=10,
        )

        response = client.get(
            "/api/v1/notifications/",
            params={
                "username": "admin",
                "unread_only": True,
                "severity": "error",
                "priority": "high",
                "skip": 0,
                "limit": 10,
            },
        )

        assert response.status_code == 200
        mock_service.get_user_notifications.assert_called_once_with(
            username="admin",
            unread_only=True,
            severity="error",
            priority="high",
            event_type=None,
            project_id=None,
            skip=0,
            limit=10,
        )

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_list_notifications_empty(self, MockService, client):
        """Verify empty list response."""
        mock_service = MockService.return_value
        mock_service.get_user_notifications.return_value = NotificationListResponse(
            items=[], total=0, unread_count=0, skip=0, limit=20,
        )

        response = client.get(
            "/api/v1/notifications/",
            params={"username": "admin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_list_notifications_missing_username(self, client):
        """Verify 422 when required username param is missing."""
        response = client.get("/api/v1/notifications/")
        assert response.status_code == 422


# ============================================================================
# GET /notifications/unread-count — Unread count
# ============================================================================

class TestUnreadCountEndpoint:
    """Tests for GET /api/v1/notifications/unread-count"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_unread_count_endpoint(self, MockService, client):
        """Verify unread count response."""
        mock_service = MockService.return_value
        mock_service.get_unread_count.return_value = UnreadCountResponse(
            unread_count=7,
        )

        response = client.get(
            "/api/v1/notifications/unread-count",
            params={"username": "admin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["unread_count"] == 7

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_unread_count_zero(self, MockService, client):
        """Verify zero count when all read."""
        mock_service = MockService.return_value
        mock_service.get_unread_count.return_value = UnreadCountResponse(
            unread_count=0,
        )

        response = client.get(
            "/api/v1/notifications/unread-count",
            params={"username": "admin"},
        )

        assert response.status_code == 200
        assert response.json()["unread_count"] == 0

    def test_unread_count_missing_username(self, client):
        """Verify 422 when required username param is missing."""
        response = client.get("/api/v1/notifications/unread-count")
        assert response.status_code == 422


# ============================================================================
# PUT /notifications/{id}/read — Mark single as read
# ============================================================================

class TestMarkReadEndpoint:
    """Tests for PUT /api/v1/notifications/{id}/read"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_mark_read_endpoint(self, MockService, client):
        """Verify mark-as-read returns success."""
        mock_service = MockService.return_value
        mock_service.mark_as_read.return_value = MarkReadResponse(
            success=True, marked_count=1,
        )

        response = client.put(
            f"/api/v1/notifications/{SAMPLE_NOTIFICATION_ID}/read",
            json={"username": "admin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["marked_count"] == 1

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_mark_read_already_read(self, MockService, client):
        """Verify already-read notification returns marked_count=0."""
        mock_service = MockService.return_value
        mock_service.mark_as_read.return_value = MarkReadResponse(
            success=True, marked_count=0,
        )

        response = client.put(
            f"/api/v1/notifications/{SAMPLE_NOTIFICATION_ID}/read",
            json={"username": "admin"},
        )

        assert response.status_code == 200
        assert response.json()["marked_count"] == 0

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_mark_read_not_found(self, MockService, client):
        """Verify 404 when notification doesn't exist."""
        from fastapi import HTTPException

        mock_service = MockService.return_value
        mock_service.mark_as_read.side_effect = HTTPException(
            status_code=404, detail="Notification not found",
        )

        fake_id = str(uuid4())
        response = client.put(
            f"/api/v1/notifications/{fake_id}/read",
            json={"username": "admin"},
        )

        assert response.status_code == 404


# ============================================================================
# PUT /notifications/read-all — Mark all as read
# ============================================================================

class TestMarkAllReadEndpoint:
    """Tests for PUT /api/v1/notifications/read-all"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_mark_all_read_endpoint(self, MockService, client):
        """Verify mark-all-as-read returns correct count."""
        mock_service = MockService.return_value
        mock_service.mark_all_as_read.return_value = MarkReadResponse(
            success=True, marked_count=5,
        )

        response = client.put(
            "/api/v1/notifications/read-all",
            json={"username": "admin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["marked_count"] == 5

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_mark_all_read_none_unread(self, MockService, client):
        """Verify zero count when nothing to mark."""
        mock_service = MockService.return_value
        mock_service.mark_all_as_read.return_value = MarkReadResponse(
            success=True, marked_count=0,
        )

        response = client.put(
            "/api/v1/notifications/read-all",
            json={"username": "admin"},
        )

        assert response.status_code == 200
        assert response.json()["marked_count"] == 0

    def test_mark_all_read_missing_body(self, client):
        """Verify 422 when request body is missing."""
        response = client.put("/api/v1/notifications/read-all")
        assert response.status_code == 422


# ============================================================================
# POST /notifications/ — Create notification
# ============================================================================

class TestCreateNotificationEndpoint:
    """Tests for POST /api/v1/notifications/"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_create_notification_endpoint(self, MockService, client):
        """Verify notification creation via API."""
        mock_notif = MagicMock()
        mock_notif.id = SAMPLE_NOTIFICATION_ID
        mock_notif.notification_type = "in_app"
        mock_notif.severity = "info"
        mock_notif.event_type = "PROJECT_CREATED"
        mock_notif.title = "New project created"
        mock_notif.subject = None
        mock_notif.message = "Project PROJ-001 has been created."
        mock_notif.priority = "normal"
        mock_notif.icon = "folder-plus"
        mock_notif.action_url = f"/projects/{SAMPLE_PROJECT_ID}"
        mock_notif.is_read = False
        mock_notif.read_at = None
        mock_notif.read_by = None
        mock_notif.status = "SENT"
        mock_notif.project_id = SAMPLE_PROJECT_ID
        mock_notif.wave_id = None
        mock_notif.load_job_id = None
        mock_notif.reconciliation_id = None
        mock_notif.sign_off_id = None
        mock_notif.decision_id = None
        mock_notif.created_at = NOW
        mock_notif.created_by = "admin"

        mock_service = MockService.return_value
        mock_service.create_notification.return_value = mock_notif

        response = client.post(
            "/api/v1/notifications/",
            json={
                "event_type": "PROJECT_CREATED",
                "recipients": [{"username": "admin"}],
                "message": "Project PROJ-001 has been created.",
                "title": "New project created",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["event_type"] == "PROJECT_CREATED"
        assert data["is_read"] is False


# ============================================================================
# DELETE /notifications/{id} — Soft delete
# ============================================================================

class TestDeleteNotificationEndpoint:
    """Tests for DELETE /api/v1/notifications/{id}"""

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_delete_notification_endpoint(self, MockService, client):
        """Verify soft-delete returns 204."""
        mock_service = MockService.return_value
        mock_service.delete_notification.return_value = True

        response = client.delete(
            f"/api/v1/notifications/{SAMPLE_NOTIFICATION_ID}",
            params={"username": "admin"},
        )

        assert response.status_code == 204

    @patch("api.v1.endpoints.notifications.NotificationService")
    def test_delete_notification_not_found(self, MockService, client):
        """Verify 404 when notification doesn't exist."""
        from fastapi import HTTPException

        mock_service = MockService.return_value
        mock_service.delete_notification.side_effect = HTTPException(
            status_code=404, detail="Notification not found",
        )

        fake_id = str(uuid4())
        response = client.delete(
            f"/api/v1/notifications/{fake_id}",
            params={"username": "admin"},
        )

        assert response.status_code == 404


# ============================================================================
# UNAUTHORIZED ACCESS Tests
# ============================================================================

class TestUnauthorizedAccess:
    """Tests verifying required parameters are enforced."""

    def test_list_without_username_returns_422(self, client):
        """GET /notifications/ without username → 422."""
        response = client.get("/api/v1/notifications/")
        assert response.status_code == 422

    def test_unread_count_without_username_returns_422(self, client):
        """GET /notifications/unread-count without username → 422."""
        response = client.get("/api/v1/notifications/unread-count")
        assert response.status_code == 422

    def test_mark_read_without_body_returns_422(self, client):
        """PUT /notifications/{id}/read without body → 422."""
        response = client.put(
            f"/api/v1/notifications/{SAMPLE_NOTIFICATION_ID}/read"
        )
        assert response.status_code == 422

    def test_mark_all_read_without_body_returns_422(self, client):
        """PUT /notifications/read-all without body → 422."""
        response = client.put("/api/v1/notifications/read-all")
        assert response.status_code == 422

    def test_delete_without_username_returns_422(self, client):
        """DELETE /notifications/{id} without username → 422."""
        response = client.delete(
            f"/api/v1/notifications/{SAMPLE_NOTIFICATION_ID}"
        )
        assert response.status_code == 422
