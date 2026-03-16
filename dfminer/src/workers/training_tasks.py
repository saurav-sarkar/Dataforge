"""
DFMiner — Celery Tasks for AI Training Pipeline
Background tasks for schema indexing, saved query extraction,
query history mining, and periodic re-embedding.
"""
import logging

from celery import Task

from src.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _get_session():
    """Create a fresh Platform DB session for the worker task."""
    from src.core.database import SessionLocal
    return SessionLocal()


class TrainingTask(Task):
    """Base task with error handling and DB cleanup."""

    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(
            "DFMiner training task %s failed: %s", task_id, exc, exc_info=einfo
        )

    def on_success(self, retval, task_id, args, kwargs):
        logger.info("DFMiner training task %s completed: %s", task_id, retval)


@celery_app.task(
    bind=True,
    base=TrainingTask,
    name="dfminer.train_schema",
    max_retries=1,
    default_retry_delay=60,
    acks_late=True,
)
def train_schema_task(
    self,
    connection_id: str,
    user_id: str | None = None,
) -> dict:
    """Index schema metadata for a connection into training corpus + embeddings.

    Delegates to TrainingPipelineService.train_from_schema().
    """
    session = _get_session()
    try:
        from src.services.training_pipeline_service import TrainingPipelineService
        svc = TrainingPipelineService(session)
        result = svc.train_from_schema(connection_id, user_id)
        logger.info("train_schema complete for %s: %s", connection_id, result)
        return result
    except Exception as exc:
        logger.error("train_schema failed for %s: %s", connection_id, exc)
        raise self.retry(exc=exc, countdown=120)
    finally:
        session.close()


@celery_app.task(
    bind=True,
    base=TrainingTask,
    name="dfminer.train_saved_queries",
    max_retries=1,
    default_retry_delay=60,
    acks_late=True,
)
def train_saved_queries_task(
    self,
    connection_id: str | None = None,
    user_id: str | None = None,
) -> dict:
    """Extract saved queries and create template training documents.

    Delegates to TrainingPipelineService.train_from_saved_queries().
    """
    session = _get_session()
    try:
        from src.services.training_pipeline_service import TrainingPipelineService
        svc = TrainingPipelineService(session)
        result = svc.train_from_saved_queries(connection_id, user_id)
        logger.info("train_saved_queries complete: %s", result)
        return result
    except Exception as exc:
        logger.error("train_saved_queries failed: %s", exc)
        raise self.retry(exc=exc, countdown=120)
    finally:
        session.close()


@celery_app.task(
    bind=True,
    base=TrainingTask,
    name="dfminer.train_from_history",
    max_retries=1,
    default_retry_delay=60,
    acks_late=True,
)
def train_from_history_task(
    self,
    connection_id: str | None = None,
    min_rating: int = 1,
    user_id: str | None = None,
) -> dict:
    """Mine query history for high-rated queries and create query_pair docs.

    Delegates to TrainingPipelineService.train_from_history().
    """
    session = _get_session()
    try:
        from src.services.training_pipeline_service import TrainingPipelineService
        svc = TrainingPipelineService(session)
        result = svc.train_from_history(connection_id, min_rating, user_id)
        logger.info("train_from_history complete: %s", result)
        return result
    except Exception as exc:
        logger.error("train_from_history failed: %s", exc)
        raise self.retry(exc=exc, countdown=120)
    finally:
        session.close()


@celery_app.task(
    bind=True,
    base=TrainingTask,
    name="dfminer.train_vanna_all",
    max_retries=1,
    default_retry_delay=120,
    acks_late=True,
    soft_time_limit=1800,  # 30 min (119 tables + embeddings)
    time_limit=2000,
)
def train_vanna_all_task(
    self,
    connection_id: str | None = None,
    user_id: str | None = None,
) -> dict:
    """Train Vanna's RAG store from fusion catalog, supplier columns, and query pairs.

    Scheduled daily via Celery Beat at 04:00 UTC. Also callable manually via API.
    """
    session = _get_session()
    try:
        from src.services.training_pipeline_service import TrainingPipelineService
        svc = TrainingPipelineService(session)
        result = svc.train_vanna_from_schema(connection_id, user_id)
        logger.info("train_vanna_all complete: %s", result)
        return result
    except Exception as exc:
        logger.error("train_vanna_all failed: %s", exc)
        raise self.retry(exc=exc, countdown=300)
    finally:
        session.close()


@celery_app.task(
    bind=True,
    base=TrainingTask,
    name="dfminer.reembed_all",
    max_retries=1,
    default_retry_delay=300,
    acks_late=True,
    soft_time_limit=1800,  # 30 min soft limit for large corpus
    time_limit=2000,
)
def reembed_all_task(self) -> dict:
    """Re-generate embeddings for all approved training corpus documents.

    Scheduled weekly via Celery Beat. Also callable manually via API.
    """
    session = _get_session()
    try:
        from src.services.training_pipeline_service import TrainingPipelineService
        svc = TrainingPipelineService(session)
        result = svc.reembed_all()
        logger.info("reembed_all complete: %s", result)
        return result
    except Exception as exc:
        logger.error("reembed_all failed: %s", exc)
        raise self.retry(exc=exc, countdown=600)
    finally:
        session.close()
