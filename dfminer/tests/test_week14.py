"""
Week 14 Tests — Proxy, OAuth2, MFA (TOTP)
"""
import time
from unittest.mock import patch, MagicMock

import pytest

# ═══════════════════════════════════════════════════════════════════════════════
# Test Proxy Handler
# ═══════════════════════════════════════════════════════════════════════════════

class TestProxyHandler:
    """Test proxy configuration resolution and session application."""

    def test_resolve_no_proxy(self):
        from src.services.proxy_handler import resolve_proxy_config
        with patch("src.services.proxy_handler.settings") as mock_settings:
            mock_settings.PROXY_URL = ""
            result = resolve_proxy_config()
            assert result is None

    def test_resolve_per_connection_proxy(self):
        from src.services.proxy_handler import resolve_proxy_config
        with patch("src.services.proxy_handler.decrypt_value", return_value="user123"):
            result = resolve_proxy_config(
                proxy_url="http://proxy.corp:8080",
                proxy_username_encrypted="enc_user",
                proxy_no_verify_ssl=True,
            )
            assert result is not None
            assert result.url == "http://proxy.corp:8080"
            assert result.username == "user123"
            assert result.no_verify_ssl is True

    def test_resolve_global_proxy_fallback(self):
        from src.services.proxy_handler import resolve_proxy_config
        with patch("src.services.proxy_handler.settings") as mock_settings:
            mock_settings.PROXY_URL = "http://global-proxy:3128"
            mock_settings.PROXY_USERNAME = "admin"
            mock_settings.PROXY_PASSWORD = "secret"
            mock_settings.PROXY_NO_VERIFY_SSL = False
            result = resolve_proxy_config()
            assert result is not None
            assert result.url == "http://global-proxy:3128"
            assert result.username == "admin"

    def test_per_connection_overrides_global(self):
        from src.services.proxy_handler import resolve_proxy_config
        with patch("src.services.proxy_handler.settings") as mock_settings:
            mock_settings.PROXY_URL = "http://global:3128"
            with patch("src.services.proxy_handler.decrypt_value", return_value=""):
                result = resolve_proxy_config(proxy_url="http://local:8080")
                assert result.url == "http://local:8080"

    def test_apply_proxy_to_session(self):
        import requests
        from src.services.proxy_handler import apply_proxy_to_session, ProxyConfig
        session = requests.Session()
        proxy = ProxyConfig(url="http://proxy:8080", no_verify_ssl=True)
        apply_proxy_to_session(session, proxy)
        assert "http" in session.proxies
        assert "https" in session.proxies
        assert session.verify is False

    def test_apply_proxy_none_is_noop(self):
        import requests
        from src.services.proxy_handler import apply_proxy_to_session
        session = requests.Session()
        result = apply_proxy_to_session(session, None)
        assert result is session
        assert not session.proxies

    def test_proxy_with_auth_in_url(self):
        import requests
        from src.services.proxy_handler import apply_proxy_to_session, ProxyConfig
        proxy = ProxyConfig(url="http://proxy:8080", username="user", password="pass")
        session = requests.Session()
        apply_proxy_to_session(session, proxy)
        assert "user:pass@" in session.proxies.get("http", "")

    def test_test_proxy_connectivity_failure(self):
        from src.services.proxy_handler import test_proxy_connectivity, ProxyConfig
        proxy = ProxyConfig(url="http://nonexistent-proxy:9999")
        result = test_proxy_connectivity(proxy, target_url="http://localhost:1")
        assert result["success"] is False
        assert "failed" in result["message"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# Test OAuth2 Handler
# ═══════════════════════════════════════════════════════════════════════════════

class TestOAuth2Handler:
    """Test OAuth2 Client Credentials token exchange."""

    @patch("src.services.oauth_handler.decrypt_value")
    @patch("src.services.oauth_handler.requests.Session")
    def test_exchange_success(self, mock_session_cls, mock_decrypt):
        from src.services.oauth_handler import exchange_client_credentials
        mock_decrypt.side_effect = lambda x: f"decrypted_{x}"
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "access_token": "tok_abc123",
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "openid",
        }
        mock_session_cls.return_value.post.return_value = mock_resp

        token = exchange_client_credentials(
            token_url="https://idp.example.com/oauth/token",
            client_id_encrypted="enc_id",
            client_secret_encrypted="enc_secret",
            scope="openid",
        )
        assert token.access_token == "tok_abc123"
        assert token.token_type == "Bearer"
        assert token.expires_at > time.time()

    @patch("src.services.oauth_handler.decrypt_value")
    @patch("src.services.oauth_handler.requests.Session")
    def test_exchange_401_rejected(self, mock_session_cls, mock_decrypt):
        from src.services.oauth_handler import exchange_client_credentials
        from src.services.bip_adapter import BIPAuthError
        mock_decrypt.side_effect = lambda x: f"decrypted_{x}"
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_session_cls.return_value.post.return_value = mock_resp

        with pytest.raises(BIPAuthError, match="rejected"):
            exchange_client_credentials(
                token_url="https://idp.example.com/oauth/token",
                client_id_encrypted="enc_id",
                client_secret_encrypted="enc_secret",
            )

    @patch("src.services.oauth_handler.decrypt_value", return_value="")
    def test_exchange_missing_credentials(self, mock_decrypt):
        from src.services.oauth_handler import exchange_client_credentials
        from src.services.bip_adapter import BIPAuthError
        with pytest.raises(BIPAuthError, match="not configured"):
            exchange_client_credentials(
                token_url="https://idp.example.com/oauth/token",
                client_id_encrypted="",
                client_secret_encrypted="",
            )

    def test_build_oauth_auth_header(self):
        from src.services.oauth_handler import build_oauth_auth_header, OAuthToken
        token = OAuthToken(access_token="abc123", token_type="Bearer", expires_at=time.time() + 3600)
        assert build_oauth_auth_header(token) == "Bearer abc123"

    def test_is_token_expired(self):
        from src.services.oauth_handler import is_token_expired, OAuthToken
        expired = OAuthToken(access_token="x", token_type="Bearer", expires_at=time.time() - 10)
        valid = OAuthToken(access_token="y", token_type="Bearer", expires_at=time.time() + 3600)
        assert is_token_expired(expired) is True
        assert is_token_expired(valid) is False

    @patch("src.services.oauth_handler.decrypt_value")
    @patch("src.services.oauth_handler.requests.Session")
    def test_exchange_with_proxy(self, mock_session_cls, mock_decrypt):
        from src.services.oauth_handler import exchange_client_credentials
        from src.services.proxy_handler import ProxyConfig
        mock_decrypt.side_effect = lambda x: f"decrypted_{x}"
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "access_token": "tok_proxy",
            "token_type": "Bearer",
            "expires_in": 1800,
        }
        mock_session_cls.return_value.post.return_value = mock_resp

        proxy = ProxyConfig(url="http://proxy:8080")
        token = exchange_client_credentials(
            token_url="https://idp.example.com/oauth/token",
            client_id_encrypted="enc_id",
            client_secret_encrypted="enc_secret",
            proxy=proxy,
        )
        assert token.access_token == "tok_proxy"


