"""
DFSecure — Health API Integration Tests (7.16)
Tests the health endpoints using FastAPI TestClient.
"""
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self, client):
        resp = client.get("/api/dfsecure/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "dfsecure"
        assert "version" in data

    def test_health_has_correlation_id(self, client):
        resp = client.get("/api/dfsecure/health")
        assert "X-Request-ID" in resp.headers

    def test_health_passes_through_request_id(self, client):
        resp = client.get(
            "/api/dfsecure/health",
            headers={"X-Request-ID": "test-id-999"},
        )
        assert resp.headers["X-Request-ID"] == "test-id-999"


class TestMetricsEndpoint:
    def test_metrics_returns_snapshot(self, client):
        resp = client.get("/api/dfsecure/metrics")
        assert resp.status_code == 200
        data = resp.json()
        assert "request_count" in data
        assert "error_count" in data
        assert "avg_duration_ms" in data
        assert "uptime_seconds" in data
        assert "status_counts" in data

    def test_metrics_count_increases(self, client):
        # First request
        resp1 = client.get("/api/dfsecure/metrics")
        count1 = resp1.json()["request_count"]

        # Second request
        resp2 = client.get("/api/dfsecure/metrics")
        count2 = resp2.json()["request_count"]

        assert count2 > count1
