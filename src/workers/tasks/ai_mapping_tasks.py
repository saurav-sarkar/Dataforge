"""
AI Mapping Celery Tasks (Phase 5B — Week 21)

Asynchronous bulk AI suggestion generation for all unmapped target fields.

Location: src/workers/tasks/ai_mapping_tasks.py
"""
import asyncio
import logging
from typing import Optional

from src.workers.celery_app import celery_app
from src.core.database import db_config

logger = logging.getLogger(__name__)


@celery_app.task(
    name='ai_mapping.bulk_suggest',
    bind=True,
    max_retries=2,
    soft_time_limit=1800,  # 30 minutes
    time_limit=1900,
    acks_late=True,
)
def bulk_suggest_task(
    self,
    mapping_id: str,
    model: str = "claude-sonnet-4-20250514",
    include_low_confidence: bool = False,
    batch_size: int = 10,
):
    """
    Generate AI suggestions for all unmapped target fields in batches.

    Progress reported via self.update_state() for polling.
    """
    logger.info(
        "Starting bulk suggest task",
        extra={"mapping_id": mapping_id, "model": model, "batch_size": batch_size},
    )

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        result = loop.run_until_complete(
            _bulk_suggest_async(self, mapping_id, model, include_low_confidence, batch_size)
        )
        return result
    except Exception as e:
        logger.error(f"Bulk suggest task failed: {e}", extra={"mapping_id": mapping_id})
        raise
    finally:
        loop.close()


async def _bulk_suggest_async(
    task,
    mapping_id: str,
    model: str,
    include_low_confidence: bool,
    batch_size: int,
):
    """Async implementation of bulk suggest."""
    from services.ai_mapping_service import AIMappingService
    from src.models.table_registry_clientdata_models import (
        SourceToLoadMapping,
        FieldMappingDetail,
        LoadTableDefinition,
    )

    # Get sync DB sessions
    db_gen = db_config.get_platform_session()
    db = next(db_gen)

    cdb_gen = db_config.get_client_data_session()
    clientdata_db = next(cdb_gen)

    try:
        # Load mapping and determine unmapped fields
        mapping = clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()

        if not mapping:
            return {"error": f"Mapping {mapping_id} not found", "total": 0, "suggested": 0}

        # Get target fields from load table
        load_table = clientdata_db.query(LoadTableDefinition).filter(
            LoadTableDefinition.id == mapping.load_table_id
        ).first()

        if not load_table or not load_table.column_definitions:
            return {"error": "Load table or columns not found", "total": 0, "suggested": 0}

        # Get all target field names
        all_targets = [
            col.get("name", col.get("column_name", ""))
            for col in load_table.column_definitions
            if isinstance(col, dict)
        ]

        # Get already-mapped fields
        mapped_fields = clientdata_db.query(FieldMappingDetail.target_field_name).filter(
            FieldMappingDetail.table_mapping_id == mapping_id,
            FieldMappingDetail.is_mapped.is_(True),
        ).all()
        mapped_set = {f[0] for f in mapped_fields}

        # Unmapped targets
        unmapped = [f for f in all_targets if f not in mapped_set]

        if not unmapped:
            return {
                "mapping_id": mapping_id,
                "total": len(all_targets),
                "suggested": 0,
                "message": "All target fields are already mapped.",
            }

        total = len(unmapped)
        suggested = 0
        errors = 0

        # Process in batches
        service = AIMappingService(db, clientdata_db)

        for i in range(0, total, batch_size):
            batch = unmapped[i : i + batch_size]
            current = min(i + batch_size, total)
            percent = round(current / total * 100, 1)

            task.update_state(
                state="PROGRESS",
                meta={
                    "current": current,
                    "total": total,
                    "percent": percent,
                    "batch": i // batch_size + 1,
                },
            )

            try:
                result = await service.suggest_for_mapping(
                    mapping_id=mapping_id,
                    target_fields=batch,
                    model=model,
                    include_low_confidence=include_low_confidence,
                )
                suggested += result.get("total_suggestions", 0)
            except Exception as e:
                logger.warning(
                    f"Batch {i // batch_size + 1} failed: {e}",
                    extra={"mapping_id": mapping_id},
                )
                errors += 1

        return {
            "mapping_id": mapping_id,
            "total": total,
            "suggested": suggested,
            "errors": errors,
            "message": f"Processed {total} unmapped fields in {(total + batch_size - 1) // batch_size} batches.",
        }

    finally:
        # Clean up sessions
        try:
            db.close()
            next(db_gen, None)
        except Exception:
            pass
        try:
            clientdata_db.close()
            next(cdb_gen, None)
        except Exception:
            pass
