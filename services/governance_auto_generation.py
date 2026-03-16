"""
Governance Auto-Generation Engine — Automatically creates tasks and issues
based on governance events (decision implementation, critical issues, wave assignments).

IMPORTANT: All methods wrap operations in try/except. Auto-generation failures
must NEVER break the primary operation. Errors are logged, not raised.
"""
import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from src.models.governance_models import (
    Decision, Issue, Task,
    GovernanceItemType, GovernanceItemLink, LinkType,
    TaskType, TaskStatus, IssueStatus, IssueSeverity, IssueSource, IssueType,
    DecisionType,
)

logger = logging.getLogger(__name__)


# Mapping from DecisionType → TaskType
_DECISION_TYPE_TO_TASK_TYPE = {
    DecisionType.DATA_MAPPING: TaskType.DATA_MAPPING,
    DecisionType.VALIDATION_RULE: TaskType.DATA_VALIDATION,
    DecisionType.TRANSFORMATION_LOGIC: TaskType.DATA_MAPPING,
    DecisionType.DATA_QUALITY: TaskType.DATA_CLEANSING,
    DecisionType.BUSINESS_RULE: TaskType.CONFIGURATION,
    DecisionType.ENRICHMENT: TaskType.DATA_MAPPING,
    DecisionType.DEDUPLICATION: TaskType.DATA_CLEANSING,
    DecisionType.EXCEPTION_HANDLING: TaskType.CONFIGURATION,
    DecisionType.TECHNICAL: TaskType.CONFIGURATION,
    DecisionType.OTHER: TaskType.OTHER,
}

# Mapping from IssueType → TaskType
_ISSUE_TYPE_TO_TASK_TYPE = {
    'data_quality': TaskType.DATA_CLEANSING,
    'validation': TaskType.DATA_VALIDATION,
    'transformation': TaskType.DATA_MAPPING,
    'business_rule': TaskType.CONFIGURATION,
    'technical': TaskType.CONFIGURATION,
    'configuration': TaskType.CONFIGURATION,
    'mapping': TaskType.DATA_MAPPING,
    'reconciliation': TaskType.DATA_VALIDATION,
    'other': TaskType.OTHER,
}


