"""
Microsoft Teams Integration Configuration.

Reads Teams-related environment variables and provides a typed config object
used by the Teams service layer, Celery tasks, and API endpoints.
"""
import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class TeamsConfig:
    """Immutable configuration for Microsoft Teams integration."""

    # Azure AD / Entra ID
    tenant_id: str = ""
    client_id: str = ""
    client_secret: str = ""

    # Bot Framework
    bot_id: str = ""
    bot_secret: str = ""

    # Graph API
    graph_base_url: str = "https://graph.microsoft.com/v1.0"

    # OAuth redirect
    redirect_uri: str = ""

    # Feature toggles
    sync_enabled: bool = False
    notification_enabled: bool = False

    # Sync schedule (cron expression)
    sync_schedule: str = "*/15 * * * *"

    # Default channel for alerts
    default_channel_id: str = ""

    # Mention settings
    mention_rate_limit: int = 50
    mention_autocomplete_cache_ttl: int = 300  # seconds

    @property
    def is_configured(self) -> bool:
        """Return True if minimum required credentials are set."""
        return bool(self.tenant_id and self.client_id and self.client_secret)

    @property
    def authority(self) -> str:
        """MSAL authority URL."""
        return f"https://login.microsoftonline.com/{self.tenant_id}"

    @property
    def scopes(self) -> list[str]:
        """Default Graph API scopes for client-credentials flow."""
        return ["https://graph.microsoft.com/.default"]


def get_teams_config() -> TeamsConfig:
    """Build TeamsConfig from environment variables."""
    return TeamsConfig(
        tenant_id=os.getenv("MS_TENANT_ID", ""),
        client_id=os.getenv("MS_CLIENT_ID", ""),
        client_secret=os.getenv("MS_CLIENT_SECRET", ""),
        bot_id=os.getenv("MS_BOT_ID", ""),
        bot_secret=os.getenv("MS_BOT_SECRET", ""),
        graph_base_url=os.getenv("MS_GRAPH_BASE_URL", "https://graph.microsoft.com/v1.0"),
        redirect_uri=os.getenv("MS_REDIRECT_URI", ""),
        sync_enabled=os.getenv("TEAMS_SYNC_ENABLED", "false").lower() == "true",
        notification_enabled=os.getenv("TEAMS_NOTIFICATION_ENABLED", "false").lower() == "true",
        sync_schedule=os.getenv("TEAMS_SYNC_SCHEDULE", "*/15 * * * *"),
        default_channel_id=os.getenv("TEAMS_DEFAULT_CHANNEL_ID", ""),
        mention_rate_limit=int(os.getenv("MENTION_RATE_LIMIT", "50")),
        mention_autocomplete_cache_ttl=int(os.getenv("MENTION_AUTOCOMPLETE_CACHE_TTL", "300")),
    )


# Module-level singleton (import once, use everywhere)
teams_config = get_teams_config()
