"""
Integration Tests for Teams, Mentions, and Shoutouts API Endpoints

Uses FastAPI TestClient with dependency overrides to test the endpoint
layer without a real database or external API connection.

NOTE: All endpoint files use lazy imports (services imported inside each
function body), so patches must target the source module, not the endpoint.
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from fastapi import FastAPI

from api.v1.endpoints.teams_endpoints import router as teams_router
from api.v1.endpoints.mention_endpoints import router as mention_router
from api.v1.endpoints.shoutout_endpoints import router as shoutout_router
from api.dependencies import get_db, get_current_user_id, get_current_superuser


# ============================================================================
# Fixtures
# ============================================================================

MOCK_USER_ID = str(uuid4())
MOCK_ADMIN_ID = str(uuid4())


@pytest.fixture
def mock_db():
    """Mock database session."""
    return MagicMock()


@pytest.fixture
def app(mock_db):
    """Create a minimal FastAPI app with all Teams-related routers."""
    test_app = FastAPI()
    test_app.include_router(teams_router, prefix="/api/v1")
    test_app.include_router(mention_router, prefix="/api/v1")
    test_app.include_router(shoutout_router, prefix="/api/v1")

    # Override dependencies
    test_app.dependency_overrides[get_db] = lambda: mock_db
    test_app.dependency_overrides[get_current_user_id] = lambda: MOCK_USER_ID
    test_app.dependency_overrides[get_current_superuser] = lambda: MOCK_ADMIN_ID

    yield test_app
    test_app.dependency_overrides.clear()


@pytest.fixture
def client(app):
    """Create a TestClient."""
    return TestClient(app)


# ============================================================================
# TEAMS CONFIG Endpoints
# ============================================================================

class TestTeamsConfigEndpoints:
    """Tests for /api/v1/teams/config endpoints."""

    def test_get_config_not_found(self, client, mock_db):
        """Verify 404 when no config exists."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        response = client.get("/api/v1/teams/config")
        assert response.status_code == 404

    @patch("services.teams_service.TeamsService")
    def test_test_connection(self, MockService, client, mock_db):
        """Verify test connection endpoint calls TeamsService."""
        mock_svc = MockService.return_value
        mock_svc.test_connection.return_value = {
            "success": True,
            "message": "Connected",
            "tenant_name": "Test Tenant",
            "user_count": 5,
        }

        response = client.post("/api/v1/teams/config/test")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


# ============================================================================
# TEAMS SYNC Endpoints
# ============================================================================

class TestTeamsSyncEndpoints:
    """Tests for /api/v1/teams/sync/* endpoints."""

    @patch("services.teams_user_sync_service.TeamsUserSyncService")
    def test_get_sync_status(self, MockSyncService, client, mock_db):
        """Verify sync status endpoint returns status dict."""
        mock_svc = MockSyncService.return_value
        mock_svc.get_sync_status.return_value = {
            "sync_enabled": True,
            "last_full_sync_at": None,
            "last_delta_sync_at": None,
            "last_sync_user_count": 0,
            "last_sync_status": None,
            "last_sync_error": None,
        }

        response = client.get("/api/v1/teams/sync/status")
        assert response.status_code == 200
        data = response.json()
        assert data["sync_enabled"] is True


# ============================================================================
# TEAMS ROLE MAPPING Endpoints
# ============================================================================

class TestTeamsRoleMappingEndpoints:
    """Tests for /api/v1/teams/role-mappings endpoints."""

    @patch("services.teams_role_mapping_service.TeamsRoleMappingService")
    def test_list_role_mappings(self, MockRoleSvc, client):
        """Verify list role mappings returns array."""
        MockRoleSvc.return_value.get_mappings.return_value = []

        response = client.get("/api/v1/teams/role-mappings")
        assert response.status_code == 200

    @patch("services.teams_role_mapping_service.TeamsRoleMappingService")
    def test_delete_role_mapping(self, MockRoleSvc, client, mock_db):
        """Verify delete role mapping returns 204."""
        MockRoleSvc.return_value.delete_mapping.return_value = None

        mapping_id = str(uuid4())
        response = client.delete(f"/api/v1/teams/role-mappings/{mapping_id}")
        assert response.status_code == 204


