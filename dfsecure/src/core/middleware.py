"""
DFSecure — Middleware (7.7, 7.8, 7.9)
- Request correlation IDs (X-Request-ID)
- Structured JSON logging
- Request metrics collection
"""
import logging
import time
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)

# Context variable for correlation ID — accessible from any async code
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """
    7.8 — Inject X-Request-ID on every request.
    Uses incoming header if present, otherwise generates a UUID4.
    """

    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_ctx.set(rid)
        try:
            response: Response = await call_next(request)
            response.headers["X-Request-ID"] = rid
            return response
        finally:
            request_id_ctx.reset(token)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    7.7 — Structured request/response logging.
    Logs method, path, status, duration for every request.
    """

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response: Response = await call_next(request)
        duration_ms = round((time.time() - start) * 1000, 1)

        # Skip noisy health probes from structured logs
        path = request.url.path
        if path in ("/api/dfsecure/health", "/api/dfsecure/metrics"):
            return response

        rid = request_id_ctx.get("")
        logger.info(
            "request",
            extra={
                "method": request.method,
                "path": path,
                "status": response.status_code,
                "duration_ms": duration_ms,
                "request_id": rid,
                "client_ip": request.client.host if request.client else "",
            },
        )
        return response


# ── Metrics Collector (7.9) ──────────────────────────────────────────────────

class _MetricsStore:
    """Simple in-memory metrics for /metrics endpoint."""

    def __init__(self):
        self.request_count: int = 0
        self.error_count: int = 0
        self.status_counts: dict[int, int] = {}
        self.total_duration_ms: float = 0
        self._start_time: float = time.time()

    @property
    def uptime_seconds(self) -> int:
        return int(time.time() - self._start_time)

    @property
    def avg_duration_ms(self) -> float:
        if self.request_count == 0:
            return 0
        return round(self.total_duration_ms / self.request_count, 2)

    def snapshot(self) -> dict:
        return {
            "request_count": self.request_count,
            "error_count": self.error_count,
            "status_counts": dict(self.status_counts),
            "avg_duration_ms": self.avg_duration_ms,
            "uptime_seconds": self.uptime_seconds,
        }


metrics = _MetricsStore()


class MetricsMiddleware(BaseHTTPMiddleware):
    """7.9 — Collect request metrics (count, errors, latency)."""

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response: Response = await call_next(request)
        duration_ms = (time.time() - start) * 1000

        metrics.request_count += 1
        metrics.total_duration_ms += duration_ms

        code = response.status_code
        metrics.status_counts[code] = metrics.status_counts.get(code, 0) + 1
        if code >= 500:
            metrics.error_count += 1

        return response
