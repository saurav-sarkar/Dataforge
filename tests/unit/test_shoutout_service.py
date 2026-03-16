"""
Tests for Shoutout Service

Unit tests for shoutout CRUD, reactions, pin, leaderboard, and Teams webhook.
Uses mock DB sessions to isolate from PostgreSQL-specific queries.
"""
import pytest
from unittest.mock import MagicMock, patch, call
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import HTTPException

from services.shoutout_service import ShoutoutService


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_db():
    """Create a mock database session."""
    return MagicMock()


@pytest.fixture
def service(mock_db):
    """Create ShoutoutService with mock DB."""
    return ShoutoutService(mock_db)


@pytest.fixture
def sender_id():
    return str(uuid4())


@pytest.fixture
def recipient_id():
    return str(uuid4())


@pytest.fixture
def mock_recipient(recipient_id):
    """Mock User ORM instance for the recipient."""
    u = MagicMock()
    u.id = recipient_id
    u.username = "bob.smith"
    u.full_name = "Bob Smith"
    u.avatar_url = None
    u.is_superuser = False
    return u


@pytest.fixture
def mock_sender(sender_id):
    """Mock User ORM instance for the sender."""
    u = MagicMock()
    u.id = sender_id
    u.username = "alice.jones"
    u.full_name = "Alice Jones"
    u.avatar_url = None
    u.is_superuser = False
    return u


@pytest.fixture
def mock_shoutout(sender_id, recipient_id):
    """Mock Shoutout ORM instance."""
    s = MagicMock()
    s.id = str(uuid4())
    s.sender_id = sender_id
    s.recipient_id = recipient_id
    s.message = "Great work on the data migration!"
    s.message_mentions = None
    s.category = "teamwork"
    s.project_id = None
    s.wave_id = None
    s.visibility = "public"
    s.source = "dataforge"
    s.reaction_count = 3
    s.is_pinned = False
    s.created_at = datetime.now(timezone.utc)
    return s


@pytest.fixture
def sample_create_data(recipient_id):
    """Sample shoutout creation data."""
    return {
        "recipient_id": recipient_id,
        "message": "Awesome work on the profiling module!",
        "category": "quality",
        "project_id": None,
        "visibility": "public",
    }


# ============================================================================
# CREATE Tests
# ============================================================================

class TestCreateShoutout:
    """Tests for ShoutoutService.create_shoutout."""

    @patch("services.shoutout_service.ShoutoutService._queue_teams_crosspost")
    @patch("services.shoutout_service.ShoutoutService._parse_shoutout_mentions",
           return_value=None)
    def test_create_shoutout_success(
        self, mock_parse, mock_crosspost, service, mock_db,
        sample_create_data, sender_id, mock_recipient
    ):
        """Verify shoutout is created with correct attributes."""
        mock_db.query.return_value.get.return_value = mock_recipient

        result = service.create_shoutout(sample_create_data, sender_id)

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called()
        created = mock_db.add.call_args[0][0]
        assert created.sender_id == sender_id
        assert created.recipient_id == sample_create_data["recipient_id"]
        assert created.category == "quality"
        assert created.visibility == "public"
        assert created.source == "dataforge"

    def test_create_shoutout_recipient_not_found(
        self, service, mock_db, sample_create_data, sender_id
    ):
        """Verify 404 when recipient doesn't exist."""
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            service.create_shoutout(sample_create_data, sender_id)

        assert exc_info.value.status_code == 404
        assert "Recipient" in exc_info.value.detail

    def test_create_shoutout_self_shoutout_blocked(
        self, service, mock_db, mock_recipient
    ):
        """Verify 400 when sending shoutout to yourself."""
        user_id = str(mock_recipient.id)
        data = {
            "recipient_id": user_id,
            "message": "I'm great!",
        }
        mock_db.query.return_value.get.return_value = mock_recipient

        with pytest.raises(HTTPException) as exc_info:
            service.create_shoutout(data, user_id)

        assert exc_info.value.status_code == 400
        assert "yourself" in exc_info.value.detail


# ============================================================================
# LIST Tests
# ============================================================================

class TestListShoutouts:
    """Tests for ShoutoutService.list_shoutouts."""

    def test_list_returns_paginated_response(self, service, mock_db, mock_shoutout):
        """Verify list returns items/total/skip/limit."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = [mock_shoutout]
        mock_db.query.return_value = mock_query

        with patch.object(service, "_to_response", return_value={"id": mock_shoutout.id}):
            result = service.list_shoutouts(skip=0, limit=20)

        assert "items" in result
        assert "total" in result
        assert result["total"] == 1
        assert result["skip"] == 0
        assert result["limit"] == 20

    def test_list_empty(self, service, mock_db):
        """Verify empty list when no shoutouts exist."""
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 0
        mock_query.order_by.return_value = mock_query
        mock_query.offset.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.all.return_value = []
        mock_db.query.return_value = mock_query

        result = service.list_shoutouts()
        assert result["items"] == []
        assert result["total"] == 0


# ============================================================================
# GET SINGLE Tests
# ============================================================================

class TestGetShoutout:
    """Tests for ShoutoutService.get_shoutout."""

    def test_get_shoutout_success(self, service, mock_db, mock_shoutout):
        """Verify single shoutout is returned."""
        mock_db.query.return_value.get.return_value = mock_shoutout

        with patch.object(service, "_to_response", return_value={"id": mock_shoutout.id}):
            result = service.get_shoutout(mock_shoutout.id)

        assert result["id"] == mock_shoutout.id

    def test_get_shoutout_not_found(self, service, mock_db):
        """Verify 404 when shoutout doesn't exist."""
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            service.get_shoutout(str(uuid4()))

        assert exc_info.value.status_code == 404


