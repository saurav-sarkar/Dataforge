"""
Tests for NotificationService

Unit tests for the notification service layer.
Uses mock DB sessions to isolate service logic from PostgreSQL-specific
JSONB operators (contains) that don't work with SQLite.
"""
import pytest
from unittest.mock import MagicMock, patch, call
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import HTTPException

from services.notification_service import NotificationService
from schemas.notification import (
    NotificationCreate,
    NotificationTypeEnum,
    NotificationSeverityEnum,
    NotificationPriority,
    MarkReadResponse,
    UnreadCountResponse,
    NotificationListResponse,
)
from src.models.notification import Notification


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_db():
    """Create a mock database session."""
    return MagicMock()


@pytest.fixture
def service(mock_db):
    """Create a NotificationService with a mock DB session."""
    return NotificationService(mock_db)


@pytest.fixture
def sample_notification_data():
    """Sample NotificationCreate payload."""
    return NotificationCreate(
        notification_type=NotificationTypeEnum.IN_APP,
        severity=NotificationSeverityEnum.INFO,
        event_type="PROJECT_CREATED",
        recipients=[{"username": "admin", "role": "super_user"}],
        title="New project created",
        subject="Project PROJ-001 created",
        message='Project "PROJ-001" has been created by admin.',
        priority=NotificationPriority.NORMAL,
        icon="folder-plus",
        action_url="/projects/123",
        project_id=uuid4(),
        created_by="admin",
    )


@pytest.fixture
def mock_notification():
    """Create a mock Notification ORM instance (unread)."""
    notif = MagicMock(spec=Notification)
    notif.id = str(uuid4())
    notif.notification_type = "in_app"
    notif.severity = "info"
    notif.event_type = "PROJECT_CREATED"
    notif.recipients = [{"username": "admin"}]
    notif.title = "Test notification"
    notif.subject = None
    notif.message = "Test message"
    notif.priority = "normal"
    notif.icon = "info"
    notif.action_url = None
    notif.is_read = False
    notif.read_at = None
    notif.read_by = None
    notif.status = "SENT"
    notif.project_id = None
    notif.wave_id = None
    notif.load_job_id = None
    notif.reconciliation_id = None
    notif.sign_off_id = None
    notif.decision_id = None
    notif.created_at = datetime.now(timezone.utc)
    notif.created_by = "system"
    return notif


@pytest.fixture
def mock_notification_read():
    """Create a mock Notification ORM instance (already read)."""
    notif = MagicMock(spec=Notification)
    notif.id = str(uuid4())
    notif.notification_type = "in_app"
    notif.severity = "success"
    notif.event_type = "FILE_UPLOADED"
    notif.recipients = [{"username": "admin"}]
    notif.title = "File uploaded"
    notif.message = "Test file uploaded"
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    notif.read_by = "admin"
    notif.status = "SENT"
    notif.priority = "normal"
    notif.icon = "upload"
    notif.action_url = None
    notif.subject = None
    notif.project_id = None
    notif.wave_id = None
    notif.load_job_id = None
    notif.reconciliation_id = None
    notif.sign_off_id = None
    notif.decision_id = None
    notif.created_at = datetime.now(timezone.utc)
    notif.created_by = "system"
    return notif


# ============================================================================
# CREATE Tests
# ============================================================================

