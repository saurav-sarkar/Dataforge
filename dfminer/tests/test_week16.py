"""
DFMiner — Week 16 Tests
Performance optimizations, configuration, API structure, and load test infrastructure.
"""
from __future__ import annotations

import importlib
import threading
from unittest.mock import patch, MagicMock

import pytest


# ─── 16.1 Configuration Tests ───────────────────────────────────────────────


class TestSettings:
    """Verify new settings have correct defaults and types."""

    def test_version_is_1_0_0(self):
        from src.core.config import settings
        assert settings.APP_VERSION == "1.0.0"

    def test_db_pool_size_default(self):
        from src.core.config import settings
        assert settings.DB_POOL_SIZE == 5
        assert settings.DB_MAX_OVERFLOW == 10
        assert settings.DB_POOL_TIMEOUT == 30
        assert settings.CLIENTDATA_DB_POOL_SIZE == 3

    def test_http_pool_defaults(self):
        from src.core.config import settings
        assert settings.HTTP_POOL_CONNECTIONS == 10
        assert settings.HTTP_POOL_MAXSIZE == 20

    def test_uvicorn_workers_default(self):
        from src.core.config import settings
        assert settings.UVICORN_WORKERS == 2

    def test_gzip_minimum_size_default(self):
        from src.core.config import settings
        assert settings.GZIP_MINIMUM_SIZE == 1000

    @patch.dict("os.environ", {"DFMINER_DB_POOL_SIZE": "20"})
    def test_db_pool_size_from_env(self):
        # Settings class attributes use os.getenv() at class-definition time.
        # Reload the module to re-evaluate them with patched env.
        import src.core.config as cfg_mod
        importlib.reload(cfg_mod)
        try:
            assert cfg_mod.Settings.DB_POOL_SIZE == 20
        finally:
            importlib.reload(cfg_mod)

    @patch.dict("os.environ", {"DFMINER_HTTP_POOL_CONNECTIONS": "50"})
    def test_http_pool_from_env(self):
        import src.core.config as cfg_mod
        importlib.reload(cfg_mod)
        try:
            assert cfg_mod.Settings.HTTP_POOL_CONNECTIONS == 50
        finally:
            importlib.reload(cfg_mod)

    @patch.dict("os.environ", {"DFMINER_UVICORN_WORKERS": "4"})
    def test_uvicorn_workers_from_env(self):
        import src.core.config as cfg_mod
        importlib.reload(cfg_mod)
        try:
            assert cfg_mod.Settings.UVICORN_WORKERS == 4
        finally:
            importlib.reload(cfg_mod)


# ─── 16.2 HTTP Session Pool Tests ───────────────────────────────────────────


class TestHTTPSessionPool:
    """Verify session pooling reuses sessions and is thread-safe."""

    def setup_method(self):
        from src.services import bip_adapter
        # Clear pool between tests
        bip_adapter._session_pool.clear()

    def test_pooled_session_returns_same_instance(self):
        from src.services.bip_adapter import _get_pooled_session
        s1 = _get_pooled_session()
        s2 = _get_pooled_session()
        assert s1 is s2

    def test_different_proxy_gets_different_session(self):
        from src.services.bip_adapter import _get_pooled_session
        from src.services.proxy_handler import ProxyConfig

        s_default = _get_pooled_session(proxy=None)
        proxy = ProxyConfig(url="http://proxy:8080")
        s_proxy = _get_pooled_session(proxy=proxy)

        assert s_default is not s_proxy

    def test_session_has_correct_user_agent(self):
        from src.services.bip_adapter import _get_pooled_session
        session = _get_pooled_session()
        assert "DFMiner/1.0.0" in session.headers.get("User-Agent", "")

    def test_session_has_retry_adapter(self):
        from src.services.bip_adapter import _get_pooled_session
        session = _get_pooled_session()
        adapter = session.get_adapter("https://example.com")
        assert adapter.max_retries.total == 3

    def test_pool_connections_config(self):
        from src.services.bip_adapter import _get_pooled_session
        session = _get_pooled_session()
        adapter = session.get_adapter("https://example.com")
        from src.core.config import settings
        assert adapter._pool_connections == settings.HTTP_POOL_CONNECTIONS
        assert adapter._pool_maxsize == settings.HTTP_POOL_MAXSIZE

    def test_thread_safety(self):
        """Multiple threads requesting sessions should all get the same instance."""
        from src.services.bip_adapter import _get_pooled_session
        sessions = []
        errors = []

        def get_session():
            try:
                s = _get_pooled_session()
                sessions.append(id(s))
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=get_session) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors
        assert len(set(sessions)) == 1  # All threads got the same session


# ─── 16.3 GZip Middleware Tests ──────────────────────────────────────────────


class TestGZipMiddleware:
    """Verify GZip middleware is configured on the app."""

    def test_gzip_middleware_present(self):
        from main import app
        middleware_types = [type(m).__name__ for m in app.user_middleware]
        # FastAPI stores middleware specs, GZipMiddleware should be in the list
        assert any("GZip" in str(m) for m in app.user_middleware)

    def test_cors_middleware_present(self):
        from main import app
        assert any("CORS" in str(m) for m in app.user_middleware)


