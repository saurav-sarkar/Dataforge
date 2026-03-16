"""
Data Cleaning Celery Tasks
==========================

Async tasks for data cleaning operations.
Uses existing celery_app from src.workers.celery_app

🔧 REFACTORED (2026-01-20): Now delegates file I/O to DataCleaningOrchestrator

Architecture:
- Celery task: Receives file_id, delegates to Orchestrator
- Orchestrator: Handles file retrieval, cleaning, storage, audit
- Task: Manages Celery lifecycle (status updates, retries)

This separation ensures:
1. Tasks are lightweight and focused
2. File I/O is centralized in service layer
3. Easier testing and maintenance
4. Proper governance and audit

Author: DataForge AI
Date: 2026-01-15
Updated: 2026-01-20
Location: src/workers/tasks/data_cleaning/cleaning_tasks.py
"""

from celery import Task
from celery.utils.log import get_task_logger
from typing import Dict, Any, Optional, List
from uuid import UUID
import asyncio
from datetime import datetime

# Import existing Celery app
from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)


class CallbackTask(Task):
    """Base task with callback support"""
    
    def on_success(self, retval, task_id, args, kwargs):
        """Success callback"""
        logger.info(f"Task {task_id} completed successfully")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Failure callback"""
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
    name='data_cleaning.clean_dataset',
    max_retries=3,
    default_retry_delay=60
)
def clean_dataset_task(
    self,
    file_id: str,
    entity_type: str = "CUSTOMER",
    project_id: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None
):
    """
    Async task to clean a dataset.
    
    🔧 REFACTORED: Now delegates to DataCleaningOrchestrator which handles:
    - File retrieval from MinIO
    - Data cleaning via rules engine
    - Storing cleaned results
    - Updating file catalog status
    
    Args:
        file_id: UUID of file in file_catalog
        entity_type: Entity type (CUSTOMER, SUPPLIER, EMPLOYEE, ADDRESS)
        project_id: Optional project ID for scoped rules
        config: Optional configuration overrides
    
    Returns:
        Dictionary with cleaning results
    """
    logger.info(
        f"Starting data cleaning task for file {file_id}, "
        f"entity_type={entity_type}"
    )
    
    try:
        # Import here to avoid circular imports and ensure fresh session
        from src.core.database import db_config
        from services.data_cleaning_orchestrator import DataCleaningOrchestrator
        
        # Create database session
        db = next(db_config.get_platform_session())
        
        try:
            # Update task state to PROGRESS
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': 0,
                    'total': 0,
                    'percentage': 0.0,
                    'status': 'Initializing...'
                }
            )
            
            # Progress callback for Celery state updates
            def progress_callback(progress_info):
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'current': progress_info.get('current', 0),
                        'total': progress_info.get('total', 0),
                        'percentage': progress_info.get('percentage', 0.0),
                        'current_rule': progress_info.get('current_rule'),
                        'status': progress_info.get('status', 'Processing...')
                    }
                )
            
            # Create orchestrator and execute cleaning
            orchestrator = DataCleaningOrchestrator(db)
            
            # Run async orchestrator in sync context
            result = run_async(
                orchestrator.execute_cleaning(
                    file_id=UUID(file_id),
                    entity_type=entity_type,
                    project_id=UUID(project_id) if project_id else None,
                    executed_by="CELERY_WORKER",
                    progress_callback=progress_callback,
                    use_celery=False  # Already in Celery, don't re-queue
                )
            )
            
            if result['status'] == 'FAILED':
                raise Exception(result.get('error', 'Unknown error'))
            
            logger.info(
                f"Cleaning task completed for file {file_id}: "
                f"{result['records_processed']} records processed"
            )
            
            return result
            
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"Error in cleaning task: {e}", exc_info=True)
        
        # Retry logic for transient errors
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task (attempt {self.request.retries + 1})")
            raise self.retry(exc=e)
        
        raise


@celery_app.task(name='data_cleaning.batch_clean_files')
def batch_clean_files_task(
    file_ids: List[str],
    entity_type: str = "CUSTOMER",
    project_id: Optional[str] = None
):
    """
    Clean multiple files in batch.
    
    Queues individual cleaning tasks for each file.
    
    Args:
        file_ids: List of file IDs
        entity_type: Entity type
        project_id: Optional project ID
    
    Returns:
        Summary of batch operation
    """
    logger.info(f"Starting batch cleaning for {len(file_ids)} files")
    
    results = {
        'total': len(file_ids),
        'succeeded': 0,
        'failed': 0,
        'results': []
    }
    
    for file_id in file_ids:
        try:
            # Queue individual task
            task = clean_dataset_task.delay(
                file_id=file_id,
                entity_type=entity_type,
                project_id=project_id
            )
            
            results['results'].append({
                'file_id': file_id,
                'task_id': task.id,
                'status': 'QUEUED'
            })
            
        except Exception as e:
            logger.error(f"Error queuing task for file {file_id}: {e}")
            results['failed'] += 1
            results['results'].append({
                'file_id': file_id,
                'status': 'FAILED',
                'error': str(e)
            })
    
    return results


@celery_app.task(name='data_cleaning.cleanup_old_files')
def cleanup_old_cleaned_files_task(days_old: int = 30):
    """
    Clean up old cleaned files from MinIO.
    
    Args:
        days_old: Delete files older than this many days
    """
    logger.info(f"Cleaning up files older than {days_old} days")
    
    # TODO: Implement cleanup logic
    # - List files in cleaned/ prefix
    # - Check last_modified date
    # - Delete files older than threshold
    
    return {
        'status': 'SUCCESS',
        'files_deleted': 0
    }


@celery_app.task(
    bind=True,
    name='data_cleaning.clean_with_callback',
    max_retries=3
)
def clean_with_callback_task(
    self,
    file_id: str,
    entity_type: str = "CUSTOMER",
    callback_url: Optional[str] = None
):
    """
    Clean dataset and optionally call webhook on completion.
    
    Args:
        file_id: File ID to clean
        entity_type: Entity type
        callback_url: Optional webhook URL to call on completion
    
    Returns:
        Cleaning results
    """
    # Execute cleaning using the main task
    result = clean_dataset_task(
        file_id=file_id,
        entity_type=entity_type
    )
    
    # Call webhook if provided
    if callback_url and result.get('status') == 'SUCCESS':
        try:
            import requests
            requests.post(
                callback_url,
                json={
                    'event': 'DATA_CLEANING_COMPLETE',
                    'file_id': file_id,
                    'result': result
                },
                timeout=30
            )
            logger.info(f"Callback sent to {callback_url}")
        except Exception as e:
            logger.warning(f"Failed to send callback: {e}")
    
    return result
