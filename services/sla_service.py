"""
SLA Service - Configuration CRUD, aging calculations, and breach detection.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.models.governance_models import (
    SLAConfiguration, GovernanceItemType,
    Issue, Decision, Task,
    IssueStatus, DecisionStatus, TaskStatus,
)


# Status values considered "open" for each item type
_OPEN_STATUSES = {
    GovernanceItemType.ISSUE: [
        IssueStatus.OPEN, IssueStatus.IN_PROGRESS,
        IssueStatus.PENDING_REVIEW, IssueStatus.REOPENED
    ],
    GovernanceItemType.DECISION: [
        DecisionStatus.DRAFT, DecisionStatus.PENDING_APPROVAL
    ],
    GovernanceItemType.TASK: [
        TaskStatus.TODO, TaskStatus.IN_PROGRESS,
        TaskStatus.ON_HOLD, TaskStatus.BLOCKED, TaskStatus.IN_REVIEW
    ],
}


class SLAService:
    """Service for SLA configuration and aging"""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # SLA Config CRUD
    # ========================================================================

    def create_config(
        self,
        project_id: UUID,
        item_type: GovernanceItemType,
        created_by: str,
        severity: Optional[str] = None,
        priority: Optional[int] = None,
        response_time_hours: int = 24,
        resolution_time_hours: int = 72
    ) -> SLAConfiguration:
        """Create an SLA configuration"""
        config = SLAConfiguration(
            project_id=project_id,
            item_type=item_type,
            severity=severity,
            priority=priority,
            response_time_hours=response_time_hours,
            resolution_time_hours=resolution_time_hours,
            created_by=created_by,
        )

        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)

        return config

    def get_config(self, config_id: UUID) -> Optional[SLAConfiguration]:
        """Get SLA config by ID"""
        return self.db.query(SLAConfiguration).filter(
            SLAConfiguration.id == config_id
        ).first()

    def list_configs(
        self,
        project_id: UUID,
        item_type: Optional[GovernanceItemType] = None
    ) -> List[SLAConfiguration]:
        """List SLA configurations for a project"""
        query = self.db.query(SLAConfiguration).filter(
            SLAConfiguration.project_id == project_id
        )

        if item_type:
            query = query.filter(SLAConfiguration.item_type == item_type)

        return query.order_by(SLAConfiguration.item_type, SLAConfiguration.priority).all()

    def update_config(self, config_id: UUID, **kwargs) -> SLAConfiguration:
        """Update an SLA configuration"""
        config = self.get_config(config_id)
        if not config:
            raise ValueError(f"SLA config {config_id} not found")

        for field, value in kwargs.items():
            if value is not None and hasattr(config, field):
                setattr(config, field, value)

        config.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(config)

        return config

    def delete_config(self, config_id: UUID) -> bool:
        """Delete an SLA configuration"""
        config = self.get_config(config_id)
        if not config:
            return False

        self.db.delete(config)
        self.db.commit()
        return True

    # ========================================================================
    # Aging Report
    # ========================================================================

    def get_aging_report(
        self,
        project_id: UUID,
        item_type: Optional[GovernanceItemType] = None
    ) -> Dict[str, Any]:
        """Get aging report for open governance items with SLA breach detection"""
        now = datetime.utcnow()
        items = []

        # Load SLA configs for this project
        configs = self.list_configs(project_id)

        types_to_check = [item_type] if item_type else [
            GovernanceItemType.ISSUE,
            GovernanceItemType.DECISION,
            GovernanceItemType.TASK,
        ]

        for t in types_to_check:
            open_items = self._get_open_items(project_id, t)
            for item in open_items:
                age_hours = (now - item['created_at']).total_seconds() / 3600.0
                sla = self._find_matching_sla(configs, t, item.get('severity'), item.get('priority'))

                response_breached = False
                resolution_breached = False
                sla_response = None
                sla_resolution = None

                if sla:
                    sla_response = sla.response_time_hours
                    sla_resolution = sla.resolution_time_hours
                    response_breached = age_hours > sla_response
                    resolution_breached = age_hours > sla_resolution

                items.append({
                    'item_type': t,
                    'item_id': item['id'],
                    'item_number': item['number'],
                    'title': item['title'],
                    'status': item['status'],
                    'priority': item.get('priority', 3),
                    'created_at': item['created_at'],
                    'due_date': item.get('due_date'),
                    'age_hours': round(age_hours, 1),
                    'sla_response_hours': sla_response,
                    'sla_resolution_hours': sla_resolution,
                    'response_breached': response_breached,
                    'resolution_breached': resolution_breached,
                })

        total_breached = sum(1 for i in items if i['response_breached'] or i['resolution_breached'])

        return {
            'items': items,
            'total': len(items),
            'total_breached': total_breached,
        }

    def _get_open_items(self, project_id: UUID, item_type: GovernanceItemType) -> List[Dict]:
        """Get open items of a given type"""
        result = []

        if item_type == GovernanceItemType.ISSUE:
            issues = self.db.query(Issue).filter(
                Issue.project_id == project_id,
                Issue.is_deleted == False,
                Issue.status.in_(_OPEN_STATUSES[GovernanceItemType.ISSUE])
            ).all()
            for i in issues:
                result.append({
                    'id': i.id, 'number': i.issue_number, 'title': i.title,
                    'status': i.status.value, 'severity': i.severity.value if i.severity else None,
                    'priority': i.priority, 'created_at': i.created_at, 'due_date': i.due_date,
                })

        elif item_type == GovernanceItemType.DECISION:
            decisions = self.db.query(Decision).filter(
                Decision.project_id == project_id,
                Decision.is_deleted == False,
                Decision.status.in_(_OPEN_STATUSES[GovernanceItemType.DECISION])
            ).all()
            for d in decisions:
                result.append({
                    'id': d.id, 'number': d.decision_number, 'title': d.title,
                    'status': d.status.value, 'severity': None,
                    'priority': 3, 'created_at': d.created_at, 'due_date': getattr(d, 'due_date', None),
                })

        elif item_type == GovernanceItemType.TASK:
            tasks = self.db.query(Task).filter(
                Task.project_id == project_id,
                Task.is_deleted == False,
                Task.status.in_(_OPEN_STATUSES[GovernanceItemType.TASK])
            ).all()
            for t in tasks:
                result.append({
                    'id': t.id, 'number': t.task_number, 'title': t.title,
                    'status': t.status.value, 'severity': None,
                    'priority': t.priority, 'created_at': t.created_at, 'due_date': t.due_date,
                })

        return result

    def _find_matching_sla(
        self,
        configs: List[SLAConfiguration],
        item_type: GovernanceItemType,
        severity: Optional[str],
        priority: Optional[int]
    ) -> Optional[SLAConfiguration]:
        """Find the best matching SLA config (most specific first)"""
        candidates = [c for c in configs if c.item_type == item_type and c.is_active]

        # Try exact match (severity + priority)
        for c in candidates:
            if c.severity == severity and c.priority == priority:
                return c

        # Try severity-only match
        for c in candidates:
            if c.severity == severity and c.priority is None:
                return c

        # Try priority-only match
        for c in candidates:
            if c.severity is None and c.priority == priority:
                return c

        # Try catch-all (no severity, no priority)
        for c in candidates:
            if c.severity is None and c.priority is None:
                return c

        return None
