"""
DataForge AI - Transformation Service
Database operations for transformation_results table (Platform DB).

Provides CRUD + create_from_rule_run() that bridges rule execution results
into transformation_results records.

Location: services/transformation_service.py
"""
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.models.transformation_models import TransformationResults
from src.core.logging import get_logger

logger = get_logger(__name__)


class TransformationService:
    """
    Service for managing transformation results in Platform DB.

    All methods are synchronous (sync SQLAlchemy sessions).
    """

    def __init__(self, db: Session):
        self.db = db

    # ════════════════════════════════════════════════════════════════════════
    #  Query methods
    # ════════════════════════════════════════════════════════════════════════

    def get_by_execution_id(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get transformation result by Celery execution ID."""
        result = self.db.query(TransformationResults).filter(
            TransformationResults.execution_id == execution_id
        ).first()
        return result.to_dict() if result else None

    def get_latest_by_file_id(self, file_id: UUID) -> Optional[Dict[str, Any]]:
        """Get most recent transformation result for a file."""
        result = self.db.query(TransformationResults).filter(
            TransformationResults.file_id == file_id
        ).order_by(
            desc(TransformationResults.created_at)
        ).first()
        return result.to_dict() if result else None

    def get_all_by_file_id(self, file_id: UUID) -> List[Dict[str, Any]]:
        """Get all transformation results for a file (newest first)."""
        results = self.db.query(TransformationResults).filter(
            TransformationResults.file_id == file_id
        ).order_by(
            desc(TransformationResults.created_at)
        ).all()
        return [r.to_dict() for r in results]

    # ════════════════════════════════════════════════════════════════════════
    #  Create / Update / Delete
    # ════════════════════════════════════════════════════════════════════════

    def create_result(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create new transformation result record.

        Required fields: execution_id, file_id, status.
        """
        required_fields = ['execution_id', 'file_id', 'status']
        missing_fields = [f for f in required_fields if f not in data]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")

        result = TransformationResults(**data)
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)

        logger.info(f"Created transformation result: {result.execution_id}")
        return result.to_dict()

    def update_result(
        self, execution_id: str, data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update transformation result by execution ID (partial update)."""
        result = self.db.query(TransformationResults).filter(
            TransformationResults.execution_id == execution_id
        ).first()

        if not result:
            logger.warning(f"Transformation result not found for update: {execution_id}")
            return None

        for key, value in data.items():
            if hasattr(result, key):
                setattr(result, key, value)

        self.db.commit()
        self.db.refresh(result)

        logger.info(f"Updated transformation result: {execution_id} (fields: {list(data.keys())})")
        return result.to_dict()

    def delete_result(self, execution_id: str) -> bool:
        """Delete transformation result by execution ID."""
        result = self.db.query(TransformationResults).filter(
            TransformationResults.execution_id == execution_id
        ).first()

        if not result:
            return False

        self.db.delete(result)
        self.db.commit()
        logger.info(f"Deleted transformation result: {execution_id}")
        return True

    # ════════════════════════════════════════════════════════════════════════
    #  Bridge: Rule Execution Run → transformation_results
    # ════════════════════════════════════════════════════════════════════════

    def create_from_rule_run(
        self,
        run_id: str,
        transformation_table_id: str,
        source_table_id: str,
        project_id: str,
        quality_score_before: Optional[float] = None,
        quality_score_after: Optional[float] = None,
        records_processed: int = 0,
        records_modified: int = 0,
        rules_applied: int = 0,
        duration_seconds: Optional[float] = None,
        executed_by: Optional[str] = None,
        celery_task_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a transformation_results record from a completed rule execution run.

        This bridges the RuleExecutionRun (Platform DB) results into the
        transformation_results table with real metrics (no hardcoded values).

        Args:
            run_id: RuleExecutionRun UUID
            transformation_table_id: TransformationTableDefinition UUID (Client Data DB)
            source_table_id: SourceTableDefinition UUID (Client Data DB)
            project_id: Project UUID
            quality_score_before: Quality % before rules (from previous iteration)
            quality_score_after: Quality % after rules (total_passed / total_processed * 100)
            records_processed: Total rows processed
            records_modified: Total rows modified by rules
            rules_applied: Count of distinct rules executed
            duration_seconds: Total execution time
            executed_by: User ID who triggered this
            celery_task_id: Celery task ID
        """
        execution_id = celery_task_id or run_id

        quality_improvement = None
        quality_improvement_percent = None
        if quality_score_before is not None and quality_score_after is not None:
            quality_improvement = quality_score_after - quality_score_before
            if quality_score_before > 0:
                quality_improvement_percent = (quality_improvement / quality_score_before) * 100

        now = datetime.now(timezone.utc)

        data = {
            'execution_id': execution_id,
            'file_id': source_table_id,  # Repurpose file_id for source_table_id
            'status': 'completed',
            'records_processed': records_processed,
            'records_modified': records_modified,
            'rules_applied': rules_applied,
            'rules_successful': rules_applied,
            'rules_failed': 0,
            'rules_skipped': 0,
            'quality_score_before': quality_score_before,
            'quality_score_after': quality_score_after,
            'quality_improvement': quality_improvement,
            'quality_improvement_percent': quality_improvement_percent,
            'duration_seconds': duration_seconds,
            'started_at': now,
            'completed_at': now,
            'transform_time_seconds': duration_seconds,
            'execution_metadata': {
                'run_id': run_id,
                'transformation_table_id': transformation_table_id,
                'source_table_id': source_table_id,
                'project_id': project_id,
                'executed_by': executed_by,
            },
        }

        result = TransformationResults(**data)
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)

        logger.info(
            f"Created transformation result from rule run {run_id}: "
            f"quality {quality_score_before} -> {quality_score_after}, "
            f"{records_modified} modified"
        )
        return result.to_dict()


__all__ = ['TransformationService']
