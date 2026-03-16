"""
DFMiner — Celery Beat Task: Schema Cache Refresh
Periodically refreshes schema caches for all active connections.
Scheduled via Celery Beat (default: every 24 hours).
"""
import logging

from src.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="dfminer.refresh_all_schemas", bind=True, max_retries=1)
def refresh_all_schemas_task(self) -> dict:
    """
    Refresh schema caches for all active DFMiner connections.

    This task runs on the Celery Beat schedule (default: every 24 hours).
    It iterates over all active connections and refreshes their table cache
    from the curated Fusion catalog (no BIP call needed for table lists).
    """
    from sqlalchemy.orm import Session
    from src.core.database import SessionLocal
    from src.models.connection import DFMinerConnection
    from src.services.schema_cache import schema_cache
    from src.services.fusion_catalog import get_catalog_tables

    db: Session = SessionLocal()
    refreshed = 0
    errors = 0

    try:
        connections = (
            db.query(DFMinerConnection)
            .filter(DFMinerConnection.is_active.is_(True))
            .all()
        )

        if not connections:
            logger.info("No active connections — skipping schema refresh")
            return {"refreshed": 0, "errors": 0, "total": 0}

        # Get the catalog tables once (same for all connections)
        catalog = get_catalog_tables()
        tables = [
            {
                "table_name": entry["table_name"],
                "table_type": entry["table_type"],
                "num_rows": entry.get("num_rows"),
                "module": entry.get("module"),
            }
            for entry in catalog
        ]

        for conn in connections:
            try:
                schema_cache.invalidate(conn.id)
                schema_cache.put_tables(conn.id, tables)
                refreshed += 1
                logger.debug("Refreshed schema cache for connection %s", conn.id)
            except Exception as e:
                errors += 1
                logger.warning(
                    "Failed to refresh schema for connection %s: %s",
                    conn.id, e,
                )

        logger.info(
            "Schema cache refresh complete: %d refreshed, %d errors, %d total",
            refreshed, errors, len(connections),
        )

        return {
            "refreshed": refreshed,
            "errors": errors,
            "total": len(connections),
            "table_count": len(tables),
        }

    except Exception as e:
        logger.error("Schema cache refresh task failed: %s", e)
        raise self.retry(exc=e, countdown=300)  # Retry in 5 min
    finally:
        db.close()