class TestCreateNotification:
    """Tests for NotificationService.create_notification"""

    def test_create_notification(self, service, mock_db, sample_notification_data):
        """Verify notification is created with correct attributes."""
        result = service.create_notification(sample_notification_data)

        # Session methods called
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

        # Inspect the Notification object passed to db.add()
        created = mock_db.add.call_args[0][0]
        assert isinstance(created, Notification)
        assert created.notification_type == "in_app"
        assert created.severity == "info"
        assert created.event_type == "PROJECT_CREATED"
        assert created.message == 'Project "PROJ-001" has been created by admin.'
        assert created.title == "New project created"
        assert created.priority == "normal"
        assert created.icon == "folder-plus"
        assert created.action_url == "/projects/123"
        assert created.is_read is False
        assert created.status == "SENT"
        assert created.sent_at is not None
        assert created.created_by == "admin"
        assert created.recipients == [{"username": "admin", "role": "super_user"}]

    def test_create_notification_with_enum_values(self, service, mock_db):
        """Verify enum values are extracted correctly."""
        data = NotificationCreate(
            notification_type=NotificationTypeEnum.EMAIL,
            severity=NotificationSeverityEnum.ERROR,
            event_type="LOAD_FAILED",
            recipients=[{"role": "project_admin"}],
            message="Load failed",
            priority=NotificationPriority.URGENT,
        )

        service.create_notification(data)

        created = mock_db.add.call_args[0][0]
        assert created.notification_type == "email"
        assert created.severity == "error"
        assert created.priority == "urgent"

    def test_create_notification_with_optional_fks(self, service, mock_db):
        """Verify optional FK fields are stored as strings."""
        project_id = uuid4()
        wave_id = uuid4()
        data = NotificationCreate(
            event_type="BATCH_CREATED",
            recipients=[{"username": "user1"}],
            message="Batch created",
            project_id=project_id,
            wave_id=wave_id,
        )

        service.create_notification(data)

        created = mock_db.add.call_args[0][0]
        assert created.project_id == str(project_id)
        assert created.wave_id == str(wave_id)
        assert created.load_job_id is None

    def test_create_notification_defaults(self, service, mock_db):
        """Verify defaults are applied for optional fields."""
        data = NotificationCreate(
            event_type="SYSTEM_ALERT",
            recipients=[{"role": "all"}],
            message="System alert",
        )

        service.create_notification(data)

        created = mock_db.add.call_args[0][0]
        assert created.notification_type == "in_app"
        assert created.severity == "info"
        assert created.priority == "normal"
        assert created.icon == "info"
        assert created.created_by == "system"


# ============================================================================
# READ Tests
# ============================================================================

class TestGetUserNotifications:
    """Tests for NotificationService.get_user_notifications"""

    def test_get_user_notifications_returns_list_response(
        self, service, mock_notification
    ):
        """Verify the response structure."""
        # Setup: mock _user_query to return a chainable query
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_notification]

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_user_notifications(username="admin")

        assert isinstance(result, NotificationListResponse)
        assert result.total == 1
        assert result.skip == 0
        assert result.limit == 20
        assert len(result.items) == 1
        assert result.items[0].event_type == "PROJECT_CREATED"

    def test_get_user_notifications_unread_only(self, service, mock_notification):
        """Verify unread_only filter is applied."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_notification]

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_user_notifications(
                username="admin", unread_only=True
            )

        # filter() should be called with unread condition
        assert mock_query.filter.called
        assert result.total == 1

    def test_get_user_notifications_with_severity_filter(self, service):
        """Verify severity filter is applied."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 0
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_user_notifications(
                username="admin", severity="error"
            )

        assert result.total == 0
        assert result.items == []

    def test_get_user_notifications_pagination(self, service):
        """Verify pagination params are forwarded."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 50
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_user_notifications(
                username="admin", skip=20, limit=10
            )

        mock_query.offset.assert_called_with(20)
        mock_query.limit.assert_called_with(10)
        assert result.skip == 20
        assert result.limit == 10

    def test_get_user_notifications_empty(self, service):
        """Verify empty result set."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 0
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_user_notifications(username="nobody")

        assert result.total == 0
        assert result.unread_count == 0
        assert result.items == []


class TestGetUnreadCount:
    """Tests for NotificationService.get_unread_count"""

    def test_get_unread_count(self, service):
        """Verify unread count is returned correctly."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 5

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_unread_count(username="admin")

        assert isinstance(result, UnreadCountResponse)
        assert result.unread_count == 5

    def test_get_unread_count_zero(self, service):
        """Verify zero count when all notifications are read."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 0

        with patch.object(service, '_user_query', return_value=mock_query):
            result = service.get_unread_count(username="admin")

        assert result.unread_count == 0


