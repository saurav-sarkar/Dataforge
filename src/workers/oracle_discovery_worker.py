"""
Celery task for Oracle Fusion Endpoint Discovery.

Bridges async discovery service into Celery's sync task model.
Runs discovery in a background worker with progress reporting.
"""

import asyncio
import logging
from uuid import UUID

from src.workers.celery_app import celery_app
from src.core.database import db_config

logger = logging.getLogger(__name__)


@celery_app.task(
    name="src.workers.oracle_discovery_worker.execute_discovery_task",
    bind=True,
    max_retries=1,
    default_retry_delay=30,
    queue="discovery",
)
def execute_discovery_task(
    self,
    run_id: str,
    username: str = None,
    password: str = None,
    token: str = None,
):
    """
    Celery task that executes an Oracle discovery run.

    Args:
        run_id: UUID string of the DiscoveryRun
        username: Oracle credentials (encrypted in real usage)
        password: Oracle credentials
        token: Bearer token (alternative to username/password)
    """
    logger.info(f"Starting discovery task for run_id={run_id}")

    # Update Celery task ID on the run record
    db = db_config.PlatformSession()
    try:
        from src.models.discovery_models import DiscoveryRun
        run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
        if run:
            run.celery_task_id = self.request.id
            db.commit()
    except Exception as e:
        logger.warning(f"Could not update celery_task_id: {e}")
    finally:
        db.close()

    # Run the async discovery in a new event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        total = loop.run_until_complete(
            _run_discovery(run_id, username, password, token)
        )
        logger.info(f"Discovery task completed for run_id={run_id}")
        return {
            "run_id": run_id,
            "status": "completed",
            "total_resources": total,
        }
    except Exception as e:
        logger.error(f"Discovery task failed for run_id={run_id}: {e}")
        # Mark run as failed
        db = db_config.PlatformSession()
        try:
            from src.models.discovery_models import DiscoveryRun
            from datetime import datetime, timezone
            run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
            if run and run.status == "in_progress":
                run.status = "failed"
                run.status_message = str(e)
                run.completed_at = datetime.now(timezone.utc)
                db.commit()
        finally:
            db.close()

        raise self.retry(exc=e) if self.request.retries < self.max_retries else None
    finally:
        loop.close()


async def _run_discovery(run_id: str, username, password, token):
    """Async wrapper for the discovery service."""
    from services.oracle_discovery_service import OracleDiscoveryService

    db = db_config.PlatformSession()
    try:
        run = await OracleDiscoveryService.execute_discovery(
            db=db,
            run_id=UUID(run_id),
            username=username,
            password=password,
            token=token,
        )
        # Eagerly load the scalar we need before closing the session
        total = run.total_resources_found if run else 0
        return total
    finally:
        db.close()