# ─── 16.4 OpenAPI Tags Tests ────────────────────────────────────────────────


class TestOpenAPITags:
    """Verify OpenAPI metadata and tag definitions."""

    def test_app_version_in_openapi(self):
        from main import app
        assert app.version == "1.0.0"

    def test_openapi_tags_defined(self):
        from main import OPENAPI_TAGS
        tag_names = [t["name"] for t in OPENAPI_TAGS]
        expected = [
            "health", "connections", "queries", "schema",
            "saved-queries", "export", "audit", "admin",
            "ai", "auth", "bip-setup", "projects", "events",
        ]
        for tag in expected:
            assert tag in tag_names, f"Missing OpenAPI tag: {tag}"

    def test_all_tags_have_descriptions(self):
        from main import OPENAPI_TAGS
        for tag in OPENAPI_TAGS:
            assert "description" in tag, f"Tag {tag['name']} missing description"
            assert len(tag["description"]) > 10, f"Tag {tag['name']} has too short a description"

    def test_openapi_docs_urls(self):
        from main import app
        assert app.docs_url == "/api/dfminer/docs"
        assert app.redoc_url == "/api/dfminer/redoc"
        assert app.openapi_url == "/api/dfminer/openapi.json"

    def test_openapi_description_non_empty(self):
        from main import app
        assert "Unearth Your Fusion Data" in app.description


# ─── 16.5 Database Pool Configuration Tests ─────────────────────────────────


class TestDatabasePool:
    """Verify database engines use configurable pool settings."""

    def test_platform_engine_pool_size(self):
        from src.core.database import engine
        assert engine.pool.size() >= 1  # Pool is created

    def test_client_engine_pool_size(self):
        from src.core.database import clientdata_engine
        assert clientdata_engine.pool.size() >= 1


# ─── 16.6 Performance Utilities Tests ───────────────────────────────────────


class TestPerfUtilities:
    """Verify perf.py timing utilities work correctly."""

    def test_perf_timer_logs(self, caplog):
        import logging
        from src.core.perf import perf_timer

        with caplog.at_level(logging.INFO, logger="dfminer.perf"):
            with perf_timer("test_op"):
                pass
        assert any("PERF test_op" in r.message for r in caplog.records)

    def test_timed_decorator_sync(self, caplog):
        import logging
        from src.core.perf import timed

        @timed("test_sync")
        def my_func():
            return 42

        with caplog.at_level(logging.INFO, logger="dfminer.perf"):
            result = my_func()

        assert result == 42
        assert any("PERF test_sync" in r.message for r in caplog.records)

    def test_timed_decorator_error(self, caplog):
        import logging
        from src.core.perf import timed

        @timed("test_error")
        def failing_func():
            raise ValueError("boom")

        with caplog.at_level(logging.INFO, logger="dfminer.perf"):
            with pytest.raises(ValueError):
                failing_func()

        assert any("error" in r.message for r in caplog.records)


# ─── 16.7 Load Test Module Tests ────────────────────────────────────────────


class TestLoadTestModule:
    """Verify the load test script structure (not execution)."""

    def test_import_load_test(self):
        import tests.load_test as lt
        assert hasattr(lt, "run_load_test")
        assert hasattr(lt, "LoadTestReport")
        assert hasattr(lt, "SCENARIOS")

    def test_load_test_report_tracking(self):
        from tests.load_test import LoadTestReport, RequestResult

        report = LoadTestReport()
        report.add(RequestResult("GET /health", "GET", 200, 10.5))
        report.add(RequestResult("GET /health", "GET", 200, 15.2))
        report.add(RequestResult("GET /health", "GET", 500, 100.0, "server error"))

        assert report.total_requests == 3
        assert report.successful == 2
        assert report.failed == 1
        assert len(report.results_by_endpoint["GET /health"]) == 3
        assert "GET /health:500" in report.errors

    def test_scenarios_count(self):
        from tests.load_test import SCENARIOS
        assert len(SCENARIOS) >= 8


# ─── 16.8 Router Structure Tests ────────────────────────────────────────────


class TestRouterStructure:
    """Verify all endpoint routers are mounted."""

    def test_all_routers_included(self):
        from main import app
        routes = [r.path for r in app.routes if hasattr(r, "path")]
        # Check key endpoints exist
        assert any("/health" in r for r in routes)
        assert any("/connections" in r for r in routes)
        assert any("/execute" in r for r in routes)

    def test_endpoint_count(self):
        from main import app
        api_routes = [
            r for r in app.routes
            if hasattr(r, "path") and r.path.startswith("/api/dfminer")
        ]
        # Should have 30+ endpoint routes (connections, queries, admin, etc.)
        assert len(api_routes) >= 25, f"Only found {len(api_routes)} API routes"