class GovernanceAutoGenerator:
    """Auto-generates governance items (tasks, issues) from lifecycle events."""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # Auto-task from implemented decision
    # ========================================================================

    def auto_task_from_decision(
        self,
        decision_id: UUID,
        created_by: str,
    ) -> Optional[Task]:
        """
        When a decision is implemented, auto-create a task to track execution.
        Creates a 'derived_from' link between the decision and the new task.
        """
        try:
            decision = self.db.query(Decision).filter(
                Decision.id == decision_id
            ).first()
            if not decision:
                logger.warning(f"Auto-gen: Decision {decision_id} not found")
                return None

            from services.task_service import TaskService
            task_svc = TaskService(self.db)

            task_type = _DECISION_TYPE_TO_TASK_TYPE.get(
                decision.decision_type, TaskType.OTHER
            )

            task = task_svc.create_task(
                project_id=decision.project_id,
                title=f"Implement: {decision.title}",
                description=(
                    f"Auto-generated task to implement decision {decision.decision_number}.\n\n"
                    f"Decision: {decision.title}\n"
                    f"Rationale: {decision.rationale or 'N/A'}\n"
                    f"Implementation notes: {decision.implementation_notes or 'N/A'}"
                ),
                task_type=task_type,
                created_by=created_by,
                wave_id=decision.wave_id,
                operating_company_id=getattr(decision, 'operating_company_id', None),
                erp_system_id=getattr(decision, 'erp_system_id', None),
                erp_module_id=getattr(decision, 'erp_module_id', None),
                entity_type_id=getattr(decision, 'entity_type_id', None),
                sub_entity_type_id=getattr(decision, 'sub_entity_type_id', None),
                priority=2,  # High priority — decision was approved
                source_type=GovernanceItemType.DECISION,
                source_id=decision.id,
                tags=list(decision.tags) if decision.tags else [],
            )

            # Create a 'derived_from' link: task → decision
            link = GovernanceItemLink(
                source_type=GovernanceItemType.TASK,
                source_id=task.id,
                target_type=GovernanceItemType.DECISION,
                target_id=decision.id,
                link_type=LinkType.DERIVED_FROM,
                notes=f"Auto-generated from decision implementation",
                created_by=created_by,
            )
            self.db.add(link)
            self.db.commit()

            logger.info(
                f"Auto-gen: Created task {task.task_number} from decision "
                f"{decision.decision_number}"
            )
            return task

        except Exception as e:
            logger.error(
                f"Auto-gen failed (decision→task): decision_id={decision_id}, "
                f"error={str(e)}",
                exc_info=True,
            )
            return None

    # ========================================================================
    # Auto-task from critical issue
    # ========================================================================

    def auto_task_from_critical_issue(
        self,
        issue_id: UUID,
        created_by: str,
    ) -> Optional[Task]:
        """
        When a critical auto-generated issue is created, auto-create a P1 task.
        Creates an 'implements' link between the task and the issue.
        """
        try:
            issue = self.db.query(Issue).filter(
                Issue.id == issue_id
            ).first()
            if not issue:
                logger.warning(f"Auto-gen: Issue {issue_id} not found")
                return None

            from services.task_service import TaskService
            task_svc = TaskService(self.db)

            issue_type_val = issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type)
            task_type = _ISSUE_TYPE_TO_TASK_TYPE.get(issue_type_val, TaskType.OTHER)

            task = task_svc.create_task(
                project_id=issue.project_id,
                title=f"Resolve: {issue.title}",
                description=(
                    f"Auto-generated P1 task for critical issue {issue.issue_number}.\n\n"
                    f"Issue: {issue.title}\n"
                    f"Severity: {issue.severity.value}\n"
                    f"Description: {issue.description}"
                ),
                task_type=task_type,
                created_by=created_by,
                wave_id=issue.wave_id,
                operating_company_id=getattr(issue, 'operating_company_id', None),
                erp_system_id=getattr(issue, 'erp_system_id', None),
                erp_module_id=getattr(issue, 'erp_module_id', None),
                entity_type_id=getattr(issue, 'entity_type_id', None),
                sub_entity_type_id=getattr(issue, 'sub_entity_type_id', None),
                priority=1,  # P1 — critical issue
                source_type=GovernanceItemType.ISSUE,
                source_id=issue.id,
                assigned_to=issue.assigned_to,  # Inherit assignee
            )

            # Create an 'implements' link: task → issue
            link = GovernanceItemLink(
                source_type=GovernanceItemType.TASK,
                source_id=task.id,
                target_type=GovernanceItemType.ISSUE,
                target_id=issue.id,
                link_type=LinkType.IMPLEMENTS,
                notes="Auto-generated from critical issue",
                created_by=created_by,
            )
            self.db.add(link)
            self.db.commit()

            logger.info(
                f"Auto-gen: Created P1 task {task.task_number} from critical "
                f"issue {issue.issue_number}"
            )
            return task

        except Exception as e:
            logger.error(
                f"Auto-gen failed (issue→task): issue_id={issue_id}, "
                f"error={str(e)}",
                exc_info=True,
            )
            return None

    # ========================================================================
    # Auto-tasks from wave entity assignment
    # ========================================================================

    def auto_tasks_from_wave_assignment(
        self,
        wave_id: UUID,
        entity_type_id: UUID,
        created_by: str,
    ) -> List[Task]:
        """
        When an entity is assigned to a wave, auto-create standard tasks:
        - Data Mapping
        - Data Validation
        - Testing
        """
        try:
            from src.models.platform_models import Wave
            from src.models.entity_models import EntityType

            wave = self.db.query(Wave).filter(Wave.id == wave_id).first()
            if not wave:
                logger.warning(f"Auto-gen: Wave {wave_id} not found")
                return []

            entity = self.db.query(EntityType).filter(
                EntityType.id == entity_type_id
            ).first()
            if not entity:
                logger.warning(f"Auto-gen: Entity {entity_type_id} not found")
                return []

            entity_name = entity.entity_name or entity.entity_code

            from services.task_service import TaskService
            task_svc = TaskService(self.db)

            task_templates = [
                (f"Data Mapping: {entity_name}", TaskType.DATA_MAPPING, 2),
                (f"Data Validation: {entity_name}", TaskType.DATA_VALIDATION, 3),
                (f"Testing: {entity_name}", TaskType.TESTING, 3),
            ]

            created_tasks: List[Task] = []
            for title, task_type, priority in task_templates:
                task = task_svc.create_task(
                    project_id=wave.project_id,
                    title=title,
                    description=(
                        f"Auto-generated task for entity '{entity_name}' "
                        f"assigned to wave '{wave.wave_name}'."
                    ),
                    task_type=task_type,
                    created_by=created_by,
                    wave_id=wave_id,
                    entity_type_id=entity_type_id,
                    priority=priority,
                )
                created_tasks.append(task)

            logger.info(
                f"Auto-gen: Created {len(created_tasks)} tasks for "
                f"entity '{entity_name}' in wave '{wave.wave_name}'"
            )
            return created_tasks

        except Exception as e:
            logger.error(
                f"Auto-gen failed (wave assignment→tasks): wave_id={wave_id}, "
                f"entity_type_id={entity_type_id}, error={str(e)}",
                exc_info=True,
            )
            return []

    # ========================================================================
    # Auto-issue from file quality problems
    # ========================================================================

    def auto_issue_from_file_quality(
        self,
        file_id: UUID,
        quality_results: dict,
        project_id: UUID,
        created_by: str = "system",
    ) -> Optional[Issue]:
        """
        When file processing detects quality problems, auto-create an issue.
        Severity is based on error count.
        """
        try:
            error_count = quality_results.get('error_count', 0)
            warning_count = quality_results.get('warning_count', 0)
            total_records = quality_results.get('total_records', 0)

            if error_count == 0 and warning_count == 0:
                return None  # No quality issues

            # Determine severity
            if error_count > 100 or (total_records > 0 and error_count / total_records > 0.1):
                severity = IssueSeverity.CRITICAL
            elif error_count > 10:
                severity = IssueSeverity.HIGH
            elif error_count > 0:
                severity = IssueSeverity.MEDIUM
            else:
                severity = IssueSeverity.LOW

            from services.issue_service import IssueService
            issue_svc = IssueService(self.db)

            issue = issue_svc.create_issue(
                project_id=project_id,
                title=f"Data quality issues detected in file upload",
                description=(
                    f"Automated quality check found {error_count} errors and "
                    f"{warning_count} warnings in uploaded file.\n\n"
                    f"Total records: {total_records}\n"
                    f"Error rate: {(error_count / total_records * 100):.1f}%"
                    if total_records > 0
                    else f"Errors: {error_count}, Warnings: {warning_count}"
                ),
                issue_type=IssueType.DATA_QUALITY,
                severity=severity,
                raised_by=created_by,
                source=IssueSource.AUTO_PROFILING,
                is_auto_generated=True,
                affected_records=error_count,
                affected_data=quality_results.get('affected_data', {}),
                priority=1 if severity == IssueSeverity.CRITICAL else 2,
            )

            logger.info(
                f"Auto-gen: Created issue {issue.issue_number} from file "
                f"quality check (errors={error_count}, severity={severity.value})"
            )
            return issue

        except Exception as e:
            logger.error(
                f"Auto-gen failed (file quality→issue): file_id={file_id}, "
                f"error={str(e)}",
                exc_info=True,
            )
            return None
