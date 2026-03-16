"""
DFSecure — Middleware Tests (7.14)
Tests for correlation ID, request logging, and metrics middleware.
"""
from src.core.middleware import _MetricsStore, request_id_ctx


class TestMetricsStore:
    def test_initial_state(self):
        m = _MetricsStore()
        assert m.request_count == 0
        assert m.error_count == 0
        assert m.status_counts == {}
        assert m.avg_duration_ms == 0

    def test_snapshot(self):
        m = _MetricsStore()
        m.request_count = 10
        m.error_count = 2
        m.status_counts = {200: 8, 500: 2}
        m.total_duration_ms = 1000.0

        snap = m.snapshot()
        assert snap["request_count"] == 10
        assert snap["error_count"] == 2
        assert snap["avg_duration_ms"] == 100.0
        assert snap["status_counts"][200] == 8
        assert "uptime_seconds" in snap

    def test_avg_duration_zero_requests(self):
        m = _MetricsStore()
        assert m.avg_duration_ms == 0

    def test_uptime_is_positive(self):
        m = _MetricsStore()
        assert m.uptime_seconds >= 0


class TestRequestIdContext:
    def test_default_is_empty(self):
        assert request_id_ctx.get("") == ""

    def test_set_and_get(self):
        token = request_id_ctx.set("test-id-123")
        assert request_id_ctx.get() == "test-id-123"
        request_id_ctx.reset(token)
