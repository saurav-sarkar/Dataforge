"""
DFMiner — OAuth2 Client Credentials Handler
Token exchange for auth_type=OAUTH connections.
Uses existing Fernet encryption and requests.Session patterns.
"""
import logging
import time
from dataclasses import dataclass

import requests

from src.core.encryption import decrypt_value
from src.services.bip_adapter import BIPAuthError
from src.services.proxy_handler import ProxyConfig, apply_proxy_to_session

logger = logging.getLogger(__name__)


@dataclass
class OAuthToken:
    """Resolved OAuth2 access token with metadata."""
    access_token: str
    token_type: str  # "Bearer"
    expires_at: float  # Unix timestamp
    scope: str | None = None


def exchange_client_credentials(
    token_url: str,
    client_id_encrypted: str,
    client_secret_encrypted: str,
    scope: str | None = None,
    proxy: ProxyConfig | None = None,
) -> OAuthToken:
    """
    Exchange OAuth2 client credentials for an access token.

    Follows RFC 6749 Section 4.4 (Client Credentials Grant).

    Args:
        token_url:               OAuth2 token endpoint
        client_id_encrypted:     Fernet-encrypted client ID
        client_secret_encrypted: Fernet-encrypted client secret
        scope:                   Space-separated OAuth2 scopes (optional)
        proxy:                   Proxy configuration (optional)

    Returns:
        OAuthToken with access_token and expiry

    Raises:
        BIPAuthError on authentication failure
    """
    client_id = decrypt_value(client_id_encrypted)
    client_secret = decrypt_value(client_secret_encrypted)

    if not client_id or not client_secret:
        raise BIPAuthError("OAuth2 client credentials not configured")

    session = requests.Session()
    if proxy:
        apply_proxy_to_session(session, proxy)

    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    if scope:
        data["scope"] = scope

    try:
        resp = session.post(
            token_url,
            data=data,
            headers={"Accept": "application/json"},
            timeout=30,
        )
    except requests.RequestException as e:
        raise BIPAuthError(f"OAuth2 token request failed: {e}")

    if resp.status_code == 401:
        raise BIPAuthError("OAuth2 client credentials rejected", status_code=401)

    if resp.status_code != 200:
        error_detail = ""
        try:
            body = resp.json()
            error_detail = body.get("error_description", body.get("error", ""))
        except ValueError:
            error_detail = resp.text[:200]
        raise BIPAuthError(
            f"OAuth2 token endpoint returned HTTP {resp.status_code}: {error_detail}",
            status_code=resp.status_code,
        )

    try:
        body = resp.json()
    except ValueError:
        raise BIPAuthError("OAuth2 token endpoint returned non-JSON response")

    access_token = body.get("access_token")
    if not access_token:
        raise BIPAuthError("OAuth2 response missing access_token")

    expires_in = int(body.get("expires_in", 3600))
    expires_at = time.time() + expires_in - 60  # Refresh 60s before expiry

    logger.info(
        "OAuth2 token acquired (type=%s, expires_in=%ds, scope=%s)",
        body.get("token_type", "Bearer"), expires_in, body.get("scope"),
    )

    return OAuthToken(
        access_token=access_token,
        token_type=body.get("token_type", "Bearer"),
        expires_at=expires_at,
        scope=body.get("scope"),
    )


def build_oauth_auth_header(token: OAuthToken) -> str:
    """Build Authorization header from OAuth token."""
    return f"{token.token_type} {token.access_token}"


def is_token_expired(token: OAuthToken) -> bool:
    """Check if an OAuth token has expired (or will expire within 60s)."""
    return time.time() >= token.expires_at
