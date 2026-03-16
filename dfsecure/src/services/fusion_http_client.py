"""
DFSecure — Oracle Fusion REST HTTP Client
Async httpx client with exponential backoff retry, circuit breaker,
rate limiting, timeout handling, and user-friendly error mapping.
"""
import asyncio
import logging
import time
from typing import Any

import httpx

from src.core.config import settings

logger = logging.getLogger(__name__)

# ── Oracle Error Mapping (7.4) ─────────────────────────────────────────────────

ORACLE_ERROR_MAP: dict[int, str] = {
    400: "Invalid request — check the data format and required fields",
    401: "Authentication failed — check connection credentials",
    403: "Access denied — the service account lacks the required Oracle role",
    404: "Resource not found — the endpoint or record does not exist in Oracle Fusion",
    405: "Method not allowed — this Oracle REST endpoint does not support the operation",
    409: "Conflict — the record has been modified by another user",
    413: "Request too large — reduce the batch size",
    429: "Rate limited by Oracle — too many requests, will retry automatically",
    500: "Oracle Fusion internal error — the server encountered an unexpected condition",
    502: "Oracle Fusion gateway error — the upstream service is unreachable",
    503: "Oracle Fusion unavailable — the service is temporarily down for maintenance",
    504: "Oracle Fusion timeout — the server did not respond in time",
}

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class FusionHTTPError(Exception):
    """Raised when an Oracle Fusion REST call fails."""

    def __init__(self, status_code: int, detail: str, url: str = "", user_message: str | None = None):
        self.status_code = status_code
        self.detail = detail
        self.url = url
        self.user_message = user_message or ORACLE_ERROR_MAP.get(status_code, f"Oracle API error (HTTP {status_code})")
        super().__init__(f"HTTP {status_code}: {detail} ({url})")


# ── Circuit Breaker (7.5) ──────────────────────────────────────────────────────

class CircuitBreaker:
    """Per-connection circuit breaker: auto-disable after N consecutive failures, recover after cooldown."""

    def __init__(self, failure_threshold: int = 5, cooldown_seconds: int = 60):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._consecutive_failures: int = 0
        self._last_failure_time: float = 0
        self._is_open: bool = False

    @property
    def is_open(self) -> bool:
        if self._is_open:
            # Check if cooldown has passed → half-open state (allow retry)
            if time.time() - self._last_failure_time > self.cooldown_seconds:
                return False
        return self._is_open

    def record_success(self):
        self._consecutive_failures = 0
        self._is_open = False

    def record_failure(self):
        self._consecutive_failures += 1
        self._last_failure_time = time.time()
        if self._consecutive_failures >= self.failure_threshold:
            self._is_open = True
            logger.warning(
                "Circuit breaker OPEN after %d consecutive failures (cooldown=%ds)",
                self._consecutive_failures, self.cooldown_seconds,
            )

    @property
    def state(self) -> str:
        if not self._is_open:
            return "CLOSED"
        if time.time() - self._last_failure_time > self.cooldown_seconds:
            return "HALF_OPEN"
        return "OPEN"


# ── Rate Limiter (7.3) — Simple in-memory token bucket ────────────────────────

class TokenBucketRateLimiter:
    """In-memory token bucket rate limiter. For distributed use, upgrade to Redis."""

    def __init__(self, rate: float = 10.0, burst: int = 20):
        self.rate = rate          # tokens per second
        self.burst = burst        # max tokens
        self._tokens: float = float(burst)
        self._last_refill: float = time.time()

    async def acquire(self, timeout: float = 5.0):
        """Wait until a token is available (up to timeout seconds)."""
        deadline = time.time() + timeout
        while True:
            self._refill()
            if self._tokens >= 1:
                self._tokens -= 1
                return
            if time.time() >= deadline:
                raise FusionHTTPError(
                    429, "Rate limit exceeded — too many requests to Oracle",
                    user_message="Request rate limit exceeded. Please wait before retrying."
                )
            await asyncio.sleep(0.1)

    def _refill(self):
        now = time.time()
        elapsed = now - self._last_refill
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
        self._last_refill = now


