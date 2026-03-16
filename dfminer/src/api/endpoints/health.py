"""
DFMiner — Health Check Endpoint
"""
import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.database import get_db
from src.schemas.health import HealthResponse, HealthDetailedResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        service="dfminer",
        version=settings.APP_VERSION,
    )


@router.get("/health/detailed", response_model=HealthDetailedResponse)
async def health_detailed(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    # Check Celery worker availability
    worker_status = "unknown"
    broker_status = "unknown"
    try:
        from src.workers.celery_app import celery_app
        broker_status = "configured"

        # Quick ping — timeout 2s to avoid blocking health check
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

    overall = "ok"
    if db_status != "connected":
        overall = "degraded"

    return HealthDetailedResponse(
        status=overall,
        service="dfminer",
        version=settings.APP_VERSION,
        database=db_status,
        celery_worker=worker_status,
        celery_broker=broker_status,
    )