# ============================================================================
# REACTION Tests
# ============================================================================

class TestReactions:
    """Tests for ShoutoutService.add_reaction toggle."""

    def test_add_reaction_new(self, service, mock_db, mock_shoutout):
        """Verify adding a reaction increments count."""
        user_id = str(uuid4())
        mock_db.query.return_value.get.return_value = mock_shoutout

        # No existing reaction
        mock_filter = MagicMock()
        mock_filter.first.return_value = None
        mock_db.query.return_value.filter.return_value = mock_filter

        result = service.add_reaction(mock_shoutout.id, user_id)

        assert result["action"] == "added"
        assert result["reaction_count"] == 4  # was 3 + 1
        mock_db.add.assert_called_once()

    def test_remove_reaction_existing(self, service, mock_db, mock_shoutout):
        """Verify removing existing reaction decrements count."""
        user_id = str(uuid4())
        mock_db.query.return_value.get.return_value = mock_shoutout

        # Existing reaction
        existing_reaction = MagicMock()
        mock_filter = MagicMock()
        mock_filter.first.return_value = existing_reaction
        mock_db.query.return_value.filter.return_value = mock_filter

        result = service.add_reaction(mock_shoutout.id, user_id)

        assert result["action"] == "removed"
        assert result["reaction_count"] == 2  # was 3 - 1
        mock_db.delete.assert_called_once_with(existing_reaction)

    def test_reaction_shoutout_not_found(self, service, mock_db):
        """Verify 404 when shoutout doesn't exist for reaction."""
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            service.add_reaction(str(uuid4()), str(uuid4()))

        assert exc_info.value.status_code == 404


# ============================================================================
# PIN Tests
# ============================================================================

class TestTogglePin:
    """Tests for ShoutoutService.toggle_pin."""

    def test_pin_by_sender(self, service, mock_db, mock_shoutout, mock_sender):
        """Verify sender can pin their own shoutout."""
        mock_db.query.return_value.get.side_effect = [mock_shoutout, mock_sender]

        result = service.toggle_pin(mock_shoutout.id, str(mock_sender.id))

        assert result["is_pinned"] is True
        assert result["shoutout_id"] == mock_shoutout.id

    def test_pin_by_superuser(self, service, mock_db, mock_shoutout):
        """Verify superuser can pin any shoutout."""
        admin = MagicMock()
        admin.id = uuid4()
        admin.is_superuser = True
        mock_db.query.return_value.get.side_effect = [mock_shoutout, admin]

        result = service.toggle_pin(mock_shoutout.id, str(admin.id))
        assert result["is_pinned"] is True

    def test_pin_by_non_sender_forbidden(self, service, mock_db, mock_shoutout):
        """Verify non-sender non-admin cannot pin."""
        other_user = MagicMock()
        other_user.id = uuid4()
        other_user.is_superuser = False
        mock_db.query.return_value.get.side_effect = [mock_shoutout, other_user]

        with pytest.raises(HTTPException) as exc_info:
            service.toggle_pin(mock_shoutout.id, str(other_user.id))

        assert exc_info.value.status_code == 403


# ============================================================================
# DELETE Tests
# ============================================================================

class TestDeleteShoutout:
    """Tests for ShoutoutService.delete_shoutout."""

    def test_delete_by_sender(self, service, mock_db, mock_shoutout, mock_sender):
        """Verify sender can delete their shoutout."""
        mock_db.query.return_value.get.side_effect = [mock_shoutout, mock_sender]

        service.delete_shoutout(mock_shoutout.id, str(mock_sender.id))
        mock_db.delete.assert_called_once_with(mock_shoutout)

    def test_delete_by_non_sender_forbidden(self, service, mock_db, mock_shoutout):
        """Verify non-sender cannot delete."""
        other_user = MagicMock()
        other_user.id = uuid4()
        other_user.is_superuser = False
        mock_db.query.return_value.get.side_effect = [mock_shoutout, other_user]

        with pytest.raises(HTTPException) as exc_info:
            service.delete_shoutout(mock_shoutout.id, str(other_user.id))

        assert exc_info.value.status_code == 403

    def test_delete_not_found(self, service, mock_db):
        """Verify 404 when shoutout doesn't exist."""
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            service.delete_shoutout(str(uuid4()), str(uuid4()))

        assert exc_info.value.status_code == 404


# ============================================================================
# TEAMS WEBHOOK Tests
# ============================================================================

class TestTeamsWebhook:
    """Tests for ShoutoutService.handle_teams_webhook."""

    def test_webhook_success(self, service, mock_db):
        """Verify Teams webhook creates shoutout from Teams user IDs."""
        sender = MagicMock()
        sender.id = uuid4()
        sender.username = "teams.sender"

        recipient = MagicMock()
        recipient.id = uuid4()
        recipient.username = "teams.recipient"

        # First filter call returns sender, second returns recipient
        mock_filter = MagicMock()
        mock_filter.first.side_effect = [sender, recipient]
        mock_db.query.return_value.filter.return_value = mock_filter

        payload = {
            "teams_user_id": "teams-sender-id",
            "recipient_teams_user_id": "teams-recipient-id",
            "message": "Great job from Teams!",
            "category": "delivery",
        }

        result = service.handle_teams_webhook(payload)
        mock_db.add.assert_called_once()
        created = mock_db.add.call_args[0][0]
        assert created.source == "teams"
        assert created.message == "Great job from Teams!"

    def test_webhook_sender_not_found(self, service, mock_db):
        """Verify 404 when Teams sender not linked."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            service.handle_teams_webhook({
                "teams_user_id": "unknown",
                "recipient_teams_user_id": "also-unknown",
                "message": "test",
            })

        assert exc_info.value.status_code == 404
        assert "Sender" in exc_info.value.detail
