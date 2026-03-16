"""
Qualification Celery Tasks — Profile + Score files asynchronously.

Architecture:
- Celery task receives file_id, delegates to ProfilingService & QualificationScoringService
- Task manages Celery lifecycle (status updates, retries)
- Services handle all business logic and persistence
"""
import asyncio
import logging
from typing import Optional, Dict, Any, List
from uuid import UUID

from celery import Task
from celery.utils.log import get_task_logger

from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)


class CallbackTask(Task):
    """Base task with callback support."""

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Task {task_id} failed: {exc}")


def run_async(coro):
    """Helper to run async code in sync context."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@celery_app.task(
    bind=True,
    base=CallbackTask,
    name='profiling.qualify_file',
    max_retries=2,
    default_retry_delay=60
)
def qualify_file_task(
    self,
    file_id: str,
    entity_type_id: Optional[str] = None,
    project_id: Optional[str] = None,
    load_method: Optional[str] = None,
):
    """
    Profile and score a single file.

    Steps:
    1. Run EDA profiling (ProfilingService)
    2. Run qualification scoring (QualificationScoringService)
    3. Return summary result
    """
    logger.info(f"Starting qualification task for file {file_id}")

    try:
        from src.core.database import db_config
        from services.profiling_service import ProfilingService
        from services.qualification_scoring_service import QualificationScoringService

        db = next(db_config.get_platform_session())
        clientdata_db = next(db_config.get_client_data_session())

        try:
            # Step 1: Profiling
            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'profiling',
                    'progress': 0,
                    'status': 'Running EDA profiling...',
                }
            )

            profiling_svc = ProfilingService(db, clientdata_db=clientdata_db)
            profile = profiling_svc.run_profiling(
                file_id=UUID(file_id),
                entity_type_id=entity_type_id,
                project_id=project_id,
            )

            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'profiling_complete',
                    'progress': 50,
                    'status': 'Profiling complete. Running scoring...',
                    'row_count': profile.row_count,
                    'column_count': profile.column_count,
                }
            )

            # Step 2: Scoring
            scoring_svc = QualificationScoringService(db)
            score = scoring_svc.score_file(UUID(file_id), load_method=load_method)

            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'scoring_complete',
                    'progress': 90,
                    'status': 'Scoring complete.',
                }
            )

            result = {
                'status': 'SUCCESS',
                'file_id': file_id,
                'profile_id': str(profile.id),
                'score_id': str(score.id),
                'readiness_score': float(score.readiness_score) if score.readiness_score else 0,
                'confidence_score': float(score.confidence_score) if score.confidence_score else 0,
                'decision': score.decision,
                'hard_blocks': len(score.hard_blocks or []),
                'issues_created': score.issues_created_count or 0,
            }

            logger.info(
                f"Qualification completed for file {file_id}: "
                f"decision={score.decision}, readiness={score.readiness_score}"
            )
            return result

        finally:
            clientdata_db.close()
            db.close()

    except Exception as e:
        logger.error(f"Error in qualification task: {e}", exc_info=True)

        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task (attempt {self.request.retries + 1})")
            raise self.retry(exc=e)

        # Final failure — reset qualification_status so user can retry
        try:
            from src.core.database import db_config
            cleanup_db = next(db_config.get_platform_session())
            try:
                from src.models.file_model import FileCatalog
                file_rec = cleanup_db.query(FileCatalog).filter(
                    FileCatalog.file_id == file_id
                ).first()
                if file_rec and file_rec.qualification_status == 'running':
                    file_rec.qualification_status = 'failed'
                    cleanup_db.commit()
                    logger.info(f"Reset qualification_status to 'failed' for file {file_id}")
            finally:
                cleanup_db.close()
        except Exception as cleanup_err:
            logger.error(f"Failed to reset qualification_status: {cleanup_err}")

        raise


@celery_app.task(name='profiling.qualify_batch')
def qualify_batch_task(
    file_ids: List[str],
    entity_type_id: Optional[str] = None,
    project_id: Optional[str] = None,
    load_method: Optional[str] = None,
):
    """
    Queue qualification tasks for multiple files.

    Returns summary of queued tasks.
    """
    logger.info(f"Starting batch qualification for {len(file_ids)} files")

    results = {
        'total': len(file_ids),
        'queued': 0,
        'failed': 0,
        'tasks': [],
    }

    for fid in file_ids:
        try:
            task = qualify_file_task.delay(
                file_id=fid,
                entity_type_id=entity_type_id,
                project_id=project_id,
                load_method=load_method,
            )
            results['queued'] += 1
            results['tasks'].append({
                'file_id': fid,
                'task_id': task.id,
                'status': 'QUEUED',
            })
        except Exception as e:
            logger.error(f"Error queuing task for file {fid}: {e}")
            results['failed'] += 1
            results['tasks'].append({
                'file_id': fid,
                'status': 'FAILED',
                'error': str(e),
            })

    return results
