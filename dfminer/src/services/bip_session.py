"""
DFMiner — BIP Session Manager
Caches BIP session tokens in memory (Phase 1).
Redis caching can be added in Phase 2.
"""
import logging
import time
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# BIP sessions expire after 30 minutes; refresh at 25 minutes
SESSION_TTL_SECONDS = 25 * 60


@dataclass
class CachedSession:
    token: str
    created_at: float
    pod_url: str
    username: str
    token_type: str = "basic"  # "basic" or "bearer" (OAuth2)
    expires_at: float | None = None  # OAuth2 token expiry (Unix timestamp)


class BIPSessionManager:
    """In-memory BIP session cache keyed by connection_id."""

    def __init__(self):
        self._cache: dict[str, CachedSession] = {}

    def get(self, connection_id: str) -> str | None:
        """Get a cached session token, or None if expired/missing."""
        entry = self._cache.get(connection_id)
        if entry is None:
            return None

        # OAuth tokens use their own expiry
        if entry.token_type == "bearer" and entry.expires_at:
            if time.time() >= entry.expires_at:
                logger.debug("OAuth token expired for connection %s", connection_id)
                self._cache.pop(connection_id, None)
                return None
        else:
            # Basic auth tokens expire by session age
            age = time.time() - entry.created_at
            if age >= SESSION_TTL_SECONDS:
                logger.debug("Session expired for connection %s", connection_id)
                self._cache.pop(connection_id, None)
                return None

        return entry.token

    def put(
        self,
        connection_id: str,
        token: str,
        pod_url: str,
        username: str,
        token_type: str = "basic",
        expires_at: float | None = None,
    ) -> None:
        """Cache a new session token (Basic or OAuth Bearer)."""
        self._cache[connection_id] = CachedSession(
            token=token,
            created_at=time.time(),
            pod_url=pod_url,
            username=username,
            token_type=token_type,
            expires_at=expires_at,
        )
        logger.debug("Cached %s session for connection %s", token_type, connection_id)

    def invalidate(self, connection_id: str) -> None:
        """Remove a cached session."""
        self._cache.pop(connection_id, None)

    def clear(self) -> None:
        """Clear all cached sessions."""
        self._cache.clear()


# Global singleton
session_manager = BIPSessionManager()
