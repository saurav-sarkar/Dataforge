"""
Tests for Teams Service (TeamsService + TeamsNotificationService)

Unit tests for the Teams integration service layer.
Uses mock DB sessions and mocked httpx/MSAL to isolate from external APIs.
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from services.teams_service import TeamsService, GraphAPIError, GraphAPIRateLimitError
from services.teams_notification_service import TeamsNotificationService


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_db():
    """Create a mock database session."""
    return MagicMock()


@pytest.fixture
def mock_env_config():
    """Mock TeamsConfig env settings."""
    cfg = MagicMock()
    cfg.tenant_id = "test-tenant-id"
    cfg.client_id = "test-client-id"
    cfg.client_secret = "test-secret"
    cfg.bot_id = "test-bot-id"
    cfg.graph_base_url = "https://graph.microsoft.com/v1.0"
    cfg.redirect_uri = "http://localhost:3001/auth/callback"
    cfg.authority = "https://login.microsoftonline.com/test-tenant-id"
    return cfg


@pytest.fixture
def teams_service(mock_db, mock_env_config):
    """Create TeamsService with mocked dependencies."""
    with patch("services.teams_service.get_teams_config", return_value=mock_env_config):
        svc = TeamsService(mock_db)
    return svc


@pytest.fixture
def notification_service(mock_db):
    """Create TeamsNotificationService with mocked Teams dependency."""
    with patch("services.teams_notification_service.TeamsService"):
        svc = TeamsNotificationService(mock_db)
    return svc


@pytest.fixture
def mock_notification():
    """Mock Notification ORM instance."""
    n = MagicMock()
    n.id = str(uuid4())
    n.event_type = "PROJECT_CREATED"
    n.title = "New Project"
    n.message = "Project PROJ-001 was created"
    n.severity = "info"
    n.priority = "normal"
    n.project_id = str(uuid4())
    n.action_url = "/projects/123"
    n.created_by = "admin"
    return n


@pytest.fixture
def mock_user():
    """Mock User ORM instance with Teams ID."""
    u = MagicMock()
    u.id = uuid4()
    u.username = "test.user"
    u.full_name = "Test User"
    u.ms_teams_user_id = "teams-user-id-123"
    u.is_superuser = False
    return u


# ============================================================================
# GraphAPIError Tests
# ============================================================================

class TestGraphAPIError:
    """Tests for error classes."""

    def test_graph_api_error_attributes(self):
        """Verify error stores status, code, and message."""
        err = GraphAPIError(403, "AccessDenied", "Insufficient privileges")
        assert err.status_code == 403
        assert err.error_code == "AccessDenied"
        assert err.message == "Insufficient privileges"
        assert "403" in str(err)
        assert "AccessDenied" in str(err)

    def test_graph_api_rate_limit_error(self):
        """Verify rate limit error includes retry_after."""
        err = GraphAPIRateLimitError(retry_after=30)
        assert err.status_code == 429
        assert err.retry_after == 30
        assert isinstance(err, GraphAPIError)


# ============================================================================
# TeamsService Token Tests
# ============================================================================

class TestTeamsServiceTokens:
    """Tests for token caching and acquisition."""

    def test_cached_token_returns_immediately(self, teams_service):
        """Verify cached non-expired token is returned without MSAL call."""
        import time as t
        teams_service._cached_app_token = "cached-token-123"
        teams_service._token_expiry = t.time() + 600  # 10 min in future

        result = teams_service.get_app_token()
        assert result == "cached-token-123"

    def test_expired_token_acquires_new(self, teams_service, mock_env_config):
        """Verify expired token triggers new MSAL acquisition."""
        teams_service._cached_app_token = "old-token"
        teams_service._token_expiry = 0  # expired

        mock_app = MagicMock()
        mock_app.acquire_token_for_client.return_value = {
            "access_token": "new-token-456",
            "expires_in": 3600,
        }

        with patch.dict("sys.modules", {"msal": MagicMock()}) as mocked:
            import sys
            sys.modules["msal"].ConfidentialClientApplication.return_value = mock_app
            # Also mock helper methods that touch DB config
            with patch.object(teams_service, "_get_db_config", return_value=None):
                with patch.object(teams_service, "_resolve_client_secret", return_value="test-secret"):
                    result = teams_service.get_app_token()

        assert result == "new-token-456"
        assert teams_service._cached_app_token == "new-token-456"


# ============================================================================
# TeamsService Graph Calls Tests
# ============================================================================

class TestTeamsServiceGraphCalls:
    """Tests for Graph API helper methods."""

    def test_graph_get_success(self, teams_service, mock_env_config):
        """Verify graph_get calls _graph_request correctly."""
        expected = {"value": [{"id": "user1"}]}
        with patch.object(teams_service, "_graph_request", return_value=expected):
            result = teams_service.graph_get("/users")
        assert result == expected

    def test_graph_post_success(self, teams_service):
        """Verify graph_post calls _graph_request with body."""
        expected = {"id": "msg-123"}
        with patch.object(teams_service, "_graph_request", return_value=expected):
            result = teams_service.graph_post("/chats/123/messages", body={"content": "hi"})
        assert result["id"] == "msg-123"

    def test_test_connection_success(self, teams_service):
        """Verify test_connection returns success dict."""
        with patch.object(teams_service, "get_app_token", return_value="mock-token"):
            with patch.object(teams_service, "graph_get") as mock_get:
                mock_get.side_effect = [
                    {"value": [{"displayName": "Contoso Corp"}]},  # /organization
                    {"value": [{"id": "u1"}, {"id": "u2"}], "@odata.count": 2},  # /users
                ]
                result = teams_service.test_connection()

        assert result["success"] is True
        assert result["tenant_name"] == "Contoso Corp"
        assert result["user_count"] == 2

    def test_test_connection_failure(self, teams_service):
        """Verify test_connection returns failure on Graph error."""
        with patch.object(
            teams_service, "get_app_token",
            side_effect=GraphAPIError(401, "InvalidAuth", "Bad credentials"),
        ):
            result = teams_service.test_connection()

        assert result["success"] is False
        assert "Bad credentials" in result["message"]


# ============================================================================
# TeamsService User Operations Tests
# ============================================================================

class TestTeamsServiceUserOps:
    """Tests for user listing and presence."""

    def test_list_users(self, teams_service):
        """Verify list_users calls Graph /users with select fields."""
        with patch.object(teams_service, "graph_get") as mock_get:
            mock_get.return_value = {
                "value": [{"id": "u1", "displayName": "User One"}],
                "@odata.nextLink": None,
            }

            result = teams_service.list_users(select="id,displayName")

        assert len(result["value"]) == 1
        mock_get.assert_called_once()

    def test_list_users_delta_with_link(self, teams_service):
        """Verify delta sync uses _graph_request when delta_link provided."""
        delta_link = "https://graph.microsoft.com/v1.0/users/delta?$deltatoken=abc"
        expected = {"value": [], "@odata.deltaLink": delta_link}
        with patch.object(teams_service, "_graph_request", return_value=expected):
            result = teams_service.list_users_delta(delta_link=delta_link)

        assert "@odata.deltaLink" in result

    def test_get_user_presence(self, teams_service):
        """Verify presence returns availability and activity."""
        with patch.object(teams_service, "graph_get") as mock_get:
            mock_get.return_value = {
                "availability": "Available",
                "activity": "Available",
            }

            result = teams_service.get_user_presence("user-123")

        assert result["availability"] == "Available"

    def test_get_user_presence_error_returns_unknown(self, teams_service):
        """Verify presence returns Unknown on Graph error."""
        with patch.object(
            teams_service, "graph_get",
            side_effect=GraphAPIError(403, "Forbidden", "No access"),
        ):
            result = teams_service.get_user_presence("user-123")

        assert result["availability"] == "Unknown"


# ============================================================================
# TeamsNotificationService Card Builder Tests
# ============================================================================

class TestAdaptiveCardBuilder:
    """Tests for Adaptive Card generation."""

    def test_build_adaptive_card_governance(self, notification_service, mock_notification):
        """Verify governance event produces valid card."""
        mock_notification.event_type = "DECISION_CREATED"
        card = notification_service.build_adaptive_card(mock_notification)

        assert card["type"] == "AdaptiveCard"
        assert card["version"] == "1.5"
        # Card body has the notification title as first TextBlock
        assert card["body"][0]["type"] == "TextBlock"
        assert card["body"][0]["weight"] == "Bolder"

    def test_build_adaptive_card_file_processing(self, notification_service, mock_notification):
        """Verify file processing event produces card."""
        mock_notification.event_type = "FILE_UPLOADED"
        card = notification_service.build_adaptive_card(mock_notification)

        assert card is not None
        assert card["type"] == "AdaptiveCard"

    def test_build_adaptive_card_generic_fallback(self, notification_service, mock_notification):
        """Verify unknown event_type falls back to generic card."""
        mock_notification.event_type = "UNKNOWN_EVENT_TYPE"
        mock_notification.title = None  # Force fallback title
        card = notification_service.build_adaptive_card(mock_notification)

        assert card is not None
        assert card["body"][0]["text"] == "DataForge AI Notification"

    def test_severity_color_mapping(self):
        """Verify severity→color mapping."""
        assert TeamsNotificationService._severity_color("info") == "accent"
        assert TeamsNotificationService._severity_color("success") == "good"
        assert TeamsNotificationService._severity_color("warning") == "warning"
        assert TeamsNotificationService._severity_color("error") == "attention"
        assert TeamsNotificationService._severity_color("unknown") == "default"


# ============================================================================
# TeamsNotificationService Delivery Tests
# ============================================================================

class TestTeamsDelivery:
    """Tests for notification delivery routing."""

    def test_deliver_skips_user_without_teams_id(self, notification_service, mock_notification, mock_user):
        """Verify delivery skips when user has no Teams ID."""
        mock_user.ms_teams_user_id = None

        result = notification_service.deliver_to_teams(mock_notification, mock_user)
        assert result is None

    def test_resolve_delivery_target_personal(self, notification_service, mock_user):
        """Verify personal chat target when no channel mapping exists."""
        mock_notif = MagicMock()
        mock_notif.project_id = None

        # No channel mapping, user has Teams ID
        notification_service.db.query.return_value.filter.return_value.first.return_value = None

        result = notification_service.resolve_delivery_target(mock_notif, mock_user)
        assert result is not None
        assert result["type"] == "personal"

    def test_build_mention_card(self, notification_service):
        """Verify mention card has correct structure."""
        card = notification_service.build_mention_card(
            mentioner_name="Alice",
            source_module="governance",
            source_description="Decision #42",
            project_name="Project Alpha",
            text_excerpt="...@bob please review...",
            deep_link_url="http://localhost:3001/governance/decisions/123",
        )

        assert card["type"] == "AdaptiveCard"
        assert card["version"] == "1.5"
        assert len(card["body"]) >= 3
        assert card["actions"][0]["type"] == "Action.OpenUrl"

    def test_build_shoutout_card(self, notification_service):
        """Verify shoutout card includes sender and recipient."""
        card = notification_service.build_shoutout_card(
            sender_name="Alice",
            recipient_name="Bob",
            message="Great work on the migration!",
            category="teamwork",
            project_name="Project Alpha",
        )

        assert card["type"] == "AdaptiveCard"
        # Title should contain sender name
        title_blocks = [b for b in card["body"]
                        if b.get("type") == "TextBlock" and "Alice" in b.get("text", "")]
        assert len(title_blocks) > 0