# ═══════════════════════════════════════════════════════════════════════════════
# Test MFA Handler
# ═══════════════════════════════════════════════════════════════════════════════

class TestMFAHandler:
    """Test TOTP MFA generation and verification."""

    def test_generate_secret(self):
        from src.services.mfa_handler import generate_mfa_secret
        secret = generate_mfa_secret()
        assert len(secret) == 32  # pyotp default base32 length
        assert secret.isalnum()

    def test_provisioning_uri(self):
        from src.services.mfa_handler import generate_mfa_secret, get_provisioning_uri
        secret = generate_mfa_secret()
        uri = get_provisioning_uri(secret, "admin", "DEV_Pod")
        assert uri.startswith("otpauth://totp/")
        assert "DFMiner" in uri
        assert "admin" in uri
        assert "DEV_Pod" in uri
        assert f"secret={secret}" in uri

    @patch("src.services.mfa_handler.decrypt_value")
    def test_verify_valid_code(self, mock_decrypt):
        import pyotp
        from src.services.mfa_handler import verify_totp_code
        secret = pyotp.random_base32()
        mock_decrypt.return_value = secret
        totp = pyotp.TOTP(secret)
        code = totp.now()
        assert verify_totp_code("encrypted_secret", code) is True

    @patch("src.services.mfa_handler.decrypt_value")
    def test_verify_invalid_code(self, mock_decrypt):
        import pyotp
        from src.services.mfa_handler import verify_totp_code
        secret = pyotp.random_base32()
        mock_decrypt.return_value = secret
        assert verify_totp_code("encrypted_secret", "000000") is False

    def test_verify_no_secret(self):
        from src.services.mfa_handler import verify_totp_code
        assert verify_totp_code("", "123456") is False

    def test_verify_wrong_length_code(self):
        from src.services.mfa_handler import verify_totp_code
        assert verify_totp_code("enc_secret", "12345") is False
        assert verify_totp_code("enc_secret", "") is False

    @patch("src.services.mfa_handler.encrypt_value", return_value="encrypted")
    def test_encrypt_mfa_secret(self, mock_encrypt):
        from src.services.mfa_handler import encrypt_mfa_secret
        result = encrypt_mfa_secret("JBSWY3DPEHPK3PXP")
        assert result == "encrypted"
        mock_encrypt.assert_called_once_with("JBSWY3DPEHPK3PXP")


