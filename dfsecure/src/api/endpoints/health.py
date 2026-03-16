"""
DFSecure — Health Check Endpoint (7.6)
Deep health checks: DB, Redis PING, Celery workers, uptime.
"""
import logging
import time

import redis
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.database import get_db
from src.schemas.health import HealthResponse, HealthDetailedResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)

_start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        service="dfsecure",
        version=settings.APP_VERSION,
    )


@router.get("/health/detailed", response_model=HealthDetailedResponse)
async def health_detailed(db: Session = Depends(get_db)):
    # Database check
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    # Redis check (7.6)
    redis_status = "unknown"
    try:
        r = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD or None,
            db=settings.REDIS_CACHE_DB,
            socket_timeout=3,
        )
        if r.ping():
            redis_status = "connected"
        else:
            redis_status = "no_response"
        r.close()
    except Exception as e:
        logger.debug("Redis health check failed: %s", e)
        redis_status = "disconnected"

    # Celery check
    worker_status = "unknown"
    broker_status = "unknown"
    try:
        from src.workers.celery_app import celery_app
        broker_status = "configured"

        inspect = celery_app.control.inspect(timeout=2.0)
        ping_result = inspect.ping()
        if ping_result:
            worker_status = f"online ({len(ping_result)} worker(s))"
        else:
            worker_status = "offline"
    except Exception as e:
        logger.debug("Celery health check failed: %s", e)
        worker_status = "unavailable"
        broker_status = "unavailable"

    # Overall status
    overall = "ok"
    if db_status != "connected":
        overall = "degraded"
    if redis_status != "connected":
        overall = "degraded"

    return HealthDetailedResponse(
        status=overall,
        service="dfsecure",
        version=settings.APP_VERSION,
        database=db_status,
        redis=redis_status,
        celery_worker=worker_status,
        celery_broker=broker_status,
        uptime_seconds=int(time.time() - _start_time),
    )


@router.get("/metrics", tags=["health"])
async def metrics_endpoint():
    """7.9 — In-memory request metrics snapshot."""
    from src.core.middleware import metrics
    return metrics.snapshot()
