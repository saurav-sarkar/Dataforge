"""
File Promotion Celery Task — promote qualified files to source tables asynchronously.

Architecture: follows same pattern as profiling/qualification_tasks.py
"""
import logging
import time
from typing import Optional

from celery import Task
from celery.utils.log import get_task_logger

from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)


class PromotionTask(Task):
    """Base task with callback support for promotion."""

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Promotion task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Promotion task {task_id} failed: {exc}")


@celery_app.task(
    bind=True,
    base=PromotionTask,
    name='promotion.promote_file',
    max_retries=2,
    default_retry_delay=30,
)
def promote_file_task(
    self,
    promotion_id: str,
    file_id: str,
    project_id: str,
    entity_name: str,
    table_name_override: Optional[str] = None,
    version: str = 'v1',
    promoted_by: str = 'admin',
):
    """
    Async promotion — called when user clicks 'Promote'.
    Opens both DB sessions, calls FilePromotionService.execute_promotion()
    on the existing record created by the endpoint.
    """
    logger.info(f"Starting promotion task for file {file_id}, promotion {promotion_id}")

    try:
        from uuid import UUID
        from src.core.database import db_config
        from services.file_promotion_service import FilePromotionService

        db = next(db_config.get_platform_session())
        clientdata_db = next(db_config.get_client_data_session())

        try:
            # Milestone: task received
            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'initializing',
                    'progress': 0,
                    'rows_loaded': 0,
                    'total_rows': 0,
                    'elapsed_secs': 0,
                    'estimated_remaining_secs': 0,
                }
            )

            start_time = time.time()

            def on_progress(loaded_rows: int, total_rows: int):
                elapsed = time.time() - start_time
                rate = loaded_rows / elapsed if elapsed > 0 else 0
                remaining = int((total_rows - loaded_rows) / rate) if rate > 0 else 0
                # Map data loading to 10-90% range
                pct = int((loaded_rows / total_rows) * 80) + 10 if total_rows > 0 else 10
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'step': 'loading_data',
                        'progress': min(pct, 90),
                        'rows_loaded': loaded_rows,
                        'total_rows': total_rows,
                        'elapsed_secs': int(elapsed),
                        'estimated_remaining_secs': remaining,
                    }
                )

            # Milestone: schema extraction
            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'extracting_schema',
                    'progress': 5,
                    'rows_loaded': 0,
                    'total_rows': 0,
                    'elapsed_secs': int(time.time() - start_time),
                    'estimated_remaining_secs': 0,
                }
            )

            svc = FilePromotionService(db, clientdata_db)
            promotion = svc.execute_promotion(
                promotion_id=UUID(promotion_id),
                entity_name=entity_name,
                table_name_override=table_name_override,
                version=version,
                on_progress=on_progress,
            )

            # Milestone: registering
            self.update_state(
                state='PROGRESS',
                meta={
                    'step': 'registering',
                    'progress': 95,
                    'rows_loaded': promotion.row_count or 0,
                    'total_rows': promotion.row_count or 0,
                    'elapsed_secs': int(time.time() - start_time),
                    'estimated_remaining_secs': 0,
                }
            )

            result = {
                'status': promotion.promotion_status.upper(),
                'file_id': file_id,
                'promotion_id': str(promotion.id),
                'source_table_name': promotion.source_table_name,
                'row_count': promotion.row_count,
                'column_count': promotion.column_count,
                'duration_secs': promotion.promotion_duration_secs,
            }

            # Fire notification
            if promotion.promotion_status == 'completed':
                try:
                    from services.notification_helpers import notify_task_completed
                    notify_task_completed(
                        db,
                        task_type='file_promotion',
                        task_id=self.request.id,
                        result_summary=(
                            f"Source table '{promotion.source_table_name}' created "
                            f"with {promotion.row_count} rows, {promotion.column_count} columns."
                        ),
                        user_id=promoted_by,
                        project_id=project_id,
                        file_id=file_id,
                        filename=promotion.original_filename,
                    )
                except Exception as notify_err:
                    logger.warning(f"Notification failed: {notify_err}")
            else:
                try:
                    from services.notification_helpers import notify_task_failed
                    notify_task_failed(
                        db,
                        task_type='file_promotion',
                        task_id=self.request.id,
                        error_message=promotion.error_message or 'Unknown error',
                        user_id=promoted_by,
                        project_id=project_id,
                        file_id=file_id,
                        filename=promotion.original_filename,
                    )
                except Exception as notify_err:
                    logger.warning(f"Notification failed: {notify_err}")

            logger.info(f"Promotion task completed: {result}")
            return result

        finally:
            clientdata_db.close()
            db.close()

    except Exception as e:
        logger.error(f"Error in promotion task: {e}", exc_info=True)

        # Only retry on transient errors (DB/connection), not business logic errors
        is_transient = not isinstance(e, (ValueError, TypeError, KeyError))
        if is_transient and self.request.retries < self.max_retries:
            logger.info(f"Retrying promotion task (attempt {self.request.retries + 1})")
            raise self.retry(exc=e)

        # Final failure — reset promotion_status so user can retry
        try:
            from src.core.database import db_config
            from src.models.file_model import FileCatalog
            from src.models.file_promotion_model import FilePromotion

            cleanup_db = next(db_config.get_platform_session())
            try:
                file_rec = cleanup_db.query(FileCatalog).filter(
                    FileCatalog.file_id == file_id
                ).first()
                if file_rec and file_rec.promotion_status == 'in_progress':
                    file_rec.promotion_status = 'failed'

                promo_rec = cleanup_db.query(FilePromotion).filter(
                    FilePromotion.id == promotion_id,
                    FilePromotion.promotion_status == 'in_progress',
                ).first()
                if promo_rec:
                    promo_rec.promotion_status = 'failed'
                    promo_rec.error_message = str(e)

                cleanup_db.commit()
            finally:
                cleanup_db.close()
        except Exception as cleanup_err:
            logger.error(f"Failed to reset promotion_status: {cleanup_err}")

        raise