# ═══════════════════════════════════════════════════════════════════════════════
# Test Session Manager (OAuth token caching)
# ═══════════════════════════════════════════════════════════════════════════════

class TestSessionManagerOAuth:
    """Test BIPSessionManager with OAuth Bearer token type."""

    def test_put_and_get_bearer_token(self):
        from src.services.bip_session import BIPSessionManager
        mgr = BIPSessionManager()
        expires = time.time() + 3600
        mgr.put("conn-1", "Bearer abc", "https://pod.oracle.com", "admin",
                token_type="bearer", expires_at=expires)
        assert mgr.get("conn-1") == "Bearer abc"

    def test_bearer_token_expired(self):
        from src.services.bip_session import BIPSessionManager
        mgr = BIPSessionManager()
        mgr.put("conn-2", "Bearer old", "https://pod.oracle.com", "admin",
                token_type="bearer", expires_at=time.time() - 10)
        assert mgr.get("conn-2") is None

    def test_basic_token_uses_session_ttl(self):
        from src.services.bip_session import BIPSessionManager
        mgr = BIPSessionManager()
        mgr.put("conn-3", "Basic xyz", "https://pod.oracle.com", "admin")
        assert mgr.get("conn-3") == "Basic xyz"

    def test_invalidate_clears_token(self):
        from src.services.bip_session import BIPSessionManager
        mgr = BIPSessionManager()
        mgr.put("conn-4", "Bearer tok", "https://pod.oracle.com", "admin",
                token_type="bearer", expires_at=time.time() + 3600)
        mgr.invalidate("conn-4")
        assert mgr.get("conn-4") is None


# ═══════════════════════════════════════════════════════════════════════════════
# Test BIP Adapter Proxy Threading
# ═══════════════════════════════════════════════════════════════════════════════

class TestBIPAdapterProxy:
    """Test that proxy parameter is threaded through BIP adapter functions."""

    def test_create_session_with_proxy(self):
        from src.services.bip_adapter import _create_session
        from src.services.proxy_handler import ProxyConfig
        proxy = ProxyConfig(url="http://proxy:8080", no_verify_ssl=True)
        session = _create_session(proxy=proxy)
        assert "http" in session.proxies
        assert session.verify is False

    def test_create_session_without_proxy(self):
        from src.services.bip_adapter import _create_session
        session = _create_session()
        assert not session.proxies
        assert session.verify is True  # default


