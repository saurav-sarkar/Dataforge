"""
DFSecure — Health check schemas.
"""
from typing import Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class HealthDetailedResponse(HealthResponse):
    database: str
    redis: Optional[str] = None
    celery_worker: Optional[str] = None
    celery_broker: Optional[str] = None
    uptime_seconds: Optional[int] = None
