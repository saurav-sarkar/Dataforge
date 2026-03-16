"""
Oracle Load Execution Celery Task — Phase 5B + Phase 4 Enhancements

Celery task that wraps LoadExecutionService to POST
load table rows to Oracle Fusion and capture responses.

Enhancements (Phase 4):
- Celery PROGRESS state updates for real-time frontend polling
- Cancellation polling — task checks execution status and stops if cancelled
- Uses PayloadBuilderService (via LoadExecutionService) for nested payloads

Uses the modern OracleHTTPClient + OracleAuthHandler stack.
"""
import logging
from datetime import datetime
from typing import Dict, Any
from uuid import UUID

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db, get_client_data_db

logger = logging.getLogger(__name__)


@celery_app.task(
    name='oracle_fusion.load_execution.execute_oracle_load',
    bind=True,
    max_retries=1,
    soft_time_limit=7200,   # 2 hours
    time_limit=7500,
    acks_late=True,
    track_started=True,
)
def execute_oracle_load_task(
    self,
    execution_id: str,
    batch_size: int = 50,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Execute Oracle POST load for all pending rows in a load table.

    This task:
    1. Reads pending rows from the load table (Client Data DB)
    2. Builds nested POST payloads (PayloadBuilderService — dynamic, entity-agnostic)
    3. POSTs each row to the configured Oracle Fusion endpoint
    4. Captures the response and populates reference tables
    5. Reports progress via Celery state updates (for frontend polling)
    6. Checks for cancellation between records
    7. Saves audit details per record (Platform DB)
    """
    logger.info(f"Starting Oracle load execution: {execution_id}")

    platform_db = next(get_platform_db())
    clientdata_db = next(get_client_data_db())

    try:
        from services.load_execution_service import LoadExecutionService

        service = LoadExecutionService(platform_db, clientdata_db)

        # Store celery task ID and mark as running
        execution = service.get_execution(UUID(execution_id))
        if execution:
            execution.celery_task_id = self.request.id
            execution.status = "running"
            platform_db.commit()

        # Progress callback — sends Celery PROGRESS state updates
        def on_progress(records_processed: int, total: int, status: str):
            pct = int((records_processed / total) * 100) if total > 0 else 0
            self.update_state(
                state='PROGRESS',
                meta={
                    'execution_id': execution_id,
                    'records_processed': records_processed,
                    'total_records': total,
                    'progress_percent': pct,
                    'status': status,
                },
            )

        # Run the load with progress reporting
        result = service.execute_load(
            execution_id=UUID(execution_id),
            batch_size=batch_size,
            dry_run=dry_run,
            progress_callback=on_progress,
        )

        logger.info(
            f"Oracle load execution completed: {execution_id}",
            extra={
                "status": result.get("status"),
                "succeeded": result.get("records_succeeded"),
                "failed": result.get("records_failed"),
            },
        )
        return result

    except Exception as e:
        logger.error(f"Oracle load execution failed: {execution_id} — {e}")

        # Mark execution as failed
        try:
            from src.models.oracle_fusion_models import OracleFusionLoadExecution
            execution = platform_db.query(OracleFusionLoadExecution).filter(
                OracleFusionLoadExecution.id == UUID(execution_id)
            ).first()
            if execution and execution.status not in ("completed", "completed_with_errors"):
                execution.status = "failed"
                execution.error_summary = {"error": str(e)}
                execution.completed_at = datetime.utcnow()
                platform_db.commit()
        except Exception:
            pass

        return {
            "execution_id": execution_id,
            "status": "failed",
            "error": str(e),
        }

    finally:
        platform_db.close()
        clientdata_db.close()
