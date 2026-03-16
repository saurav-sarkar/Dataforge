"""Schemas for Fusion snapshot extraction orchestration."""

from typing import Optional

from pydantic import BaseModel, ConfigDict


class SnapshotExtractionRequest(BaseModel):
    """Trigger extraction on a snapshot."""

    object_names: Optional[list[str]] = None  # None = all active templates (FULL)
    dfminer_base_url: str = "http://dfminer:8001/api/dfminer"

    model_config = ConfigDict(from_attributes=True)


class SnapshotExtractionResponse(BaseModel):
    """Response after triggering extraction."""

    snapshot_id: str
    celery_task_id: str
    status: str  # "RUNNING"
    total_objects: int
    message: str

    model_config = ConfigDict(from_attributes=True)


class SnapshotExtractionProgress(BaseModel):
    """Progress polling response."""

    snapshot_id: str
    celery_task_id: str
    status: str  # PENDING, RUNNING, SUCCESS, PARTIAL, FAILED
    step: str
    progress: int  # 0-100
    objects_completed: int
    total_objects: int
    current_object: Optional[str] = None
    current_category: Optional[str] = None
    rows_extracted: int
    elapsed_secs: int

    model_config = ConfigDict(from_attributes=True)