# ============================================================================
# MARK AS READ Tests
# ============================================================================

class TestMarkAsRead:
    """Tests for NotificationService.mark_as_read"""

    def test_mark_as_read(self, service, mock_db, mock_notification):
        """Verify a single notification is marked as read."""
        notif_id = mock_notification.id

        with patch.object(
            service, 'get_notification_by_id', return_value=mock_notification
        ):
            result = service.mark_as_read(
                notification_id=notif_id, username="admin"
            )

        assert isinstance(result, MarkReadResponse)
        assert result.success is True
        assert result.marked_count == 1
        assert mock_notification.is_read is True
        assert mock_notification.read_by == "admin"
        assert mock_notification.read_at is not None
        mock_db.commit.assert_called_once()

    def test_mark_as_read_already_read(
        self, service, mock_db, mock_notification_read
    ):
        """Verify already-read notification returns marked_count=0."""
        notif_id = mock_notification_read.id

        with patch.object(
            service, 'get_notification_by_id', return_value=mock_notification_read
        ):
            result = service.mark_as_read(
                notification_id=notif_id, username="admin"
            )

        assert result.success is True
        assert result.marked_count == 0
        # Should NOT commit since nothing changed
        mock_db.commit.assert_not_called()

    def test_mark_as_read_not_found(self, service):
        """Verify HTTPException 404 when notification doesn't exist."""
        fake_id = str(uuid4())

        with patch.object(
            service, 'get_notification_by_id', return_value=None
        ):
            with pytest.raises(HTTPException) as exc_info:
                service.mark_as_read(notification_id=fake_id, username="admin")

        assert exc_info.value.status_code == 404
        assert fake_id in exc_info.value.detail


class TestMarkAllAsRead:
    """Tests for NotificationService.mark_all_as_read"""

    def test_mark_all_as_read(self, service, mock_db):
        """Verify bulk mark-as-read updates correct count."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.update.return_value = 3  # 3 notifications updated

        mock_db.query.return_value = mock_query

        result = service.mark_all_as_read(username="admin")

        assert isinstance(result, MarkReadResponse)
        assert result.success is True
        assert result.marked_count == 3
        mock_db.commit.assert_called_once()

    def test_mark_all_as_read_none_unread(self, service, mock_db):
        """Verify zero count when no unread notifications exist."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.update.return_value = 0

        mock_db.query.return_value = mock_query

        result = service.mark_all_as_read(username="admin")

        assert result.success is True
        assert result.marked_count == 0


# ============================================================================
# NOT FOUND Tests
# ============================================================================

class TestNotificationNotFound:
    """Tests for 404 handling across service methods."""

    def test_get_notification_by_id_not_found(self, service, mock_db):
        """Verify get_notification_by_id returns None for missing ID."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.first.return_value = None
        mock_db.query.return_value = mock_query

        result = service.get_notification_by_id(str(uuid4()))
        assert result is None

    def test_delete_notification_not_found(self, service):
        """Verify delete raises 404 for missing notification."""
        with patch.object(
            service, 'get_notification_by_id', return_value=None
        ):
            with pytest.raises(HTTPException) as exc_info:
                service.delete_notification(
                    notification_id=str(uuid4()), username="admin"
                )

        assert exc_info.value.status_code == 404


# ============================================================================
# ACCESS CONTROL Tests
# ============================================================================

class TestUserAccessControl:
    """Tests verifying user-scoped notification access."""

    def test_user_query_filters_by_username(self, service):
        """Verify _recipient_conditions targets the correct username."""
        conditions = service._recipient_conditions("alice")
        # At minimum: username match + role "all" broadcast; superusers get a 3rd
        assert len(conditions) >= 2

    def test_user_cant_read_others_notifications(self, service):
        """
        Verify that get_user_notifications scopes results to the requesting user.
        User 'bob' should not see notifications targeted at 'alice'.
        """
        mock_query_alice = MagicMock()
        mock_query_alice.filter.return_value = mock_query_alice
        mock_query_alice.count.return_value = 0
        mock_query_alice.order_by.return_value = mock_query_alice
        mock_query_alice.offset.return_value = mock_query_alice
        mock_query_alice.limit.return_value = mock_query_alice
        mock_query_alice.all.return_value = []

        # When 'bob' queries, _user_query is called with 'bob' (not 'alice').
        # Called twice: once for filtered results, once for unread count.
        with patch.object(
            service, '_user_query', return_value=mock_query_alice
        ) as mock_uq:
            service.get_user_notifications(username="bob")
            assert mock_uq.call_count == 2
            for c in mock_uq.call_args_list:
                assert c == call("bob")

    def test_user_query_excludes_deleted(self, service, mock_db):
        """Verify _user_query excludes soft-deleted notifications."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_db.query.return_value = mock_query

        service._user_query("admin")

        # _user_query queries Notification; _recipient_conditions may also
        # query User for superuser check — verify Notification was queried
        mock_db.query.assert_any_call(Notification)
        assert mock_query.filter.called


