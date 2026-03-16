"""
Issue Service - JIRA-style issue tracking service
Handles issues, comments, history, and auto-generation
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_, or_

from src.models.governance_models import (
    Issue, IssueComment, IssueHistory,
    IssueStatus, IssueSeverity, IssueType, IssueSource, CommentType
)


class IssueService:
    """Service for issue management"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Issue CRUD Operations
    # ========================================================================
    
    def create_issue(
        self,
        project_id: UUID,
        title: str,
        description: str,
        issue_type: IssueType,
        severity: IssueSeverity,
        raised_by: str,
        wave_id: Optional[UUID] = None,
        dataset_id: Optional[UUID] = None,
        rule_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        parent_issue_id: Optional[UUID] = None,
        source: IssueSource = IssueSource.MANUAL,
        is_auto_generated: bool = False,
        status: IssueStatus = IssueStatus.OPEN,
        category: Optional[str] = None,
        priority: int = 3,
        assigned_to: Optional[str] = None,
        affected_records: int = 0,
        affected_fields: Optional[List[str]] = None,
        affected_data: Optional[Dict[str, Any]] = None,
        validation_context: Optional[Dict[str, Any]] = None,
        evidence: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        tags: Optional[List[str]] = None,
        due_date: Optional[datetime] = None,
        estimated_hours: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Issue:
        """Create a new issue"""
        
        # Generate issue number
        issue_number = self._generate_issue_number(project_id)
        
        issue = Issue(
            issue_number=issue_number,
            project_id=project_id,
            wave_id=wave_id,
            dataset_id=dataset_id,
            rule_id=rule_id,
            batch_id=batch_id,
            parent_issue_id=parent_issue_id,
            title=title,
            description=description,
            issue_type=issue_type,
            category=category,
            severity=severity,
            priority=priority,
            status=status,
            source=source,
            is_auto_generated=is_auto_generated,
            raised_by=raised_by,
            assigned_to=assigned_to,
            affected_records=affected_records,
            affected_fields=affected_fields or [],
            affected_data=affected_data or {},
            validation_context=validation_context or {},
            evidence=evidence or {},
            attachments=attachments or [],
            tags=tags or [],
            due_date=due_date,
            estimated_hours=estimated_hours,
            metadata=metadata or {},
            watchers=[],
            created_by=raised_by,
            updated_by=raised_by
        )
        
        self.db.add(issue)
        self.db.flush()
        
        # Create initial history entry
        self._create_history_entry(
            issue_id=issue.id,
            field_name="status",
            new_value=status.value,
            change_type="created",
            change_description=f"Issue created by {raised_by}",
            changed_by=raised_by
        )
        
        self.db.commit()
        self.db.refresh(issue)

        # Auto-generate P1 task for critical auto-generated issues
        if (
            severity == IssueSeverity.CRITICAL
            and source in (IssueSource.AUTO_VALIDATION, IssueSource.AUTO_RULE, IssueSource.AUTO_PROFILING)
        ):
            try:
                from services.governance_auto_generation import GovernanceAutoGenerator
                GovernanceAutoGenerator(self.db).auto_task_from_critical_issue(
                    issue.id, raised_by
                )
            except Exception:
                import logging
                logging.getLogger(__name__).error(
                    f"Auto-task generation failed for critical issue {issue.id}",
                    exc_info=True,
                )

        return issue

    def get_issue(self, issue_id: UUID) -> Optional[Issue]:
        """Get issue by ID"""
        return self.db.query(Issue).filter(
            Issue.id == issue_id,
            Issue.deleted_at.is_(None)
        ).first()
    
    def get_issue_by_number(self, issue_number: str) -> Optional[Issue]:
        """Get issue by issue number"""
        return self.db.query(Issue).filter(
            Issue.issue_number == issue_number,
            Issue.deleted_at.is_(None)
        ).first()
    
    def get_issue_detail(self, issue_id: UUID) -> Optional[Issue]:
        """Get issue with all relationships loaded"""
        return self.db.query(Issue).options(
            joinedload(Issue.project),
            joinedload(Issue.wave),
            joinedload(Issue.dataset),
            joinedload(Issue.rule),
            joinedload(Issue.comments),
            joinedload(Issue.history),
            joinedload(Issue.decisions),
        ).filter(
            Issue.id == issue_id,
            Issue.deleted_at.is_(None)
        ).first()
    
    def list_issues(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Issue]:
        """List issues with filters"""
        query = self.db.query(Issue).filter(Issue.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                query = query.filter(Issue.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Issue.wave_id == filters['wave_id'])
            if 'dataset_id' in filters:
                query = query.filter(Issue.dataset_id == filters['dataset_id'])
            if 'rule_id' in filters:
                query = query.filter(Issue.rule_id == filters['rule_id'])
            if 'batch_id' in filters:
                query = query.filter(Issue.batch_id == filters['batch_id'])
            if 'parent_issue_id' in filters:
                query = query.filter(Issue.parent_issue_id == filters['parent_issue_id'])
            if 'issue_type' in filters:
                query = query.filter(Issue.issue_type == filters['issue_type'])
            if 'category' in filters:
                query = query.filter(Issue.category == filters['category'])
            if 'severity' in filters:
                query = query.filter(Issue.severity == filters['severity'])
            if 'status' in filters:
                query = query.filter(Issue.status == filters['status'])
            if 'source' in filters:
                query = query.filter(Issue.source == filters['source'])
            if 'is_auto_generated' in filters:
                query = query.filter(Issue.is_auto_generated == filters['is_auto_generated'])
            if 'raised_by' in filters:
                query = query.filter(Issue.raised_by == filters['raised_by'])
            if 'assigned_to' in filters:
                query = query.filter(Issue.assigned_to == filters['assigned_to'])
            if 'priority' in filters:
                query = query.filter(Issue.priority == filters['priority'])
            if 'operating_company_id' in filters:
                query = query.filter(Issue.operating_company_id == filters['operating_company_id'])
            if 'erp_system_id' in filters:
                query = query.filter(Issue.erp_system_id == filters['erp_system_id'])
            if 'erp_module_id' in filters:
                query = query.filter(Issue.erp_module_id == filters['erp_module_id'])
            if 'entity_type_id' in filters:
                query = query.filter(Issue.entity_type_id == filters['entity_type_id'])
            if 'sub_entity_type_id' in filters:
                query = query.filter(Issue.sub_entity_type_id == filters['sub_entity_type_id'])
            if 'tags' in filters:
                # Filter by any of the tags
                query = query.filter(Issue.tags.contains(filters['tags']))

        return query.order_by(Issue.created_at.desc()).offset(skip).limit(limit).all()
    
    def count_issues(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count issues with filters"""
        query = self.db.query(func.count(Issue.id)).filter(Issue.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                query = query.filter(Issue.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Issue.wave_id == filters['wave_id'])
            if 'dataset_id' in filters:
                query = query.filter(Issue.dataset_id == filters['dataset_id'])
            if 'status' in filters:
                query = query.filter(Issue.status == filters['status'])
            if 'severity' in filters:
                query = query.filter(Issue.severity == filters['severity'])
            if 'is_auto_generated' in filters:
                query = query.filter(Issue.is_auto_generated == filters['is_auto_generated'])
        
        return query.scalar()
    
    def update_issue(
        self,
        issue_id: UUID,
        updated_by: str,
        **kwargs
    ) -> Issue:
        """Update issue and track changes in history"""
        issue = self.get_issue(issue_id)
        if not issue:
            raise ValueError(f"Issue {issue_id} not found")
        
        # Track changes
        changes = []
        
        for field, new_value in kwargs.items():
            if new_value is not None and hasattr(issue, field):
                old_value = getattr(issue, field)
                
                if old_value != new_value:
                    # Create history entry
                    self._create_history_entry(
                        issue_id=issue_id,
                        field_name=field,
                        old_value=str(old_value) if old_value else None,
                        new_value=str(new_value),
                        change_type="updated",
                        change_description=f"{field} changed from '{old_value}' to '{new_value}'",
                        changed_by=updated_by
                    )
                    
                    setattr(issue, field, new_value)
                    changes.append(field)
        
        issue.updated_at = datetime.utcnow()
        issue.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(issue)
        
        return issue
    
    def delete_issue(self, issue_id: UUID, deleted_by: str) -> bool:
        """Soft delete issue"""
        issue = self.get_issue(issue_id)
        if not issue:
            return False
        
        issue.deleted_at = datetime.utcnow()
        issue.deleted_by = deleted_by
        
        self._create_history_entry(
            issue_id=issue_id,
            field_name="deleted",
            new_value="true",
            change_type="deleted",
            change_description=f"Issue deleted by {deleted_by}",
            changed_by=deleted_by
        )
        
        self.db.commit()
        return True
    
    # ========================================================================
    # Status Management
    # ========================================================================
    
    def change_status(
        self,
        issue_id: UUID,
        new_status: IssueStatus,
        changed_by: str,
        comment: Optional[str] = None
    ) -> Issue:
        """Change issue status with comment"""
        issue = self.get_issue(issue_id)
        if not issue:
            raise ValueError(f"Issue {issue_id} not found")
        
        old_status = issue.status
        issue.status = new_status
        issue.updated_by = changed_by
        issue.updated_at = datetime.utcnow()
        
        # Handle resolution
        if new_status == IssueStatus.RESOLVED and not issue.resolved_at:
            issue.resolved_at = datetime.utcnow()
            issue.resolved_by = changed_by
        
        # Create history entry
        self._create_history_entry(
            issue_id=issue_id,
            field_name="status",
            old_value=old_status.value,
            new_value=new_status.value,
            change_type="status_changed",
            change_description=f"Status changed from {old_status.value} to {new_status.value}",
            changed_by=changed_by
        )
        
        # Create status change comment if provided
        if comment:
            self.create_comment(
                issue_id=issue_id,
                comment=comment,
                commented_by=changed_by,
                comment_type=CommentType.STATUS_CHANGE,
                old_status=old_status.value,
                new_status=new_status.value
            )
        
        self.db.commit()
        self.db.refresh(issue)
        
        return issue
    
    def resolve_issue(
        self,
        issue_id: UUID,
        resolution: str,
        resolved_by: str
    ) -> Issue:
        """Resolve an issue"""
        issue = self.get_issue(issue_id)
        if not issue:
            raise ValueError(f"Issue {issue_id} not found")
        
        issue.resolution = resolution
        issue.resolved_by = resolved_by
        issue.resolved_at = datetime.utcnow()
        issue.status = IssueStatus.RESOLVED
        issue.updated_by = resolved_by
        issue.updated_at = datetime.utcnow()
        
        # Create resolution comment
        self.create_comment(
            issue_id=issue_id,
            comment=resolution,
            commented_by=resolved_by,
            comment_type=CommentType.RESOLUTION
        )
        
        self.db.commit()
        self.db.refresh(issue)
        
        return issue
    
    def reopen_issue(
        self,
        issue_id: UUID,
        reason: str,
        reopened_by: str
    ) -> Issue:
        """Reopen a resolved/closed issue"""
        issue = self.get_issue(issue_id)
        if not issue:
            raise ValueError(f"Issue {issue_id} not found")
        
        old_status = issue.status
        issue.status = IssueStatus.REOPENED
        issue.resolution = None
        issue.resolved_by = None
        issue.resolved_at = None
        issue.updated_by = reopened_by
        issue.updated_at = datetime.utcnow()
        
        # Create comment
        self.create_comment(
            issue_id=issue_id,
            comment=f"Issue reopened. Reason: {reason}",
            commented_by=reopened_by,
            comment_type=CommentType.STATUS_CHANGE,
            old_status=old_status.value,
            new_status=IssueStatus.REOPENED.value
        )
        
        self.db.commit()
        self.db.refresh(issue)
        
        return issue
    
    # ========================================================================
    # Assignment
    # ========================================================================
    
    def assign_issue(
        self,
        issue_id: UUID,
        assigned_to: str,
        assigned_by: str,
        comment: Optional[str] = None
    ) -> Issue:
        """Assign issue to user"""
        issue = self.get_issue(issue_id)
        if not issue:
            raise ValueError(f"Issue {issue_id} not found")
        
        old_assignee = issue.assigned_to
        issue.assigned_to = assigned_to
        issue.updated_by = assigned_by
        issue.updated_at = datetime.utcnow()
        
        # Create history entry
        self._create_history_entry(
            issue_id=issue_id,
            field_name="assigned_to",
            old_value=old_assignee,
            new_value=assigned_to,
            change_type="assigned",
            change_description=f"Assigned to {assigned_to}",
            changed_by=assigned_by
        )
        
        # Create comment
        comment_text = comment or f"Issue assigned to {assigned_to}"
        self.create_comment(
            issue_id=issue_id,
            comment=comment_text,
            commented_by=assigned_by,
            comment_type=CommentType.ASSIGNMENT
        )
        
        self.db.commit()
        self.db.refresh(issue)
        
        return issue
    
    # ========================================================================
    # Comments
    # ========================================================================
    
    def create_comment(
        self,
        issue_id: UUID,
        comment: str,
        commented_by: str,
        comment_type: CommentType = CommentType.COMMENT,
        parent_comment_id: Optional[UUID] = None,
        mentions: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        old_status: Optional[str] = None,
        new_status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> IssueComment:
        """Create a comment on an issue"""
        issue_comment = IssueComment(
            issue_id=issue_id,
            comment_type=comment_type,
            comment=comment,
            commented_by=commented_by,
            parent_comment_id=parent_comment_id,
            mentions=mentions or [],
            attachments=attachments or [],
            old_status=old_status,
            new_status=new_status,
            metadata=metadata or {}
        )
        
        self.db.add(issue_comment)
        self.db.commit()
        self.db.refresh(issue_comment)
        
        return issue_comment
    
    def update_comment(
        self,
        comment_id: UUID,
        comment: str,
        attachments: Optional[List[Dict[str, str]]] = None
    ) -> IssueComment:
        """Update a comment"""
        issue_comment = self.db.query(IssueComment).filter(
            IssueComment.id == comment_id,
            IssueComment.is_deleted == False  # noqa: E712
        ).first()
        
        if not issue_comment:
            raise ValueError(f"Comment {comment_id} not found")
        
        issue_comment.comment_text = comment
        if attachments is not None:
            issue_comment.attachments = attachments
        issue_comment.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(issue_comment)
        
        return issue_comment
    
    def delete_comment(self, comment_id: UUID) -> bool:
        """Soft delete a comment"""
        issue_comment = self.db.query(IssueComment).filter(
            IssueComment.id == comment_id
        ).first()
        
        if not issue_comment:
            return False
        
        issue_comment.is_deleted = True
        self.db.commit()
        
        return True
    
    def list_comments(
        self,
        issue_id: UUID,
        skip: int = 0,
        limit: int = 100,
        comment_type: Optional[CommentType] = None
    ) -> List[IssueComment]:
        """List comments for an issue"""
        query = self.db.query(IssueComment).filter(
            IssueComment.issue_id == issue_id,
            IssueComment.is_deleted == False  # noqa: E712
        )
        
        if comment_type:
            query = query.filter(IssueComment.comment_type == comment_type)
        
        return query.order_by(IssueComment.created_at.asc()).offset(skip).limit(limit).all()
    
    def count_comments(self, issue_id: UUID) -> int:
        """Count comments for an issue"""
        return self.db.query(func.count(IssueComment.id)).filter(
            IssueComment.issue_id == issue_id,
            IssueComment.is_deleted == False  # noqa: E712
        ).scalar()
    
    # ========================================================================
    # History
    # ========================================================================
    
    def list_history(
        self,
        issue_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[IssueHistory]:
        """List history for an issue"""
        return self.db.query(IssueHistory).filter(
            IssueHistory.issue_id == issue_id
        ).order_by(IssueHistory.changed_at.desc()).offset(skip).limit(limit).all()
    
    def count_history(self, issue_id: UUID) -> int:
        """Count history entries for an issue"""
        return self.db.query(func.count(IssueHistory.id)).filter(
            IssueHistory.issue_id == issue_id
        ).scalar()
    
    def _create_history_entry(
        self,
        issue_id: UUID,
        field_name: str,
        change_type: str,
        changed_by: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        old_value_json: Optional[Dict] = None,
        new_value_json: Optional[Dict] = None,
        change_description: Optional[str] = None
    ) -> IssueHistory:
        """Create a history entry"""
        history = IssueHistory(
            issue_id=issue_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
            old_value_json=old_value_json,
            new_value_json=new_value_json,
            change_type=change_type,
            change_description=change_description,
            changed_by=changed_by
        )
        
        self.db.add(history)
        return history
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def get_issue_statistics(
        self,
        filters: Optional[Dict[str, Any]] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get issue statistics"""
        base_query = self.db.query(Issue).filter(Issue.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                base_query = base_query.filter(Issue.project_id == filters['project_id'])
            if 'wave_id' in filters:
                base_query = base_query.filter(Issue.wave_id == filters['wave_id'])
        
        # Filter by date range
        since = datetime.utcnow() - timedelta(days=days)
        recent_query = base_query.filter(Issue.created_at >= since)
        
        # Total counts
        total_issues = base_query.count()
        
        # By status
        by_status = {}
        for status in IssueStatus:
            count = base_query.filter(Issue.status == status).count()
            by_status[status.value] = count
        
        # By severity
        by_severity = {}
        for severity in IssueSeverity:
            count = base_query.filter(Issue.severity == severity).count()
            by_severity[severity.value] = count
        
        # By type
        by_type = {}
        for issue_type in IssueType:
            count = base_query.filter(Issue.issue_type == issue_type).count()
            by_type[issue_type.value] = count
        
        # By source
        by_source = {}
        for source in IssueSource:
            count = base_query.filter(Issue.source == source).count()
            by_source[source.value] = count
        
        # Open issues
        open_issues = base_query.filter(Issue.status == IssueStatus.OPEN).count()
        
        # Auto-generated vs manual
        auto_generated = base_query.filter(Issue.is_auto_generated == True).count()
        manual = base_query.filter(Issue.is_auto_generated == False).count()
        
        # Resolved issues
        resolved_issues = base_query.filter(Issue.status == IssueStatus.RESOLVED).count()
        
        # Average resolution time
        resolved_with_time = base_query.filter(
            Issue.status == IssueStatus.RESOLVED,
            Issue.resolved_at.isnot(None)
        ).all()
        
        avg_resolution_time = None
        if resolved_with_time:
            total_hours = sum([
                (issue.resolved_at - issue.raised_at).total_seconds() / 3600
                for issue in resolved_with_time
            ])
            avg_resolution_time = total_hours / len(resolved_with_time)
        
        # Critical and high severity open issues
        critical_open = base_query.filter(
            Issue.severity == IssueSeverity.CRITICAL,
            Issue.status == IssueStatus.OPEN
        ).count()
        
        high_open = base_query.filter(
            Issue.severity == IssueSeverity.HIGH,
            Issue.status == IssueStatus.OPEN
        ).count()
        
        return {
            'total_issues': total_issues,
            'by_status': by_status,
            'by_severity': by_severity,
            'by_type': by_type,
            'by_source': by_source,
            'open_issues': open_issues,
            'auto_generated_issues': auto_generated,
            'manual_issues': manual,
            'resolved_issues': resolved_issues,
            'average_resolution_time_hours': avg_resolution_time,
            'critical_open': critical_open,
            'high_open': high_open
        }
    
    # ========================================================================
    # Helpers
    # ========================================================================
    
    def _generate_issue_number(self, project_id: UUID) -> str:
        """Generate next issue number scoped to project (unique per project)"""
        from src.models.platform_models import Project
        project = self.db.query(Project).filter(Project.id == project_id).first()
        prefix = "ISS"
        if project and project.project_name:
            prefix = project.project_name[:3].upper()

        # Find the highest existing number within THIS project only
        project_issues = self.db.query(Issue.issue_number).filter(
            Issue.project_id == project_id,
            Issue.issue_number.like(f"{prefix}-%")
        ).all()

        max_num = 0
        for (num_str,) in project_issues:
            try:
                n = int(num_str.split('-')[1])
                if n > max_num:
                    max_num = n
            except (IndexError, ValueError):
                pass

        return f"{prefix}-{max_num + 1:04d}"
