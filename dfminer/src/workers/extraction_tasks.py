"""
DFMiner -- Source Extraction Celery Task
Background task for extracting data from source systems.
"""
from __future__ import annotations

import logging
import time
from typing import Any

from src.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="dfminer.extract_source_table",
    max_retries=1,
    default_retry_delay=30,
    acks_late=True,
    time_limit=1800,  # 30 min hard limit
    soft_time_limit=1500,  # 25 min soft limit
)
def extract_source_table_task(
    self,
    extraction_job_id: str,
    connector_id: str,
    project_id: str,
    entity_type_id: str | None,
    entity_code: str,
    user_id: str,
    extraction_query: str | None = None,
    source_object: str | None = None,
    extraction_filters: dict | None = None,
    seed_pack_mapping_id: str | None = None,
    table_name_override: str | None = None,
    max_rows: int | None = None,
) -> dict[str, Any]:
    """
    Background extraction task.

    1. Load extraction job record
    2. Delegate to SourceExtractionService
    3. Emit SSE events for progress
    4. Return result dict
    """
    from src.core.database import SessionLocal, ClientDataSessionLocal
    from src.models.extraction_job import DFMinerExtractionJob
    from src.services.source_extraction_service import SourceExtractionService

    db = SessionLocal()
    clientdata_db = ClientDataSessionLocal()

    try:
        # Mark job as running
        job = db.query(DFMinerExtractionJob).filter(
            DFMinerExtractionJob.id == extraction_job_id
        ).first()
        if not job:
            logger.error("Extraction job %s not found", extraction_job_id)
            return {"status": "failed", "error": "Job not found"}

        job.status = "running"
        job.celery_task_id = self.request.id
        job.progress_pct = 0
        job.progress_detail = "Starting extraction"
        db.commit()

        # SSE progress callback
        def on_progress(pct: int, detail: str) -> None:
            _emit_sse_event(user_id, extraction_job_id, pct, detail)

        # Run extraction (pass existing_job_id so service reuses this job)
        svc = SourceExtractionService(db, clientdata_db)
        result = svc.extract_to_source_table(
            connector_id=connector_id,
            project_id=project_id,
            entity_type_id=entity_type_id,
            entity_code=entity_code,
            user_id=user_id,
            extraction_query=extraction_query,
            source_object=source_object,
            extraction_filters=extraction_filters,
            seed_pack_mapping_id=seed_pack_mapping_id,
            table_name_override=table_name_override,
            max_rows=max_rows,
            on_progress=on_progress,
            existing_job_id=extraction_job_id,
        )

        db.commit()
        clientdata_db.commit()

        # Final SSE event
        _emit_sse_event(
            user_id, extraction_job_id, 100,
            f"Completed: {result.get('row_count', 0)} rows in {result.get('table_name', '')}",
        )

        logger.info(
            "Extraction task completed: job=%s table=%s rows=%d",
            extraction_job_id,
            result.get("table_name", ""),
            result.get("row_count", 0),
        )

        return {
            "status": "completed",
            "job_id": extraction_job_id,
            "table_name": result.get("table_name"),
            "row_count": result.get("row_count"),
            "duration_ms": result.get("duration_ms"),
        }

    except Exception as e:
        logger.error("Extraction task failed: job=%s error=%s", extraction_job_id, e)

        try:
            job = db.query(DFMinerExtractionJob).filter(
                DFMinerExtractionJob.id == extraction_job_id
            ).first()
            if job and job.status not in ("completed", "cancelled"):
                job.status = "failed"
                job.error_message = str(e)[:2000]
                job.progress_detail = f"Failed: {str(e)[:200]}"
                db.commit()
        except Exception:
            db.rollback()

        _emit_sse_event(
            user_id, extraction_job_id, -1,
            f"Failed: {str(e)[:200]}",
        )

        return {
            "status": "failed",
            "job_id": extraction_job_id,
            "error": str(e),
        }

    finally:
        db.close()
        clientdata_db.close()


def _emit_sse_event(
    user_id: str,
    job_id: str,
    progress_pct: int,
    detail: str,
) -> None:
    """Emit an SSE event via Redis pub/sub (best-effort)."""
    try:
        from src.core.event_bus import publish_event
        publish_event(user_id, {
            "type": "extraction_progress",
            "job_id": job_id,
            "progress_pct": progress_pct,
            "detail": detail,
        })
    except Exception:
        pass  # SSE is best-effort, don't fail the task
