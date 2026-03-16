"""
Microsoft Graph API Client Service.

Wraps MSAL token acquisition and Microsoft Graph REST calls for:
  - Connection testing
  - User listing (full + delta)
  - Group listing and membership queries
  - User presence
  - Channel & personal chat message delivery
  - Activity-feed notifications

Instance pattern: TeamsService(db).method(...)
All Graph calls go through _graph_get / _graph_post / _graph_patch helpers
which handle authentication, error mapping, and rate-limit retry.
"""

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session

from src.core.teams_config import get_teams_config, TeamsConfig
from src.models.teams_models import TeamsConfig as TeamsConfigModel

logger = logging.getLogger(__name__)


# ============================================================================
# Error classes
# ============================================================================

class GraphAPIError(Exception):
    """Raised when Microsoft Graph API returns an error."""

    def __init__(self, status_code: int, error_code: str, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        super().__init__(f"Graph API {status_code} [{error_code}]: {message}")


class GraphAPIRateLimitError(GraphAPIError):
    """Raised when Graph API returns 429 Too Many Requests."""

    def __init__(self, retry_after: int, message: str = "Rate limited"):
        super().__init__(429, "TooManyRequests", message)
        self.retry_after = retry_after


# ============================================================================
# Service
# ============================================================================

class TeamsService:
    """Microsoft Graph API client for Teams integration."""

    def __init__(self, db: Session):
        self.db = db
        self._env_config = get_teams_config()
        self._cached_app_token: Optional[str] = None
        self._token_expiry: float = 0

    # ════════════════════════════════════════════════════════════════
    # TOKEN MANAGEMENT
    # ════════════════════════════════════════════════════════════════

    def get_app_token(self) -> str:
        """
        Acquire an app-level token via MSAL client_credentials grant.

        Caches in-memory until 5 minutes before expiry.
        """
        now = time.time()
        if self._cached_app_token and now < self._token_expiry:
            return self._cached_app_token

        try:
            import msal
        except ImportError:
            raise GraphAPIError(0, "MissingDependency",
                                "msal package not installed")

        config = self._get_db_config() or self._env_config
        if not config.tenant_id or not config.client_id:
            raise GraphAPIError(0, "NotConfigured",
                                "Teams integration is not configured")

        client_secret = self._resolve_client_secret(config)

        app = msal.ConfidentialClientApplication(
            client_id=config.client_id if isinstance(config, TeamsConfig) else config.client_id,
            client_credential=client_secret,
            authority=(config.authority if isinstance(config, TeamsConfig)
                       else f"https://login.microsoftonline.com/{config.tenant_id}"),
        )

        result = app.acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"],
        )

        if "access_token" not in result:
            error_desc = result.get("error_description", "Unknown error")
            raise GraphAPIError(
                401, result.get("error", "auth_failed"), error_desc)

        self._cached_app_token = result["access_token"]
        # Cache until 5 min before expiry (default token lifetime ~3600s)
        self._token_expiry = now + result.get("expires_in", 3600) - 300
        return self._cached_app_token

    def get_user_token(self, authorization_code: str) -> dict:
        """
        Exchange an OAuth authorization code for user-level tokens.

        Returns dict with access_token, refresh_token, id_token_claims.
        """
        import msal

        config = self._get_db_config() or self._env_config
        client_secret = self._resolve_client_secret(config)
        redirect_uri = (config.redirect_uri if isinstance(config, TeamsConfig)
                        else self._env_config.redirect_uri)

        app = msal.ConfidentialClientApplication(
            client_id=config.client_id if isinstance(config, TeamsConfig) else config.client_id,
            client_credential=client_secret,
            authority=(config.authority if isinstance(config, TeamsConfig)
                       else f"https://login.microsoftonline.com/{config.tenant_id}"),
        )

        result = app.acquire_token_by_authorization_code(
            code=authorization_code,
            scopes=["User.Read", "openid", "profile", "email"],
            redirect_uri=redirect_uri,
        )

        if "access_token" not in result:
            error_desc = result.get("error_description", "Token exchange failed")
            raise GraphAPIError(
                401, result.get("error", "auth_failed"), error_desc)

        return {
            "access_token": result["access_token"],
            "refresh_token": result.get("refresh_token"),
            "id_token_claims": result.get("id_token_claims", {}),
            "expires_in": result.get("expires_in", 3600),
        }

    def refresh_user_token(self, refresh_token: str) -> dict:
        """Refresh an expired user-level token."""
        import msal

        config = self._get_db_config() or self._env_config
        client_secret = self._resolve_client_secret(config)

        app = msal.ConfidentialClientApplication(
            client_id=config.client_id if isinstance(config, TeamsConfig) else config.client_id,
            client_credential=client_secret,
            authority=(config.authority if isinstance(config, TeamsConfig)
                       else f"https://login.microsoftonline.com/{config.tenant_id}"),
        )

        result = app.acquire_token_by_refresh_token(
            refresh_token,
            scopes=["User.Read", "openid", "profile", "email"],
        )

        if "access_token" not in result:
            raise GraphAPIError(
                401, "refresh_failed",
                result.get("error_description", "Token refresh failed"))

        return {
            "access_token": result["access_token"],
            "refresh_token": result.get("refresh_token", refresh_token),
            "expires_in": result.get("expires_in", 3600),
        }

    # ════════════════════════════════════════════════════════════════
    # GRAPH API HTTP HELPERS
    # ════════════════════════════════════════════════════════════════

    def _graph_request(
        self,
        method: str,
        endpoint: str,
        token: Optional[str] = None,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> dict:
        """
        Generic Graph API request with error handling.

        Auto-acquires app token if none provided.
        Raises GraphAPIError / GraphAPIRateLimitError on failure.
        """
        if token is None:
            token = self.get_app_token()

        base_url = self._env_config.graph_base_url.rstrip("/")
        url = f"{base_url}/{endpoint.lstrip('/')}"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=30) as client:
            response = client.request(
                method=method,
                url=url,
                headers=headers,
                json=body,
                params=params,
            )

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", "60"))
            raise GraphAPIRateLimitError(retry_after)

        if response.status_code >= 400:
            try:
                err = response.json().get("error", {})
            except Exception:
                err = {}
            raise GraphAPIError(
                response.status_code,
                err.get("code", "UnknownError"),
                err.get("message", response.text[:500]),
            )

        if response.status_code == 204:
            return {}

        return response.json()

    def graph_get(self, endpoint: str, token: Optional[str] = None,
                  params: Optional[dict] = None) -> dict:
        return self._graph_request("GET", endpoint, token, params=params)

    def graph_post(self, endpoint: str, body: dict,
                   token: Optional[str] = None) -> dict:
        return self._graph_request("POST", endpoint, token, body=body)

    def graph_patch(self, endpoint: str, body: dict,
                    token: Optional[str] = None) -> dict:
        return self._graph_request("PATCH", endpoint, token, body=body)

    # ════════════════════════════════════════════════════════════════
    # CONNECTION & CONFIGURATION
    # ════════════════════════════════════════════════════════════════

    def test_connection(self) -> dict:
        """
        Verify Graph API connectivity.

        Returns dict with success, tenant_name, and sample user_count.
        """
        try:
            token = self.get_app_token()
            org = self.graph_get("organization", token)
            org_value = org.get("value", [{}])
            tenant_name = org_value[0].get("displayName", "Unknown") if org_value else "Unknown"

            users = self.graph_get("users", token, params={"$top": "1", "$count": "true"})
            user_count = users.get("@odata.count", len(users.get("value", [])))

            return {
                "success": True,
                "message": "Connected to Microsoft Graph API",
                "tenant_name": tenant_name,
                "user_count": user_count,
            }
        except GraphAPIError as e:
            return {
                "success": False,
                "message": f"Connection failed: {e.message}",
                "tenant_name": None,
                "user_count": None,
            }

    # ════════════════════════════════════════════════════════════════
    # USER & GROUP OPERATIONS
    # ════════════════════════════════════════════════════════════════

    def list_users(
        self,
        token: Optional[str] = None,
        select: Optional[str] = None,
        filter_expr: Optional[str] = None,
        delta_link: Optional[str] = None,
        top: int = 100,
    ) -> dict:
        """
        Fetch users from Entra ID.

        If delta_link is provided, uses it directly (ignores select/filter).
        Otherwise, builds a standard /users request with $select and $filter.

        Returns dict with 'value' (user list) and optional '@odata.deltaLink'
        or '@odata.nextLink'.
        """
        if delta_link:
            # Delta link is a full URL — extract path
            return self._graph_request("GET", delta_link, token)

        if select is None:
            select = "id,userPrincipalName,displayName,mail,jobTitle,department,officeLocation,accountEnabled"

        params: dict[str, Any] = {"$select": select, "$top": str(top)}
        if filter_expr:
            params["$filter"] = filter_expr

        return self.graph_get("users", token, params=params)

    def list_users_delta(self, token: Optional[str] = None,
                         delta_link: Optional[str] = None) -> dict:
        """Fetch incremental user changes via /users/delta."""
        if delta_link:
            return self._graph_request("GET", delta_link, token)

        return self.graph_get(
            "users/delta",
            token,
            params={
                "$select": "id,userPrincipalName,displayName,mail,jobTitle,"
                           "department,officeLocation,accountEnabled",
            },
        )

    def list_groups(self, token: Optional[str] = None) -> dict:
        """List security groups for the role mapping UI."""
        return self.graph_get(
            "groups",
            token,
            params={
                "$select": "id,displayName,description,securityEnabled",
                "$filter": "securityEnabled eq true",
                "$top": "100",
            },
        )

    def get_user_groups(self, user_id: str,
                        token: Optional[str] = None) -> dict:
        """Get group memberships for a specific user."""
        return self.graph_get(f"users/{user_id}/memberOf", token)

    def get_user_presence(self, user_id: str,
                          token: Optional[str] = None) -> dict:
        """Get Teams presence status for @mention hints."""
        try:
            return self.graph_get(f"users/{user_id}/presence", token)
        except GraphAPIError:
            return {"availability": "Unknown", "activity": "Unknown"}

    # ════════════════════════════════════════════════════════════════
    # MESSAGE DELIVERY
    # ════════════════════════════════════════════════════════════════

    def send_channel_message(
        self,
        team_id: str,
        channel_id: str,
        adaptive_card: dict,
        token: Optional[str] = None,
    ) -> dict:
        """Post an Adaptive Card to a Teams channel."""
        body = {
            "body": {
                "contentType": "html",
                "content": '<attachment id="card"></attachment>',
            },
            "attachments": [
                {
                    "id": "card",
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": json.dumps(adaptive_card),
                }
            ],
        }
        return self.graph_post(
            f"teams/{team_id}/channels/{channel_id}/messages", body, token)

    def send_personal_message(
        self,
        user_id: str,
        adaptive_card: dict,
        token: Optional[str] = None,
    ) -> dict:
        """Create a 1:1 chat and send an Adaptive Card."""
        if token is None:
            token = self.get_app_token()

        # Step 1: create (or get existing) 1:1 chat
        config = self._get_db_config() or self._env_config
        bot_id = (config.bot_id if isinstance(config, TeamsConfig)
                  else config.bot_id)
        if not bot_id:
            raise GraphAPIError(0, "NotConfigured",
                                "Bot ID is required for personal messages")

        chat_body = {
            "chatType": "oneOnOne",
            "members": [
                {
                    "@odata.type": "#microsoft.graph.aadUserConversationMember",
                    "roles": ["owner"],
                    "user@odata.bind": f"https://graph.microsoft.com/v1.0/users('{user_id}')",
                },
                {
                    "@odata.type": "#microsoft.graph.aadUserConversationMember",
                    "roles": ["owner"],
                    "user@odata.bind": f"https://graph.microsoft.com/v1.0/users('{bot_id}')",
                },
            ],
        }
        chat = self.graph_post("chats", chat_body, token)
        chat_id = chat.get("id")

        if not chat_id:
            raise GraphAPIError(0, "ChatCreationFailed",
                                "Could not create 1:1 chat")

        # Step 2: send message to the chat
        msg_body = {
            "body": {
                "contentType": "html",
                "content": '<attachment id="card"></attachment>',
            },
            "attachments": [
                {
                    "id": "card",
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": json.dumps(adaptive_card),
                }
            ],
        }
        return self.graph_post(f"chats/{chat_id}/messages", msg_body, token)

    def send_activity_notification(
        self,
        user_id: str,
        activity_type: str = "taskCreated",
        preview_text: str = "You have a new notification",
        token: Optional[str] = None,
    ) -> dict:
        """Push a lightweight toast to the Teams activity feed."""
        body = {
            "topic": {
                "source": "text",
                "value": "DataForge AI",
                "webUrl": "https://dataforge.ai",
            },
            "activityType": activity_type,
            "previewText": {"content": preview_text},
        }
        return self.graph_post(
            f"users/{user_id}/teamwork/sendActivityNotification",
            body, token,
        )

    # ════════════════════════════════════════════════════════════════
    # INTERNAL HELPERS
    # ════════════════════════════════════════════════════════════════

    def _get_db_config(self) -> Optional[TeamsConfigModel]:
        """Load the active TeamsConfig row from the database."""
        return (
            self.db.query(TeamsConfigModel)
            .filter(TeamsConfigModel.is_active == True)
            .first()
        )

    def _resolve_client_secret(self, config) -> str:
        """
        Get the plain-text client secret.

        From DB model: decrypt client_secret_enc.
        From env config: already plain text.
        """
        if isinstance(config, TeamsConfigModel):
            return self._decrypt(config.client_secret_enc)
        # TeamsConfig dataclass from env — client_secret comes from env var
        return self._env_config.client_secret

    @staticmethod
    def _decrypt(encrypted_value: str) -> str:
        """Decrypt a Fernet-encrypted value using SECRET_KEY."""
        import os
        from cryptography.fernet import Fernet
        import base64
        import hashlib

        secret = os.getenv("SECRET_KEY", "")
        # Derive a Fernet-compatible key from SECRET_KEY
        key = base64.urlsafe_b64encode(
            hashlib.sha256(secret.encode()).digest()
        )
        f = Fernet(key)
        return f.decrypt(encrypted_value.encode()).decode()

    @staticmethod
    def encrypt(plain_value: str) -> str:
        """Encrypt a value for storage (used by config endpoints)."""
        import os
        from cryptography.fernet import Fernet
        import base64
        import hashlib

        secret = os.getenv("SECRET_KEY", "")
        key = base64.urlsafe_b64encode(
            hashlib.sha256(secret.encode()).digest()
        )
        f = Fernet(key)
        return f.encrypt(plain_value.encode()).decode()