# ============================================================================
# DELETE Tests
# ============================================================================

class TestDeleteNotification:
    """Tests for NotificationService.delete_notification"""

    def test_delete_notification_soft_delete(
        self, service, mock_db, mock_notification
    ):
        """Verify soft-delete sets status to DELETED."""
        notif_id = mock_notification.id

        with patch.object(
            service, 'get_notification_by_id', return_value=mock_notification
        ):
            result = service.delete_notification(
                notification_id=notif_id, username="admin"
            )

        assert result is True
        assert mock_notification.status == "DELETED"
        mock_db.commit.assert_called_once()


# ============================================================================
# BULK CREATE Tests
# ============================================================================

class TestBulkCreateNotifications:
    """Tests for NotificationService.create_bulk_notifications"""

    def test_create_bulk_notifications(self, service, mock_db):
        """Verify one notification is created per user."""
        data = NotificationCreate(
            event_type="SIGN_OFF_REQUESTED",
            recipients=[{"role": "approver"}],
            message="Sign-off requested",
        )

        result = service.create_bulk_notifications(
            user_ids=["alice", "bob", "charlie"],
            data=data,
        )

        # db.add() called 3 times (once per user)
        assert mock_db.add.call_count == 3
        mock_db.commit.assert_called_once()

        # Each notification has a single-user recipient
        for i, call_args in enumerate(mock_db.add.call_args_list):
            notif = call_args[0][0]
            assert isinstance(notif, Notification)
            assert len(notif.recipients) == 1
            assert "username" in notif.recipients[0]


# ============================================================================
# CONVENIENCE METHOD Tests
# ============================================================================

class TestConvenienceMethods:
    """Tests for domain-specific notification creators."""

    def test_notify_project_created(self, service, mock_db):
        """Verify project created notification."""
        project_id = uuid4()

        result = service.notify_project_created(
            project_id=project_id,
            project_code="PROJ-001",
            triggered_by="admin",
        )

        created = mock_db.add.call_args[0][0]
        assert created.event_type == "PROJECT_CREATED"
        assert created.severity == "info"
        assert "PROJ-001" in created.message

    def test_notify_file_processing_failed(self, service, mock_db):
        """Verify file processing failed notification has error severity."""
        project_id = uuid4()

        result = service.notify_file_processing_failed(
            project_id=project_id,
            file_id=str(uuid4()),
            filename="test.xlsx",
            error_message="Invalid format",
            triggered_by="system",
        )

        created = mock_db.add.call_args[0][0]
        assert created.event_type == "FILE_PROCESSING_FAILED"
        assert created.severity == "error"
        assert created.priority == "high"

    def test_safe_create_swallows_exceptions(self, service, mock_db):
        """Verify _safe_create returns None on error without raising."""
        mock_db.add.side_effect = Exception("DB error")

        result = service._safe_create(
            severity="info",
            event_type="SYSTEM_ALERT",
            title="Test",
            message="Test",
            recipients=[{"role": "all"}],
            priority="normal",
            icon="info",
            created_by="system",
        )

        assert result is None