# ═══════════════════════════════════════════════════════════════════════════════
# Test Connection Schema Updates
# ═══════════════════════════════════════════════════════════════════════════════

class TestConnectionSchemas:
    """Test updated connection schemas with proxy/OAuth/MFA fields."""

    def test_connection_response_new_fields(self):
        from src.schemas.connection import ConnectionResponse
        resp = ConnectionResponse(
            id="test-id", name="Test", description=None,
            pod_url="https://pod.oracle.com",
            environment="DEV", username="admin", auth_type="BASIC",
            api_base_path=None, rest_api_version=None, oracle_config_id=None,
            query_timeout_seconds=300, max_rows=100000,
            project_id=None, is_active=True,
            last_tested_at=None, last_test_status=None, last_test_message=None,
            created_at="2026-01-01T00:00:00", updated_at="2026-01-01T00:00:00",
            created_by=None,
            # New fields
            proxy_url="http://proxy:8080", proxy_no_verify_ssl=False,
            has_proxy_auth=True,
            oauth_token_url=None, oauth_scope=None, has_oauth_credentials=False,
            mfa_enabled=True,
        )
        assert resp.proxy_url == "http://proxy:8080"
        assert resp.has_proxy_auth is True
        assert resp.mfa_enabled is True

    def test_proxy_config_input(self):
        from src.schemas.connection import ProxyConfigInput
        cfg = ProxyConfigInput(proxy_url="http://proxy:8080", proxy_no_verify_ssl=True)
        assert cfg.proxy_url == "http://proxy:8080"
        assert cfg.proxy_no_verify_ssl is True

    def test_oauth_config_input(self):
        from src.schemas.connection import OAuthConfigInput
        cfg = OAuthConfigInput(
            oauth_client_id="my-client",
            oauth_client_secret="secret123",
            oauth_token_url="https://idp.example.com/oauth/token",
            oauth_scope="openid profile",
        )
        assert cfg.oauth_token_url == "https://idp.example.com/oauth/token"

    def test_mfa_verify_request_validation(self):
        from src.schemas.connection import MFAVerifyRequest
        req = MFAVerifyRequest(code="123456")
        assert req.code == "123456"

    def test_mfa_verify_request_rejects_non_digit(self):
        from src.schemas.connection import MFAVerifyRequest
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            MFAVerifyRequest(code="abcdef")

    def test_connection_update_with_proxy(self):
        from src.schemas.connection import ConnectionUpdate, ProxyConfigInput
        update = ConnectionUpdate(
            proxy=ProxyConfigInput(proxy_url="http://newproxy:8080"),
            mfa_enabled=True,
        )
        assert update.proxy.proxy_url == "http://newproxy:8080"
        assert update.mfa_enabled is True


# ═══════════════════════════════════════════════════════════════════════════════
# Test Migration
# ═══════════════════════════════════════════════════════════════════════════════

class TestMigration:
    """Verify migration file structure."""

    def test_migration_chain(self):
        import importlib
        mod = importlib.import_module("migrations.versions.20260226_0006_add_proxy_oauth_mfa_columns")
        assert mod.revision == "20260226_0006_add_proxy_oauth_mfa_columns"
        assert mod.down_revision == "20260226_0005_add_is_shared_to_saved_queries"
        assert callable(mod.upgrade)
        assert callable(mod.downgrade)

    def test_config_proxy_settings(self):
        from src.core.config import Settings
        s = Settings()
        assert hasattr(s, "PROXY_URL")
        assert hasattr(s, "PROXY_USERNAME")
        assert hasattr(s, "PROXY_PASSWORD")
        assert hasattr(s, "PROXY_NO_VERIFY_SSL")