# ── Main Client ────────────────────────────────────────────────────────────────

class FusionHTTPClient:
    """
    HTTP client for Oracle Fusion REST APIs.

    Features (Phase 7):
    - Exponential backoff retry (7.1)
    - Configurable timeouts (7.2)
    - Token bucket rate limiting (7.3)
    - User-friendly Oracle error mapping (7.4)
    - Circuit breaker (7.5)
    """

    def __init__(
        self,
        base_url: str,
        username: str | None = None,
        password: str | None = None,
        auth_type: str = "BASIC",
        oauth_client_id: str | None = None,
        oauth_client_secret: str | None = None,
        oauth_token_url: str | None = None,
        proxy_url: str | None = None,
        timeout: int | None = None,
        max_retries: int | None = None,
        bulk_timeout: int | None = None,
        rate_limit: float | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.auth_type = auth_type
        self.oauth_client_id = oauth_client_id
        self.oauth_client_secret = oauth_client_secret
        self.oauth_token_url = oauth_token_url
        self.proxy_url = proxy_url
        self.timeout = timeout or settings.HTTP_TIMEOUT
        self.bulk_timeout = bulk_timeout or 120
        self.max_retries = max_retries or settings.HTTP_MAX_RETRIES
        self.backoff_factor: float = 2.0  # exponential backoff base

        # OAuth2 token cache
        self._access_token: str | None = None
        self._token_expires_at: float = 0

        # Resilience components
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, cooldown_seconds=60)
        self.rate_limiter = TokenBucketRateLimiter(rate=rate_limit or 10.0, burst=20)

    def _build_client(self, timeout_override: int | None = None) -> httpx.AsyncClient:
        """Create an httpx AsyncClient with auth and proxy configured."""
        auth = None
        if self.auth_type == "BASIC" and self.username and self.password:
            auth = httpx.BasicAuth(self.username, self.password)

        t = timeout_override or self.timeout
        return httpx.AsyncClient(
            base_url=self.base_url,
            auth=auth,
            proxy=self.proxy_url,
            timeout=httpx.Timeout(t, connect=min(t, 10)),
            verify=True,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),  # 7.11 connection pooling
        )

    async def _get_oauth_token(self) -> str:
        """Get or refresh OAuth2 Client Credentials token."""
        now = time.time()
        if self._access_token and now < self._token_expires_at - 30:
            return self._access_token

        if not self.oauth_token_url or not self.oauth_client_id or not self.oauth_client_secret:
            raise FusionHTTPError(0, "OAuth2 configuration incomplete")

        async with httpx.AsyncClient(proxy=self.proxy_url, timeout=30) as client:
            resp = await client.post(
                self.oauth_token_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.oauth_client_id,
                    "client_secret": self.oauth_client_secret,
                },
            )
            if resp.status_code != 200:
                raise FusionHTTPError(resp.status_code, f"OAuth2 token request failed: {resp.text}")

            data = resp.json()
            self._access_token = data["access_token"]
            self._token_expires_at = now + data.get("expires_in", 3600)
            return self._access_token

    async def _get_headers(self) -> dict[str, str]:
        """Build request headers including auth."""
        headers: dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self.auth_type == "OAUTH2":
            token = await self._get_oauth_token()
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout_override: int | None = None,
    ) -> dict[str, Any]:
        """
        Make an HTTP request to Oracle Fusion REST API.

        Features:
        - Circuit breaker check before request
        - Rate limiting (token bucket)
        - Exponential backoff retry on transient errors (429, 5xx)
        - User-friendly error mapping
        """
        url = path if path.startswith("http") else path

        # Circuit breaker check
        if self.circuit_breaker.is_open:
            raise FusionHTTPError(
                503, "Circuit breaker open — Oracle connection is temporarily disabled",
                url=url,
                user_message="Oracle connection is temporarily unavailable due to repeated failures. It will auto-recover shortly.",
            )

        headers = await self._get_headers()
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            # Rate limiting
            await self.rate_limiter.acquire()

            try:
                async with self._build_client(timeout_override) as client:
                    resp = await client.request(
                        method=method,
                        url=url,
                        params=params,
                        json=json_body,
                        headers=headers if self.auth_type == "OAUTH2" else None,
                    )

                    if resp.status_code == 204:
                        self.circuit_breaker.record_success()
                        return {}

                    if resp.status_code >= 400:
                        detail = resp.text[:500]
                        try:
                            err_json = resp.json()
                            detail = err_json.get("detail", err_json.get("title", detail))
                        except Exception:
                            pass

                        # Retry on transient errors
                        if resp.status_code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                            wait = self.backoff_factor ** attempt
                            if resp.status_code == 429:
                                # Respect Retry-After header if present
                                retry_after = resp.headers.get("Retry-After")
                                if retry_after:
                                    try:
                                        wait = max(wait, float(retry_after))
                                    except ValueError:
                                        pass
                            logger.warning(
                                "Fusion REST retry %d/%d for %s %s (HTTP %d): waiting %.1fs",
                                attempt + 1, self.max_retries, method, url, resp.status_code, wait,
                            )
                            await asyncio.sleep(wait)
                            continue

                        self.circuit_breaker.record_failure()
                        raise FusionHTTPError(
                            resp.status_code, detail, url=f"{self.base_url}{url}",
                        )

                    self.circuit_breaker.record_success()
                    return resp.json()

            except FusionHTTPError:
                raise  # Already handled above

            except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout, httpx.WriteTimeout, httpx.PoolTimeout) as e:
                last_error = e
                self.circuit_breaker.record_failure()

                if attempt < self.max_retries:
                    wait = self.backoff_factor ** attempt
                    logger.warning(
                        "Fusion REST retry %d/%d for %s %s: %s (waiting %.1fs)",
                        attempt + 1, self.max_retries, method, url, type(e).__name__, wait,
                    )
                    await asyncio.sleep(wait)
                    continue

                raise FusionHTTPError(
                    0, f"Connection failed after {self.max_retries + 1} attempts: {e}",
                    url=url,
                    user_message="Unable to connect to Oracle Fusion. Check the connection URL and network connectivity.",
                )

        raise FusionHTTPError(0, f"Request failed: {last_error}", url=url)

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self.request("GET", path, params=params)

    async def post(self, path: str, json: dict[str, Any] | None = None, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self.request("POST", path, json_body=json_body or json)

    async def patch(self, path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self.request("PATCH", path, json_body=json_body)

    async def delete(self, path: str) -> dict[str, Any]:
        return await self.request("DELETE", path)

    async def get_all_pages(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        items_key: str = "items",
        max_pages: int = 100,
    ) -> list[dict[str, Any]]:
        """Paginate through Oracle REST API results (offset/limit with hasMore)."""
        all_items: list[dict[str, Any]] = []
        offset = 0
        limit = 500
        p = dict(params or {})

        for _ in range(max_pages):
            p["offset"] = offset
            p["limit"] = limit
            data = await self.get(path, params=p)

            items = data.get(items_key, [])
            all_items.extend(items)

            if not data.get("hasMore", False) or len(items) == 0:
                break
            offset += limit

        return all_items

    async def test_connection(self) -> dict[str, Any]:
        """Test connectivity by fetching a lightweight endpoint."""
        start = time.time()
        data = await self.get(
            "/hcmRestApi/resources/11.13.18.05/userAccounts",
            params={"limit": 1, "onlyData": "true"},
        )
        duration_ms = int((time.time() - start) * 1000)
        count = data.get("count", data.get("totalResults", 0))
        return {
            "success": True,
            "duration_ms": duration_ms,
            "circuit_breaker": self.circuit_breaker.state,
            "server_info": f"Oracle Fusion REST API — {count} user account(s) accessible",
        }
