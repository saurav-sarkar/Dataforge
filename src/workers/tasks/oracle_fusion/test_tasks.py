"""
Oracle Fusion Loader Celery Tasks - Test Tasks (Phase 1)

Distributed task processing for Oracle Fusion data loading.
This file contains test tasks for Phase 1 verification.

File Location: src/workers/tasks/oracle_fusion/test_tasks.py

Phase 2 & 3 tasks will be in separate files:
- schema_tasks.py (Phase 2)
- validation_tasks.py (Phase 2)
- load_tasks.py (Phase 3)
"""
import logging
from datetime import datetime
from typing import Any, Dict

from celery import Task
from sqlalchemy import text

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db

# Configure logging
logger = logging.getLogger(__name__)


# ========================================
# Custom Task Base Class
# ========================================

class OracleFusionTask(Task):
    """
    Base task class for Oracle Fusion Loader tasks.
    
    Provides common functionality for all Oracle Fusion tasks:
    - Database session management
    - Error handling and logging
    - Retry configuration
    - Performance tracking
    """
    
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3, 'countdown': 5}
    retry_backoff = True
    retry_backoff_max = 600
    retry_jitter = True
    
    def __call__(self, *args, **kwargs):
        """Execute task with performance tracking."""
        start_time = datetime.utcnow()
        
        try:
            result = super().__call__(*args, **kwargs)
            
            # Log successful execution
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.info(
                f"Task {self.name} completed successfully in {duration:.2f}s",
                extra={
                    'task_id': self.request.id,
                    'task_name': self.name,
                    'duration_seconds': duration,
                }
            )
            
            return result
            
        except Exception as exc:
            # Log failed execution
            duration = (datetime.utcnow() - start_time).total_seconds()
            logger.error(
                f"Task {self.name} failed after {duration:.2f}s: {str(exc)}",
                extra={
                    'task_id': self.request.id,
                    'task_name': self.name,
                    'duration_seconds': duration,
                    'error': str(exc),
                },
                exc_info=True
            )
            
            raise
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried."""
        logger.warning(
            f"Task {self.name} retry {self.request.retries}/{self.max_retries}",
            extra={
                'task_id': task_id,
                'task_name': self.name,
                'retry_count': self.request.retries,
                'error': str(exc),
            }
        )
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails after all retries."""
        logger.error(
            f"Task {self.name} failed permanently: {str(exc)}",
            extra={
                'task_id': task_id,
                'task_name': self.name,
                'error': str(exc),
            }
        )


# ========================================
# Test Tasks (Phase 1)
# ========================================

@celery_app.task(
    bind=True,
    base=OracleFusionTask,
    name='oracle_fusion.test_celery'
)
def test_celery(self, message: str = "Hello from Celery!") -> Dict[str, Any]:
    """
    Test task to verify Celery is working correctly.
    
    Args:
        message: Test message
        
    Returns:
        Dict with test results
    """
    logger.info(f"Test task executing: {message}")
    
    return {
        'status': 'success',
        'message': message,
        'task_id': self.request.id,
        'worker': self.request.hostname,
        'timestamp': datetime.utcnow().isoformat(),
    }


@celery_app.task(
    bind=True,
    base=OracleFusionTask,
    name='oracle_fusion.test_database'
)
def test_database(self) -> Dict[str, Any]:
    """
    Test task to verify database connectivity.
    
    Returns:
        Dict with database test results
    """
    logger.info("Testing database connectivity")
    
    try:
        # Get database session
        db = next(get_platform_db())
        
        # Execute simple query
        result = db.execute(text("SELECT 1 as test")).fetchone()
        
        db.close()
        
        return {
            'status': 'success',
            'message': 'Database connection successful',
            'test_result': result[0] if result else None,
            'task_id': self.request.id,
            'timestamp': datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Database test failed: {str(e)}")
        
        return {
            'status': 'error',
            'message': 'Database connection failed',
            'error': str(e),
            'task_id': self.request.id,
            'timestamp': datetime.utcnow().isoformat(),
        }


@celery_app.task(
    bind=True,
    base=OracleFusionTask,
    name='oracle_fusion.test_models'
)
def test_models(self) -> Dict[str, Any]:
    """
    Test task to verify Oracle Fusion models are accessible.
    
    Returns:
        Dict with model test results
    """
    logger.info("Testing Oracle Fusion models")
    
    try:
        from src.models.oracle_fusion_models import (
            OracleFusionEndpoint,
            OracleFusionSchema,
            OracleFusionLoadExecution,
        )
        
        # Get database session
        db = next(get_platform_db())
        
        # Count existing endpoints
        endpoint_count = db.query(OracleFusionEndpoint).count()
        schema_count = db.query(OracleFusionSchema).count()
        execution_count = db.query(OracleFusionLoadExecution).count()
        
        db.close()
        
        return {
            'status': 'success',
            'message': 'Models imported and accessible',
            'endpoint_count': endpoint_count,
            'schema_count': schema_count,
            'execution_count': execution_count,
            'task_id': self.request.id,
            'timestamp': datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        logger.error(f"Model test failed: {str(e)}")
        
        return {
            'status': 'error',
            'message': 'Model test failed',
            'error': str(e),
            'task_id': self.request.id,
            'timestamp': datetime.utcnow().isoformat(),
        }
