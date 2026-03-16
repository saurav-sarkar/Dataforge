"""
Oracle Load Orchestration Celery Task — Phase 6

Celery task that wraps LoadOrchestrationService to execute a multi-endpoint
load sequence respecting parent-child dependencies.

Flow:
1. Iterate through dependency levels (level 0 = parents, level 1 = children, etc.)
2. For each level:
   a. Execute all endpoints in the level (load POST to Oracle)
   b. After level completes: inject parent Oracle IDs into child load tables
3. Report progress via Celery PROGRESS state for real-time frontend polling
"""
import logging
from datetime import datetime
from typing import Dict, Any, List
from uuid import UUID

from src.workers.celery_app import celery_app
from src.core.database import get_platform_db, get_client_data_db

logger = logging.getLogger(__name__)


@celery_app.task(
    name='oracle_fusion.orchestration.orchestrate_entity_load',
    bind=True,
    max_retries=0,
    soft_time_limit=14400,   # 4 hours
    time_limit=15000,
    acks_late=True,
    track_started=True,
)
def orchestrate_entity_load_task(
    self,
    orchestration_id: str,
    project_id: str,
    levels: List[List[Dict[str, Any]]],
    execution_mode: str = "serial",
    batch_size: int = 50,
    dry_run: bool = False,
    user_id: str = "system",
) -> Dict[str, Any]:
    """
    Execute an orchestrated multi-endpoint load.

    Processes dependency levels sequentially:
    - Level 0 (parents): Execute all parent endpoint loads
    - Level 1 (children): Inject parent Oracle IDs → execute child loads
    - Level N: Continue down the hierarchy
    """
    logger.info(
        f"Starting orchestration {orchestration_id}: "
        f"{len(levels)} levels, project={project_id}, dry_run={dry_run}"
    )

    platform_db = next(get_platform_db())
    clientdata_db = next(get_client_data_db())

    started_at = datetime.utcnow().isoformat()
    entity_statuses: List[Dict[str, Any]] = []
    completed_entities = 0
    failed_entities = 0
    total_entities = sum(len(level) for level in levels)

    try:
        from services.load_orchestration_service import LoadOrchestrationService
        service = LoadOrchestrationService(platform_db, clientdata_db)

        for level_idx, level in enumerate(levels):
            # Report progress
            self.update_state(
                state='PROGRESS',
                meta={
                    'orchestration_id': orchestration_id,
                    'project_id': project_id,
                    'status': 'running',
                    'current_level': level_idx,
                    'total_levels': len(levels),
                    'total_entities': total_entities,
                    'completed_entities': completed_entities,
                    'failed_entities': failed_entities,
                    'entity_statuses': entity_statuses,
                    'started_at': started_at,
                    'message': f"Executing level {level_idx} ({len(level)} endpoint(s))",
                },
            )

            # If this is level 1+ (children), inject parent Oracle IDs first
            if level_idx > 0 and not dry_run:
                try:
                    updated = service.inject_parent_ids_for_level(
                        parent_results=entity_statuses,
                        child_level=level,
                    )
                    logger.info(
                        f"Level {level_idx}: Injected {updated} parent Oracle IDs"
                    )
                except Exception as inject_err:
                    logger.error(
                        f"Level {level_idx}: Parent ID injection failed: {inject_err}"
                    )
                    # Continue — some children may still have parent IDs from
                    # previous runs or manual injection

            # Execute all endpoints in this level
            level_results = service.execute_level(
                level=level,
                project_id=UUID(project_id),
                execution_mode=execution_mode,
                batch_size=batch_size,
                dry_run=dry_run,
                user_id=user_id,
            )

            # Track results
            for result in level_results:
                entity_statuses.append({
                    "endpoint_id": result["endpoint_id"],
                    "endpoint_name": result["endpoint_name"],
                    "execution_id": result.get("execution_id"),
                    "status": result.get("status", "unknown"),
                    "records_succeeded": result.get("records_succeeded", 0),
                    "records_failed": result.get("records_failed", 0),
                    "total_records": result.get("total_records", 0),
                    "level": level_idx,
                    "error": result.get("error"),
                })

                if result.get("status") in ("completed", "completed_with_errors"):
                    completed_entities += 1
                elif result.get("status") == "failed":
                    failed_entities += 1
                else:
                    completed_entities += 1  # dry_run validated counts as completed

            # Progress update after level
            self.update_state(
                state='PROGRESS',
                meta={
                    'orchestration_id': orchestration_id,
                    'project_id': project_id,
                    'status': 'running',
                    'current_level': level_idx + 1,
                    'total_levels': len(levels),
                    'total_entities': total_entities,
                    'completed_entities': completed_entities,
                    'failed_entities': failed_entities,
                    'entity_statuses': entity_statuses,
                    'started_at': started_at,
                    'message': f"Level {level_idx} complete",
                },
            )

        # Final status
        completed_at = datetime.utcnow().isoformat()
        if failed_entities == 0:
            status = "completed"
        elif completed_entities > 0:
            status = "completed_with_errors"
        else:
            status = "failed"

        logger.info(
            f"Orchestration {orchestration_id} finished: {status} "
            f"({completed_entities} succeeded, {failed_entities} failed)"
        )

        return {
            "orchestration_id": orchestration_id,
            "project_id": project_id,
            "status": status,
            "total_entities": total_entities,
            "total_levels": len(levels),
            "completed_entities": completed_entities,
            "failed_entities": failed_entities,
            "entity_statuses": entity_statuses,
            "started_at": started_at,
            "completed_at": completed_at,
            "dry_run": dry_run,
        }

    except Exception as e:
        logger.error(f"Orchestration {orchestration_id} failed: {e}")
        return {
            "orchestration_id": orchestration_id,
            "project_id": project_id,
            "status": "failed",
            "error": str(e),
            "total_entities": total_entities,
            "total_levels": len(levels),
            "completed_entities": completed_entities,
            "failed_entities": failed_entities,
            "entity_statuses": entity_statuses,
            "started_at": started_at,
            "completed_at": datetime.utcnow().isoformat(),
        }

    finally:
        platform_db.close()
        clientdata_db.close()
