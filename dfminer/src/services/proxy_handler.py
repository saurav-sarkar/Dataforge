"""
DFMiner — HTTP Proxy Handler
Configures requests.Session with proxy settings (per-connection or global).
Uses existing Fernet encryption for proxy credentials.
"""
import logging
from dataclasses import dataclass

import requests

from src.core.config import settings
from src.core.encryption import decrypt_value

logger = logging.getLogger(__name__)


@dataclass
class ProxyConfig:
    """Resolved proxy configuration (plaintext, ready for requests)."""
    url: str
    username: str | None = None
    password: str | None = None
    no_verify_ssl: bool = False


def resolve_proxy_config(
    proxy_url: str | None = None,
    proxy_username_encrypted: str | None = None,
    proxy_password_encrypted: str | None = None,
    proxy_no_verify_ssl: bool = False,
) -> ProxyConfig | None:
    """
    Resolve proxy configuration from connection fields → global env fallback.

    Priority:
    1. Per-connection proxy (from DB columns)
    2. Global proxy (from DFMINER_PROXY_URL env var)
    3. None (no proxy)
    """
    # Per-connection proxy
    if proxy_url:
        return ProxyConfig(
            url=proxy_url,
            username=decrypt_value(proxy_username_encrypted) if proxy_username_encrypted else None,
            password=decrypt_value(proxy_password_encrypted) if proxy_password_encrypted else None,
            no_verify_ssl=proxy_no_verify_ssl,
        )

    # Global proxy fallback
    if settings.PROXY_URL:
        return ProxyConfig(
            url=settings.PROXY_URL,
            username=settings.PROXY_USERNAME or None,
            password=settings.PROXY_PASSWORD or None,
            no_verify_ssl=settings.PROXY_NO_VERIFY_SSL,
        )

    return None


def apply_proxy_to_session(
    session: requests.Session,
    proxy_config: ProxyConfig | None,
) -> requests.Session:
    """
    Apply proxy configuration to a requests.Session.

    Modifies the session in place (proxies dict, SSL verify flag).
    Returns the session for chaining.
    """
    if not proxy_config:
        return session

    # Build proxy URL with optional auth
    proxy_url = proxy_config.url
    if proxy_config.username and proxy_config.password:
        # Inject auth into proxy URL: http://user:pass@proxy:port
        from urllib.parse import urlparse, urlunparse
        parsed = urlparse(proxy_url)
        proxy_url = urlunparse(parsed._replace(
            netloc=f"{proxy_config.username}:{proxy_config.password}@{parsed.hostname}"
                   + (f":{parsed.port}" if parsed.port else "")
        ))

    session.proxies.update({
        "http": proxy_url,
        "https": proxy_url,
    })

    if proxy_config.no_verify_ssl:
        session.verify = False

    logger.debug("Proxy configured: %s (ssl_verify=%s)", proxy_config.url, not proxy_config.no_verify_ssl)
    return session


def test_proxy_connectivity(proxy_config: ProxyConfig, target_url: str = "https://httpbin.org/get") -> dict:
    """
    Test proxy connectivity by making a simple GET request.
    Returns { success, message, duration_ms }.
    """
    import time

    session = requests.Session()
    apply_proxy_to_session(session, proxy_config)

    start = time.time()
    try:
        resp = session.get(target_url, timeout=15)
        duration_ms = int((time.time() - start) * 1000)
        return {
            "success": resp.status_code < 400,
            "message": f"Proxy reachable (HTTP {resp.status_code}, {duration_ms}ms)",
            "duration_ms": duration_ms,
        }
    except requests.RequestException as e:
        duration_ms = int((time.time() - start) * 1000)
        return {
            "success": False,
            "message": f"Proxy connection failed: {e}",
            "duration_ms": duration_ms,
        }