# ============================================================================
# MENTION Endpoints
# ============================================================================

class TestMentionEndpoints:
    """Tests for /api/v1/mentions/* endpoints."""

    @patch("services.mention_service.MentionService")
    def test_autocomplete(self, MockMentionSvc, client):
        """Verify autocomplete endpoint with query param."""
        MockMentionSvc.return_value.autocomplete.return_value = [
            {
                "user_id": str(uuid4()),
                "username": "alice",
                "full_name": "Alice Smith",
                "mention_handle": "alice",
                "avatar_url": None,
                "department": "Engineering",
                "ms_presence_status": "Available",
                "is_project_member": False,
            }
        ]

        response = client.get("/api/v1/mentions/autocomplete?q=ali")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) == 1

    @patch("services.mention_service.MentionService")
    def test_unread_count(self, MockMentionSvc, client):
        """Verify unread count endpoint."""
        MockMentionSvc.return_value.get_unread_count.return_value = 7

        response = client.get("/api/v1/mentions/unread-count")
        assert response.status_code == 200
        data = response.json()
        assert data["unread_count"] == 7

    @patch("services.mention_service.MentionService")
    def test_mark_all_read(self, MockMentionSvc, client, mock_db):
        """Verify mark all read endpoint."""
        MockMentionSvc.return_value.mark_all_read.return_value = 3

        response = client.put("/api/v1/mentions/read-all")
        assert response.status_code == 200
        data = response.json()
        assert data["updated_count"] == 3

    @patch("services.mention_service.MentionService")
    def test_parse_mentions(self, MockMentionSvc, client, mock_db):
        """Verify parse mentions endpoint."""
        MockMentionSvc.return_value.parse_mentions.return_value = {
            "tokens": [{"token": "alice", "resolved": True}],
            "resolved_count": 1,
            "unresolved_count": 0,
            "mention_ids": [str(uuid4())],
        }

        response = client.post("/api/v1/mentions/parse", json={
            "text": "Hey @alice check this",
            "source_module": "governance",
            "source_entity_type": "decision",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["resolved_count"] == 1


# ============================================================================
# SHOUTOUT Endpoints
# ============================================================================

class TestShoutoutEndpoints:
    """Tests for /api/v1/shoutouts/* endpoints."""

    @patch("services.shoutout_service.ShoutoutService")
    def test_list_shoutouts(self, MockShoutoutSvc, client):
        """Verify list shoutouts returns paginated response."""
        MockShoutoutSvc.return_value.list_shoutouts.return_value = {
            "items": [],
            "total": 0,
            "skip": 0,
            "limit": 20,
        }

        response = client.get("/api/v1/shoutouts")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    @patch("services.shoutout_service.ShoutoutService")
    def test_get_leaderboard(self, MockShoutoutSvc, client):
        """Verify leaderboard endpoint returns entries."""
        MockShoutoutSvc.return_value.get_leaderboard.return_value = {
            "period": "month",
            "entries": [
                {
                    "user_id": str(uuid4()),
                    "username": "bob",
                    "full_name": "Bob Smith",
                    "avatar_url": None,
                    "shoutout_count": 5,
                    "reaction_count": 12,
                },
            ],
        }

        response = client.get("/api/v1/shoutouts/leaderboard?period=month")
        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "month"
        assert len(data["entries"]) == 1

    @patch("services.shoutout_service.ShoutoutService")
    def test_delete_shoutout(self, MockShoutoutSvc, client, mock_db):
        """Verify delete shoutout returns 204."""
        MockShoutoutSvc.return_value.delete_shoutout.return_value = None

        shoutout_id = str(uuid4())
        response = client.delete(f"/api/v1/shoutouts/{shoutout_id}")
        assert response.status_code == 204
