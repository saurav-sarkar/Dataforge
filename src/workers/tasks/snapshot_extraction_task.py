"""
Celery task for Fusion snapshot extraction.

Phase 7 of Reference Data Framework.
Wraps SnapshotExtractionService with progress reporting and error handling.
Follows the same pattern as rule_execution_tasks.py.
"""

import time
from typing import Any, Dict, List, Optional

from celery import Task
from celery.utils.log import get_task_logger

from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)


class SnapshotExtractionTask(Task):
    """Base task with callback support for snapshot extraction."""

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Snapshot extraction task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Snapshot extraction task {task_id} failed: {exc}")


def _build_meta(**kwargs) -> Dict[str, Any]:
    """Build progress meta dict with defaults."""
    return {
        "step": kwargs.get("step", "initializing"),
        "progress": kwargs.get("progress", 0),
        "objects_completed": kwargs.get("objects_completed", 0),
        "total_objects": kwargs.get("total_objects", 0),
        "current_object": kwargs.get("current_object"),
        "current_category": kwargs.get("current_category"),
        "rows_extracted": kwargs.get("rows_extracted", 0),
        "elapsed_secs": kwargs.get("elapsed_secs", 0),
    }


@celery_app.task(
    bind=True,
    base=SnapshotExtractionTask,
    name='snapshot_extraction.extract_fusion_snapshot',
    max_retries=2,
    default_retry_delay=120,
)
def extract_fusion_snapshot_task(
    self,
    snapshot_id: str,
    object_names: Optional[List[str]] = None,
    dfminer_base_url: str = "http://dfminer:8001/api/dfminer",
    extracted_by: str = 'admin',
):
    """
    Async Fusion reference data extraction.

    Creates DB sessions, runs SnapshotExtractionService, reports progress.
    Called when user triggers extraction via POST /fusion-references/snapshots/{id}/extract.
    """
    logger.info(
        f"Starting snapshot extraction task for snapshot={snapshot_id}, "
        f"objects={object_names or 'ALL'}, by={extracted_by}"
    )

    self.update_state(state='PROGRESS', meta=_build_meta(step='initializing'))

    try:
        from src.core.database import db_config
        from services.snapshot_extraction_service import SnapshotExtractionService

        platform_db = next(db_config.get_platform_session())
        clientdata_db = next(db_config.get_client_data_session())

        try:
            def on_progress(info: Dict[str, Any]):
                """Forward progress dict to Celery state."""
                self.update_state(state='PROGRESS', meta=_build_meta(**info))

            service = SnapshotExtractionService(platform_db, clientdata_db)
            result = service.extract_snapshot(
                snapshot_id=snapshot_id,
                object_names=object_names,
                dfminer_base_url=dfminer_base_url,
                progress_callback=on_progress,
            )

            logger.info(
                f"Snapshot extraction complete: "
                f"{result.get('rows_extracted', 0)} rows in {result.get('elapsed_secs', 0)}s"
            )
            return result

        finally:
            clientdata_db.close()
            platform_db.close()

    except Exception as exc:
        logger.exception(f"Snapshot extraction task failed: {exc}")

        # Attempt to mark snapshot as FAILED
        try:
            from src.core.database import db_config
            from services.fusion_snapshot_service import FusionSnapshotService

            cdb = next(db_config.get_client_data_session())
            try:
                svc = FusionSnapshotService(cdb)
                svc.update_snapshot_status(
                    snapshot_id, "FAILED",
                    error_message=f"Task error: {str(exc)[:500]}",
                )
                cdb.commit()
            finally:
                cdb.close()
        except Exception:
            logger.warning("Failed to mark snapshot as FAILED after task error")

        raise
