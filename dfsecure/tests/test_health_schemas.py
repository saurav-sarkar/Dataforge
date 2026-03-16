"""
DFSecure — Health Schema Tests (7.14)
"""
from src.schemas.health import HealthResponse, HealthDetailedResponse


class TestHealthResponse:
    def test_basic(self):
        r = HealthResponse(status="ok", service="dfsecure", version="1.0.0")
        assert r.status == "ok"
        assert r.service == "dfsecure"

    def test_serialization(self):
        r = HealthResponse(status="ok", service="dfsecure", version="1.0.0")
        d = r.model_dump()
        assert d["status"] == "ok"


class TestHealthDetailedResponse:
    def test_full_response(self):
        r = HealthDetailedResponse(
            status="ok",
            service="dfsecure",
            version="1.0.0",
            database="connected",
            redis="connected",
            celery_worker="online (1 worker(s))",
            celery_broker="configured",
            uptime_seconds=3600,
        )
        assert r.database == "connected"
        assert r.redis == "connected"
        assert r.uptime_seconds == 3600

    def test_optional_fields(self):
        r = HealthDetailedResponse(
            status="degraded",
            service="dfsecure",
            version="1.0.0",
            database="disconnected",
        )
        assert r.redis is None
        assert r.celery_worker is None
        assert r.uptime_seconds is None
