"""
DFSecure — FusionHTTPClient Tests (7.14)
Tests for the main HTTP client class.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.fusion_http_client import FusionHTTPClient, FusionHTTPError


class TestFusionHTTPClientInit:
    def test_defaults(self):
        client = FusionHTTPClient(base_url="https://example.com/")
        assert client.base_url == "https://example.com"  # trailing slash stripped
        assert client.auth_type == "BASIC"
        assert client.backoff_factor == 2.0
        assert client.circuit_breaker is not None
        assert client.rate_limiter is not None

    def test_custom_params(self):
        client = FusionHTTPClient(
            base_url="https://oracle.test",
            username="admin",
            password="secret",
            timeout=60,
            max_retries=5,
            bulk_timeout=240,
            rate_limit=20.0,
        )
        assert client.username == "admin"
        assert client.timeout == 60
        assert client.max_retries == 5
        assert client.bulk_timeout == 240
        assert client.rate_limiter.rate == 20.0

    def test_oauth2_params(self):
        client = FusionHTTPClient(
            base_url="https://oracle.test",
            auth_type="OAUTH2",
            oauth_client_id="cid",
            oauth_client_secret="csecret",
            oauth_token_url="https://auth.test/token",
        )
        assert client.auth_type == "OAUTH2"
        assert client.oauth_client_id == "cid"


class TestFusionHTTPClientBuildClient:
    def test_build_client_basic_auth(self):
        client = FusionHTTPClient(
            base_url="https://oracle.test",
            username="user",
            password="pass",
        )
        httpx_client = client._build_client()
        assert httpx_client is not None
        # cleanup
        import asyncio
        asyncio.get_event_loop().run_until_complete(httpx_client.aclose())

    def test_build_client_with_proxy(self):
        client = FusionHTTPClient(
            base_url="https://oracle.test",
            proxy_url="http://proxy:8080",
        )
        httpx_client = client._build_client()
        assert httpx_client is not None
        import asyncio
        asyncio.get_event_loop().run_until_complete(httpx_client.aclose())

    def test_build_client_timeout_override(self):
        client = FusionHTTPClient(base_url="https://oracle.test", timeout=30)
        httpx_client = client._build_client(timeout_override=120)
        assert httpx_client is not None
        import asyncio
        asyncio.get_event_loop().run_until_complete(httpx_client.aclose())


class TestFusionHTTPClientCircuitBreaker:
    @pytest.mark.asyncio
    async def test_request_fails_when_circuit_open(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        # Force circuit open
        client.circuit_breaker._is_open = True
        client.circuit_breaker._last_failure_time = __import__("time").time()

        with pytest.raises(FusionHTTPError) as exc_info:
            await client.request("GET", "/test")
        assert exc_info.value.status_code == 503
        assert "Circuit breaker" in exc_info.value.detail


class TestFusionHTTPClientHelpers:
    @pytest.mark.asyncio
    async def test_get_headers_basic(self):
        client = FusionHTTPClient(base_url="https://oracle.test", auth_type="BASIC")
        headers = await client._get_headers()
        assert headers["Accept"] == "application/json"
        assert headers["Content-Type"] == "application/json"
        assert "Authorization" not in headers

    @pytest.mark.asyncio
    async def test_get_headers_oauth2_incomplete_raises(self):
        client = FusionHTTPClient(
            base_url="https://oracle.test",
            auth_type="OAUTH2",
        )
        with pytest.raises(FusionHTTPError):
            await client._get_headers()


class TestFusionHTTPClientShortcuts:
    """Test convenience methods delegate to request()."""

    @pytest.mark.asyncio
    async def test_get_delegates(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.request = AsyncMock(return_value={"items": []})
        result = await client.get("/roles", params={"limit": 10})
        client.request.assert_called_once_with("GET", "/roles", params={"limit": 10})
        assert result == {"items": []}

    @pytest.mark.asyncio
    async def test_post_delegates(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.request = AsyncMock(return_value={"id": "1"})
        result = await client.post("/roles", json={"name": "test"})
        client.request.assert_called_once_with("POST", "/roles", json_body={"name": "test"})

    @pytest.mark.asyncio
    async def test_patch_delegates(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.request = AsyncMock(return_value={"ok": True})
        await client.patch("/roles/1", json_body={"name": "updated"})
        client.request.assert_called_once_with("PATCH", "/roles/1", json_body={"name": "updated"})

    @pytest.mark.asyncio
    async def test_delete_delegates(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.request = AsyncMock(return_value={})
        await client.delete("/roles/1")
        client.request.assert_called_once_with("DELETE", "/roles/1")


class TestGetAllPages:
    @pytest.mark.asyncio
    async def test_single_page(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.get = AsyncMock(return_value={
            "items": [{"id": "1"}, {"id": "2"}],
            "hasMore": False,
        })
        result = await client.get_all_pages("/roles")
        assert len(result) == 2
        assert client.get.call_count == 1

    @pytest.mark.asyncio
    async def test_multiple_pages(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.get = AsyncMock(side_effect=[
            {"items": [{"id": "1"}], "hasMore": True},
            {"items": [{"id": "2"}], "hasMore": True},
            {"items": [{"id": "3"}], "hasMore": False},
        ])
        result = await client.get_all_pages("/roles")
        assert len(result) == 3
        assert client.get.call_count == 3

    @pytest.mark.asyncio
    async def test_empty_results(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        client.get = AsyncMock(return_value={"items": [], "hasMore": False})
        result = await client.get_all_pages("/roles")
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_max_pages_limit(self):
        client = FusionHTTPClient(base_url="https://oracle.test")
        # Always returns hasMore=True
        client.get = AsyncMock(return_value={"items": [{"id": "x"}], "hasMore": True})
        result = await client.get_all_pages("/roles", max_pages=3)
        assert len(result) == 3
        assert client.get.call_count == 3
