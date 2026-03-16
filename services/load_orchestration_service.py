"""
Load Orchestration Service — Phase 6: Parent-Child Load Orchestration
═══════════════════════════════════════════════════════════════════════════════

Orchestrates multi-endpoint load execution with dependency resolution.
Handles the full Supplier hierarchy: Supplier → Sites → Addresses.

Flow:
1. Query all POST endpoints for a project, ordered by load_sequence
2. Build dependency graph from depends_on_endpoint_id / rest_parent_endpoint_id
3. Group into dependency levels (parents first, then children)
4. For each level:
   a. Create load execution(s) for the endpoints in this level
   b. Dispatch Celery task(s) to execute the loads
   c. Wait for completion
   d. Use ParentIdResolverService to extract Oracle IDs from responses
   e. Inject parent Oracle IDs into child load tables (_parent_oracle_id)
5. Track overall orchestration progress
"""
import logging
from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID, uuid4
from datetime import datetime
from collections import defaultdict

from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import HTTPException

from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionLoadExecution,
)
from src.models.table_registry_clientdata_models import LoadTableDefinition

logger = logging.getLogger(__name__)


class LoadOrchestrationService:
    """Orchestrates multi-entity load execution with dependency resolution."""

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db

    # ═══════════════════════════════════════════════════════════════════════
    # Public API
    # ═══════════════════════════════════════════════════════════════════════

    def get_load_sequence(self, project_id: UUID) -> List[Dict[str, Any]]:
        """
        Get the entity load sequence for a project.
        Returns endpoints sorted by load_sequence with load table details
        and dependency info.
        """
        # Get all active POST endpoints for the project
        endpoints = (
            self.platform_db.query(OracleFusionEndpoint)
            .filter(
                OracleFusionEndpoint.project_id == project_id,
                OracleFusionEndpoint.is_active == True,  # noqa: E712
                OracleFusionEndpoint.rest_method == "POST",
            )
            .order_by(OracleFusionEndpoint.load_sequence.asc().nullslast())
            .all()
        )

        result = []
        for ep in endpoints:
            # Find the load table for this endpoint in Client Data DB
            load_table = (
                self.clientdata_db.query(LoadTableDefinition)
                .filter(
                    LoadTableDefinition.endpoint_id == ep.id,
                    LoadTableDefinition.is_active == True,  # noqa: E712
                )
                .first()
            )

            # Count pending/total records from the load table
            pending_records = 0
            total_records = 0
            if load_table:
                pending_records, total_records = self._count_load_table_records(
                    load_table.table_name
                )

            # Determine parent endpoint for display
            parent_endpoint_id = (
                ep.depends_on_endpoint_id or ep.rest_parent_endpoint_id
            )

            # Derive entity name
            entity_name = ep.endpoint_name
            if ep.entity_type and hasattr(ep.entity_type, "entity_type_name"):
                entity_name = ep.entity_type.entity_type_name

            result.append({
                "endpoint_id": str(ep.id),
                "endpoint_code": ep.endpoint_code,
                "endpoint_name": ep.endpoint_name,
                "entity_name": entity_name,
                "load_table_id": str(load_table.id) if load_table else None,
                "load_table_name": load_table.table_name if load_table else None,
                "load_sequence": ep.load_sequence or 999,
                "depends_on_endpoint_id": str(parent_endpoint_id) if parent_endpoint_id else None,
                "dependency_type": ep.dependency_type,
                "rest_parent_endpoint_id": str(ep.rest_parent_endpoint_id) if ep.rest_parent_endpoint_id else None,
                "rest_parent_id_field": ep.rest_parent_id_field,
                "pending_records": pending_records,
                "total_records": total_records,
                "is_parent": parent_endpoint_id is None,
            })

        return result

    def build_dependency_levels(
        self, sequence: List[Dict[str, Any]]
    ) -> List[List[Dict[str, Any]]]:
        """
        Group endpoints into dependency levels for sequential execution.
        Level 0 = root endpoints (no dependencies)
        Level 1 = endpoints that depend on level 0
        Level N = endpoints that depend on level N-1

        Returns a list of levels, each containing a list of endpoints.
        """
        # Build adjacency map: endpoint_id -> list of dependents
        ep_map = {e["endpoint_id"]: e for e in sequence}
        depends_on = {}
        for e in sequence:
            parent_id = e.get("depends_on_endpoint_id") or e.get("rest_parent_endpoint_id")
            depends_on[e["endpoint_id"]] = parent_id

        # Topological sort into levels
        levels: List[List[Dict[str, Any]]] = []
        assigned = set()

        # Level 0: endpoints with no dependencies
        level_0 = [e for e in sequence if not depends_on.get(e["endpoint_id"])]
        if level_0:
            levels.append(level_0)
            assigned.update(e["endpoint_id"] for e in level_0)

        # Subsequent levels
        max_iterations = len(sequence)
        for _ in range(max_iterations):
            next_level = []
            for e in sequence:
                if e["endpoint_id"] in assigned:
                    continue
                parent_id = depends_on.get(e["endpoint_id"])
                if parent_id in assigned:
                    next_level.append(e)
            if not next_level:
                break
            levels.append(next_level)
            assigned.update(e["endpoint_id"] for e in next_level)

        # Any remaining (circular deps or orphans) go into last level
        remaining = [e for e in sequence if e["endpoint_id"] not in assigned]
        if remaining:
            levels.append(remaining)

        return levels

    def start_orchestration(
        self,
        project_id: UUID,
        entity_ids: Optional[List[UUID]] = None,
        execution_mode: str = "serial",
        batch_size: int = 50,
        dry_run: bool = False,
        skip_approval_check: bool = False,
        user_id: str = "system",
    ) -> Dict[str, Any]:
        """
        Start an orchestrated multi-entity load execution.

        Creates an execution plan (dependency levels), then dispatches
        Celery task to execute each level sequentially.
        """
        sequence = self.get_load_sequence(project_id)

        # Filter to requested endpoints if specified
        if entity_ids:
            id_strs = [str(eid) for eid in entity_ids]
            sequence = [e for e in sequence if e["endpoint_id"] in id_strs]

        if not sequence:
            raise HTTPException(status_code=400, detail="No POST endpoints found for this project")

        # Check that load tables exist for all endpoints
        missing_tables = [e for e in sequence if not e.get("load_table_id")]
        if missing_tables:
            names = [e["endpoint_name"] for e in missing_tables]
            raise HTTPException(
                status_code=400,
                detail=f"No load tables found for: {', '.join(names)}",
            )

        # Build dependency levels
        levels = self.build_dependency_levels(sequence)

        orchestration_id = str(uuid4())

        # Dispatch Celery orchestration task
        from src.workers.tasks.oracle_fusion.orchestration_task import orchestrate_entity_load_task
        task = orchestrate_entity_load_task.delay(
            orchestration_id=orchestration_id,
            project_id=str(project_id),
            levels=levels,
            execution_mode=execution_mode,
            batch_size=batch_size,
            dry_run=dry_run,
            user_id=user_id,
        )

        return {
            "orchestration_id": orchestration_id,
            "project_id": str(project_id),
            "total_entities": len(sequence),
            "total_levels": len(levels),
            "sequence": sequence,
            "levels_summary": [
                {
                    "level": i,
                    "endpoints": [e["endpoint_name"] for e in level],
                    "total_records": sum(e["pending_records"] for e in level),
                }
                for i, level in enumerate(levels)
            ],
            "status": "queued",
            "celery_task_id": task.id,
            "dry_run": dry_run,
        }

    def execute_level(
        self,
        level: List[Dict[str, Any]],
        project_id: UUID,
        execution_mode: str,
        batch_size: int,
        dry_run: bool,
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """
        Execute all endpoints in a single dependency level.
        Creates load execution(s) and dispatches Celery task(s).

        Returns list of execution results per endpoint.
        """
        from services.load_execution_service import LoadExecutionService
        from src.workers.tasks.oracle_fusion.load_execution_task import execute_oracle_load_task

        exec_service = LoadExecutionService(self.platform_db, self.clientdata_db)
        results = []

        for entity in level:
            endpoint_id = UUID(entity["endpoint_id"])
            load_table_id = UUID(entity["load_table_id"])

            try:
                # Create execution record
                execution = exec_service.create_execution(
                    endpoint_id=endpoint_id,
                    load_table_id=load_table_id,
                    project_id=project_id,
                    user_id=user_id,
                    execution_mode=execution_mode,
                    batch_size=batch_size,
                    dry_run=dry_run,
                )

                # Execute synchronously within the orchestration task
                # (not dispatching a separate Celery task — orchestration task
                # handles the sequential flow)
                result = exec_service.execute_load(
                    execution_id=execution.id,
                    batch_size=batch_size,
                    dry_run=dry_run,
                )

                results.append({
                    "endpoint_id": entity["endpoint_id"],
                    "endpoint_name": entity["endpoint_name"],
                    "execution_id": str(execution.id),
                    "status": result.get("status", "completed"),
                    "records_succeeded": result.get("records_succeeded", 0),
                    "records_failed": result.get("records_failed", 0),
                    "total_records": result.get("total_records", 0),
                })

            except Exception as e:
                logger.error(
                    f"Orchestration: endpoint {entity['endpoint_name']} failed: {e}"
                )
                results.append({
                    "endpoint_id": entity["endpoint_id"],
                    "endpoint_name": entity["endpoint_name"],
                    "execution_id": None,
                    "status": "failed",
                    "error": str(e),
                    "records_succeeded": 0,
                    "records_failed": 0,
                    "total_records": 0,
                })

        return results

    def inject_parent_ids_for_level(
        self,
        parent_results: List[Dict[str, Any]],
        child_level: List[Dict[str, Any]],
    ) -> int:
        """
        After parent level completes, resolve parent Oracle IDs and inject
        into child load tables via ParentIdResolverService.

        Returns total rows updated across all child tables.
        """
        from services.parent_id_resolver_service import ParentIdResolverService
        resolver = ParentIdResolverService(self.platform_db, self.clientdata_db)

        total_updated = 0

        for child in child_level:
            parent_ep_id = child.get("depends_on_endpoint_id") or child.get("rest_parent_endpoint_id")
            if not parent_ep_id:
                continue

            child_table_name = child.get("load_table_name")
            if not child_table_name:
                continue

            # Get the parent endpoint
            parent_endpoint = self.platform_db.query(OracleFusionEndpoint).filter(
                OracleFusionEndpoint.id == UUID(parent_ep_id)
            ).first()
            if not parent_endpoint:
                continue

            # Get all pending child rows and their _src_id values
            src_ids = self._get_pending_src_ids(child_table_name)
            if not src_ids:
                continue

            # Resolve parent Oracle IDs for each src_id
            parent_oracle_id_map: Dict[str, str] = {}
            for src_id in src_ids:
                oracle_id = resolver.resolve_parent_oracle_id(parent_endpoint, src_id)
                if oracle_id:
                    parent_oracle_id_map[src_id] = oracle_id

            if parent_oracle_id_map:
                updated = resolver.inject_parent_ids_into_child_table(
                    parent_endpoint=parent_endpoint,
                    child_load_table_name=child_table_name,
                    parent_oracle_id_map=parent_oracle_id_map,
                )
                total_updated += updated
                logger.info(
                    f"Injected {updated} parent IDs into {child_table_name} "
                    f"from {parent_endpoint.endpoint_code}"
                )
            else:
                logger.warning(
                    f"No parent Oracle IDs resolved for child table {child_table_name}"
                )

        return total_updated

    def get_orchestration_status(self, orchestration_id: str) -> Dict[str, Any]:
        """
        Get orchestration status by checking Celery task state.
        """
        from src.workers.celery_app import celery_app

        # Try to find by task_id = orchestration_id (stored in meta)
        # The orchestration task stores progress in its PROGRESS state
        result = celery_app.AsyncResult(orchestration_id)
        if result.state == "PROGRESS":
            meta = result.info or {}
            return {
                "orchestration_id": orchestration_id,
                "project_id": meta.get("project_id"),
                "status": meta.get("status", "running"),
                "total_entities": meta.get("total_entities", 0),
                "completed_entities": meta.get("completed_entities", 0),
                "failed_entities": meta.get("failed_entities", 0),
                "current_level": meta.get("current_level", 0),
                "total_levels": meta.get("total_levels", 0),
                "entity_statuses": meta.get("entity_statuses", []),
                "started_at": meta.get("started_at"),
                "completed_at": None,
            }
        elif result.state == "SUCCESS":
            data = result.result or {}
            return {
                "orchestration_id": orchestration_id,
                "project_id": data.get("project_id"),
                "status": data.get("status", "completed"),
                "total_entities": data.get("total_entities", 0),
                "completed_entities": data.get("completed_entities", 0),
                "failed_entities": data.get("failed_entities", 0),
                "current_level": data.get("total_levels", 0),
                "total_levels": data.get("total_levels", 0),
                "entity_statuses": data.get("entity_statuses", []),
                "started_at": data.get("started_at"),
                "completed_at": data.get("completed_at"),
            }
        elif result.state == "FAILURE":
            return {
                "orchestration_id": orchestration_id,
                "status": "failed",
                "error": str(result.result),
            }
        else:
            return {
                "orchestration_id": orchestration_id,
                "status": result.state.lower() if result.state else "pending",
            }

    # ═══════════════════════════════════════════════════════════════════════
    # Helpers
    # ═══════════════════════════════════════════════════════════════════════

    def _count_load_table_records(self, table_name: str) -> Tuple[int, int]:
        """Count pending and total records in a load table."""
        import re
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$', table_name):
            return 0, 0

        try:
            pending_sql = text(
                f'SELECT COUNT(*) FROM "public"."{table_name}" '
                f"WHERE \"_load_status\" = 'pending'"
            )
            total_sql = text(f'SELECT COUNT(*) FROM "public"."{table_name}"')

            pending = self.clientdata_db.execute(pending_sql).scalar() or 0
            total = self.clientdata_db.execute(total_sql).scalar() or 0
            return pending, total
        except Exception:
            return 0, 0

    def _get_pending_src_ids(self, table_name: str) -> List[str]:
        """Get all _src_id values from pending rows in a load table."""
        import re
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$', table_name):
            return []

        try:
            sql = text(
                f'SELECT DISTINCT "_src_id" FROM "public"."{table_name}" '
                f"WHERE \"_load_status\" = 'pending' "
                f"AND \"_src_id\" IS NOT NULL"
            )
            result = self.clientdata_db.execute(sql)
            return [str(row[0]) for row in result.fetchall()]
        except Exception:
            return []
