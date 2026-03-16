"""
Governance Dashboard Service — Combined statistics, aging summary,
assignee workload, and unified search across issues, decisions, and tasks.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from src.models.governance_models import (
    Issue, Decision, Task,
    IssueStatus, DecisionStatus, TaskStatus,
)
from services.issue_service import IssueService
from services.decision_service import DecisionService
from services.task_service import TaskService
from services.sla_service import SLAService


class GovernanceDashboardService:
    """Aggregation service for the governance dashboard."""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # Combined Statistics
    # ========================================================================

    def get_combined_statistics(
        self,
        project_id: UUID,
        wave_id: Optional[UUID] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Combine issue, decision, and task statistics into one payload."""
        filters: Dict[str, Any] = {'project_id': str(project_id)}
        if wave_id:
            filters['wave_id'] = str(wave_id)

        issue_svc = IssueService(self.db)
        decision_svc = DecisionService(self.db)
        task_svc = TaskService(self.db)

        issue_stats = issue_svc.get_issue_statistics(filters=filters, days=days)
        decision_stats = decision_svc.get_decision_statistics(filters=filters, days=days)
        task_stats = task_svc.get_task_statistics(filters=filters, days=days)

        total_items = (
            issue_stats.get('total_issues', 0)
            + decision_stats.get('total_decisions', 0)
            + task_stats.get('total_tasks', 0)
        )

        open_items = (
            issue_stats.get('open_issues', 0)
            + decision_stats.get('pending_approval', 0)
            + task_stats.get('open_tasks', 0)
        )

        resolved_items = (
            issue_stats.get('resolved_issues', 0)
            + decision_stats.get('implemented_decisions', 0)
            + task_stats.get('total_tasks', 0) - task_stats.get('open_tasks', 0) - task_stats.get('blocked_tasks', 0)
        )

        overdue_items = task_stats.get('overdue_tasks', 0)
        # Count overdue issues (due_date past, still open)
        overdue_issues = self.db.query(func.count(Issue.id)).filter(
            Issue.project_id == project_id,
            Issue.deleted_at.is_(None),
            Issue.due_date < datetime.utcnow(),
            Issue.status.notin_([IssueStatus.RESOLVED, IssueStatus.CLOSED]),
        ).scalar() or 0
        overdue_items += overdue_issues

        resolution_rate = round(resolved_items / total_items * 100, 1) if total_items > 0 else 0.0

        return {
            'issues': issue_stats,
            'decisions': decision_stats,
            'tasks': task_stats,
            'combined': {
                'total_items': total_items,
                'open_items': open_items,
                'overdue_items': overdue_items,
                'resolved_items': resolved_items,
                'resolution_rate': resolution_rate,
            },
        }

    # ========================================================================
    # Aging Summary
    # ========================================================================

    def get_aging_summary(self, project_id: UUID) -> Dict[str, Any]:
        """Get aging summary with bucket distribution."""
        sla_svc = SLAService(self.db)
        report = sla_svc.get_aging_report(project_id)

        # Build buckets
        buckets = {
            '0-24h': 0,
            '1-3d': 0,
            '3-7d': 0,
            '7-14d': 0,
            '14d+': 0,
        }

        by_type = {
            'issue': {'total': 0, 'breached': 0},
            'decision': {'total': 0, 'breached': 0},
            'task': {'total': 0, 'breached': 0},
        }

        for item in report['items']:
            age_h = item['age_hours']
            if age_h <= 24:
                buckets['0-24h'] += 1
            elif age_h <= 72:
                buckets['1-3d'] += 1
            elif age_h <= 168:
                buckets['3-7d'] += 1
            elif age_h <= 336:
                buckets['7-14d'] += 1
            else:
                buckets['14d+'] += 1

            item_type = item['item_type'].value if hasattr(item['item_type'], 'value') else str(item['item_type'])
            if item_type in by_type:
                by_type[item_type]['total'] += 1
                if item['response_breached'] or item['resolution_breached']:
                    by_type[item_type]['breached'] += 1

        return {
            'buckets': buckets,
            'by_type': by_type,
            'total_open': report['total'],
            'total_breached': report['total_breached'],
        }

    # ========================================================================
    # Assignee Workload
    # ========================================================================

    def get_assignee_workload(self, project_id: UUID) -> List[Dict[str, Any]]:
        """Group all open governance items by assignee."""
        workload: Dict[str, Dict[str, Any]] = {}

        def ensure_assignee(name: str) -> Dict[str, Any]:
            if name not in workload:
                workload[name] = {
                    'assignee': name,
                    'issue_count': 0,
                    'decision_count': 0,
                    'task_count': 0,
                    'overdue_count': 0,
                    'total_estimated_hours': 0.0,
                    'total_actual_hours': 0.0,
                }
            return workload[name]

        now = datetime.utcnow()

        # Issues
        open_issues = self.db.query(Issue).filter(
            Issue.project_id == project_id,
            Issue.deleted_at.is_(None),
            Issue.status.notin_([IssueStatus.RESOLVED, IssueStatus.CLOSED]),
        ).all()
        for i in open_issues:
            name = i.assigned_to or 'Unassigned'
            w = ensure_assignee(name)
            w['issue_count'] += 1
            if i.due_date and i.due_date < now:
                w['overdue_count'] += 1
            if i.estimated_hours:
                w['total_estimated_hours'] += float(i.estimated_hours)
            if i.actual_hours:
                w['total_actual_hours'] += float(i.actual_hours)

        # Decisions (assigned_to field)
        open_decisions = self.db.query(Decision).filter(
            Decision.project_id == project_id,
            Decision.deleted_at.is_(None),
            Decision.status.in_([DecisionStatus.DRAFT, DecisionStatus.PENDING_APPROVAL]),
        ).all()
        for d in open_decisions:
            name = d.assigned_to or d.proposed_by or 'Unassigned'
            w = ensure_assignee(name)
            w['decision_count'] += 1

        # Tasks
        open_tasks = self.db.query(Task).filter(
            Task.project_id == project_id,
            Task.is_deleted == False,
            Task.status.notin_([TaskStatus.DONE, TaskStatus.CANCELLED]),
        ).all()
        for t in open_tasks:
            name = t.assigned_to or 'Unassigned'
            w = ensure_assignee(name)
            w['task_count'] += 1
            if t.due_date and t.due_date < now:
                w['overdue_count'] += 1
            if t.estimated_hours:
                w['total_estimated_hours'] += float(t.estimated_hours)
            if t.actual_hours:
                w['total_actual_hours'] += float(t.actual_hours)

        # Sort by total item count descending
        result = sorted(
            workload.values(),
            key=lambda w: w['issue_count'] + w['decision_count'] + w['task_count'],
            reverse=True,
        )
        return result

    # ========================================================================
    # Unified Search
    # ========================================================================

    def unified_search(
        self,
        project_id: UUID,
        query: str,
        item_types: Optional[List[str]] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Dict[str, Any]:
        """Search across issues, decisions, and tasks by title/number/description."""
        results: List[Dict[str, Any]] = []
        q = f"%{query}%"

        types = item_types or ['issue', 'decision', 'task']

        if 'issue' in types:
            issues = self.db.query(Issue).filter(
                Issue.project_id == project_id,
                Issue.deleted_at.is_(None),
                or_(
                    Issue.title.ilike(q),
                    Issue.issue_number.ilike(q),
                    Issue.description.ilike(q),
                ),
            ).all()
            for i in issues:
                results.append({
                    'item_type': 'issue',
                    'item_id': str(i.id),
                    'item_number': i.issue_number,
                    'title': i.title,
                    'status': i.status.value,
                    'priority': i.priority,
                    'assigned_to': i.assigned_to,
                    'created_at': i.created_at.isoformat() if i.created_at else None,
                })

        if 'decision' in types:
            decisions = self.db.query(Decision).filter(
                Decision.project_id == project_id,
                Decision.deleted_at.is_(None),
                or_(
                    Decision.title.ilike(q),
                    Decision.decision_number.ilike(q),
                    Decision.description.ilike(q),
                ),
            ).all()
            for d in decisions:
                results.append({
                    'item_type': 'decision',
                    'item_id': str(d.id),
                    'item_number': d.decision_number,
                    'title': d.title,
                    'status': d.status.value,
                    'priority': 3,
                    'assigned_to': d.assigned_to or d.proposed_by,
                    'created_at': d.created_at.isoformat() if d.created_at else None,
                })

        if 'task' in types:
            tasks = self.db.query(Task).filter(
                Task.project_id == project_id,
                Task.is_deleted == False,
                or_(
                    Task.title.ilike(q),
                    Task.task_number.ilike(q),
                    Task.description.ilike(q),
                ),
            ).all()
            for t in tasks:
                results.append({
                    'item_type': 'task',
                    'item_id': str(t.id),
                    'item_number': t.task_number,
                    'title': t.title,
                    'status': t.status.value,
                    'priority': t.priority,
                    'assigned_to': t.assigned_to,
                    'created_at': t.created_at.isoformat() if t.created_at else None,
                })

        # Sort by created_at descending
        results.sort(key=lambda x: x.get('created_at') or '', reverse=True)
        total = len(results)
        paginated = results[skip:skip + limit]

        return {
            'items': paginated,
            'total': total,
        }
