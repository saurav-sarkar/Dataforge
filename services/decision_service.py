"""
Decision Service - Decision management with approval workflow
Handles decisions, comments, history, and approval tracking
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from src.models.governance_models import (
    Decision, DecisionComment, DecisionHistory,
    DecisionStatus, DecisionType, DecisionImpact, CommentType
)


class DecisionService:
    """Service for decision management"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Decision CRUD Operations
    # ========================================================================
    
    def create_decision(
        self,
        project_id: UUID,
        title: str,
        description: str,
        decision_type: DecisionType,
        impact: DecisionImpact,
        proposed_by: str,
        wave_id: Optional[UUID] = None,
        dataset_id: Optional[UUID] = None,
        issue_id: Optional[UUID] = None,
        status: DecisionStatus = DecisionStatus.DRAFT,
        rationale: Optional[str] = None,
        alternatives_considered: Optional[List[str]] = None,
        requires_client_approval: bool = False,
        requires_technical_approval: bool = False,
        requires_business_approval: bool = True,
        evidence: Optional[Dict[str, Any]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Decision:
        """Create a new decision"""
        
        # Generate decision number
        decision_number = self._generate_decision_number(project_id)
        
        decision = Decision(
            decision_number=decision_number,
            project_id=project_id,
            wave_id=wave_id,
            dataset_id=dataset_id,
            issue_id=issue_id,
            title=title,
            description=description,
            decision_type=decision_type,
            impact=impact,
            status=status,
            proposed_by=proposed_by,
            rationale=rationale or '',
            alternatives_considered=alternatives_considered or [],
            requires_client_approval=requires_client_approval,
            requires_technical_approval=requires_technical_approval,
            requires_business_approval=requires_business_approval,
            attachments=attachments or [],
            tags=tags or [],
            created_by=proposed_by,
            updated_by=proposed_by
        )
        
        self.db.add(decision)
        self.db.flush()
        
        # Create initial history entry
        self._create_history_entry(
            decision_id=decision.id,
            field_name="status",
            new_value=status.value,
            change_type="created",
            change_description=f"Decision created by {proposed_by}",
            changed_by=proposed_by
        )
        
        self.db.commit()
        self.db.refresh(decision)

        from services.notification_helpers import notify_approval_requested
        notify_approval_requested(
            self.db, approval_type="DECISION", item_id=decision.id,
            requester_id=proposed_by, project_id=project_id,
            title_detail=title,
        )

        return decision

    def get_decision(self, decision_id: UUID) -> Optional[Decision]:
        """Get decision by ID"""
        return self.db.query(Decision).filter(
            Decision.id == decision_id,
            Decision.deleted_at.is_(None)
        ).first()
    
    def get_decision_by_number(self, decision_number: str) -> Optional[Decision]:
        """Get decision by decision number"""
        return self.db.query(Decision).filter(
            Decision.decision_number == decision_number,
            Decision.deleted_at.is_(None)
        ).first()
    
    def get_decision_detail(self, decision_id: UUID) -> Optional[Decision]:
        """Get decision with all relationships loaded"""
        return self.db.query(Decision).options(
            joinedload(Decision.project),
            joinedload(Decision.wave),
            joinedload(Decision.dataset),
            joinedload(Decision.issue),
            joinedload(Decision.comments),
            joinedload(Decision.history)
        ).filter(
            Decision.id == decision_id,
            Decision.deleted_at.is_(None)
        ).first()
    
    def list_decisions(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Decision]:
        """List decisions with filters"""
        query = self.db.query(Decision).filter(Decision.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                query = query.filter(Decision.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Decision.wave_id == filters['wave_id'])
            if 'dataset_id' in filters:
                query = query.filter(Decision.dataset_id == filters['dataset_id'])
            if 'issue_id' in filters:
                query = query.filter(Decision.issue_id == filters['issue_id'])
            if 'decision_type' in filters:
                query = query.filter(Decision.decision_type == filters['decision_type'])
            if 'impact' in filters:
                query = query.filter(Decision.impact == filters['impact'])
            if 'status' in filters:
                query = query.filter(Decision.status == filters['status'])
            if 'proposed_by' in filters:
                query = query.filter(Decision.proposed_by == filters['proposed_by'])
            if 'requires_client_approval' in filters:
                query = query.filter(Decision.requires_client_approval == filters['requires_client_approval'])
            if 'operating_company_id' in filters:
                query = query.filter(Decision.operating_company_id == filters['operating_company_id'])
            if 'erp_system_id' in filters:
                query = query.filter(Decision.erp_system_id == filters['erp_system_id'])
            if 'erp_module_id' in filters:
                query = query.filter(Decision.erp_module_id == filters['erp_module_id'])
            if 'entity_type_id' in filters:
                query = query.filter(Decision.entity_type_id == filters['entity_type_id'])
            if 'sub_entity_type_id' in filters:
                query = query.filter(Decision.sub_entity_type_id == filters['sub_entity_type_id'])
            if 'tags' in filters:
                query = query.filter(Decision.tags.contains(filters['tags']))

        return query.order_by(Decision.created_at.desc()).offset(skip).limit(limit).all()
    
    def count_decisions(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count decisions with filters"""
        query = self.db.query(func.count(Decision.id)).filter(Decision.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                query = query.filter(Decision.project_id == filters['project_id'])
            if 'wave_id' in filters:
                query = query.filter(Decision.wave_id == filters['wave_id'])
            if 'status' in filters:
                query = query.filter(Decision.status == filters['status'])
            if 'requires_client_approval' in filters:
                query = query.filter(Decision.requires_client_approval == filters['requires_client_approval'])
        
        return query.scalar()
    
    def update_decision(
        self,
        decision_id: UUID,
        updated_by: str,
        **kwargs
    ) -> Decision:
        """Update decision and track changes in history"""
        decision = self.get_decision(decision_id)
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        # Track changes
        for field, new_value in kwargs.items():
            if new_value is not None and hasattr(decision, field):
                old_value = getattr(decision, field)
                
                if old_value != new_value:
                    # Create history entry
                    self._create_history_entry(
                        decision_id=decision_id,
                        field_name=field,
                        old_value=str(old_value) if old_value else None,
                        new_value=str(new_value),
                        change_type="updated",
                        change_description=f"{field} changed from '{old_value}' to '{new_value}'",
                        changed_by=updated_by
                    )
                    
                    setattr(decision, field, new_value)
        
        decision.updated_at = datetime.utcnow()
        decision.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(decision)
        
        return decision
    
    def delete_decision(self, decision_id: UUID, deleted_by: str) -> bool:
        """Soft delete decision"""
        decision = self.get_decision(decision_id)
        if not decision:
            return False
        
        decision.deleted_at = datetime.utcnow()
        decision.deleted_by = deleted_by
        
        self._create_history_entry(
            decision_id=decision_id,
            field_name="deleted",
            new_value="true",
            change_type="deleted",
            change_description=f"Decision deleted by {deleted_by}",
            changed_by=deleted_by
        )
        
        self.db.commit()
        return True
    
    # ========================================================================
    # Workflow Management
    # ========================================================================
    
    def submit_for_approval(
        self,
        decision_id: UUID,
        submitted_by: str
    ) -> Decision:
        """Submit decision for approval"""
        decision = self.get_decision(decision_id)
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        if decision.status != DecisionStatus.DRAFT:
            raise ValueError(f"Can only submit draft decisions. Current status: {decision.status}")
        
        old_status = decision.status
        decision.status = DecisionStatus.PENDING_APPROVAL
        decision.updated_by = submitted_by
        decision.updated_at = datetime.utcnow()
        
        # Create history entry
        self._create_history_entry(
            decision_id=decision_id,
            field_name="status",
            old_value=old_status.value,
            new_value=DecisionStatus.PENDING_APPROVAL.value,
            change_type="submitted",
            change_description="Decision submitted for approval",
            changed_by=submitted_by
        )
        
        # Create comment
        self.create_comment(
            decision_id=decision_id,
            comment="Decision submitted for approval",
            commented_by=submitted_by,
            comment_type=CommentType.SYSTEM
        )
        
        self.db.commit()
        self.db.refresh(decision)

        from services.notification_helpers import notify_decision_submitted
        notify_decision_submitted(self.db, decision, user_id=submitted_by)

        return decision

    def approve_decision(
        self,
        decision_id: UUID,
        approved: bool,
        approved_by: str,
        approval_notes: Optional[str] = None,
        approval_type: str = "business"  # business, technical, client
    ) -> Decision:
        """Approve or reject a decision"""
        decision = self.get_decision(decision_id)
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        if decision.status != DecisionStatus.PENDING_APPROVAL:
            raise ValueError(f"Can only approve pending decisions. Current status: {decision.status}")
        
        old_status = decision.status
        
        if approved:
            # Handle different approval types
            if approval_type == "client":
                decision.client_approved_by = approved_by
                decision.client_approved_at = datetime.utcnow()
                decision.client_approval_notes = approval_notes
            else:
                decision.approved_by = approved_by
                decision.approved_at = datetime.utcnow()
                decision.approval_notes = approval_notes
            
            # Check if all required approvals are met
            approvals_met = True
            if decision.requires_client_approval and not decision.client_approved_by:
                approvals_met = False
            
            if approvals_met:
                decision.status = DecisionStatus.APPROVED
            
        else:
            # Rejection
            decision.status = DecisionStatus.REJECTED
            decision.approved_by = approved_by
            decision.approved_at = datetime.utcnow()
            decision.approval_notes = approval_notes
        
        decision.updated_by = approved_by
        decision.updated_at = datetime.utcnow()
        
        # Create history entry
        self._create_history_entry(
            decision_id=decision_id,
            field_name="status",
            old_value=old_status.value,
            new_value=decision.status.value,
            change_type="approval",
            change_description=f"Decision {'approved' if approved else 'rejected'} by {approved_by}",
            changed_by=approved_by
        )
        
        # Create comment
        comment_text = approval_notes or f"Decision {'approved' if approved else 'rejected'}"
        self.create_comment(
            decision_id=decision_id,
            comment=comment_text,
            commented_by=approved_by,
            comment_type=CommentType.SYSTEM
        )
        
        self.db.commit()
        self.db.refresh(decision)

        from services.notification_helpers import notify_approval_completed
        notify_approval_completed(
            self.db, approval_type="DECISION", item_id=decision.id,
            approved=approved, reviewer_id=approved_by,
            project_id=decision.project_id,
            title_detail=decision.title,
            rejection_reason=approval_notes if not approved else None,
        )

        return decision

    def implement_decision(
        self,
        decision_id: UUID,
        implemented_by: str,
        implementation_notes: Optional[str] = None
    ) -> Decision:
        """Mark decision as implemented"""
        decision = self.get_decision(decision_id)
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        if decision.status != DecisionStatus.APPROVED:
            raise ValueError(f"Can only implement approved decisions. Current status: {decision.status}")
        
        # ── SECURITY: 24-hour cooling-off for project deletion decisions ──
        # Project deletion decisions are tagged with "project_deletion" in tags.
        # This server-side guard prevents premature execution even if the
        # frontend check is bypassed (API call, script, etc.).
        if self._is_project_deletion_decision(decision):
            cooling_off_deadline = decision.proposed_at + timedelta(hours=24)
            now = datetime.utcnow()
            if now < cooling_off_deadline:
                remaining = cooling_off_deadline - now
                hours_left = remaining.total_seconds() / 3600
                raise PermissionError(
                    f"COOLING_OFF_ACTIVE: Project deletion decisions require a mandatory "
                    f"24-hour cooling-off period. Approximately {hours_left:.1f} hours remaining. "
                    f"Earliest implementation: {cooling_off_deadline.strftime('%Y-%m-%d %H:%M:%S')} UTC"
                )
        
        old_status = decision.status
        decision.status = DecisionStatus.IMPLEMENTED
        decision.implemented_by = implemented_by
        decision.implemented_at = datetime.utcnow()
        decision.implementation_notes = implementation_notes
        decision.updated_by = implemented_by
        decision.updated_at = datetime.utcnow()
        
        # Create history entry
        self._create_history_entry(
            decision_id=decision_id,
            field_name="status",
            old_value=old_status.value,
            new_value=DecisionStatus.IMPLEMENTED.value,
            change_type="implemented",
            change_description=f"Decision implemented by {implemented_by}",
            changed_by=implemented_by
        )
        
        # Create comment
        comment_text = implementation_notes or "Decision implemented"
        self.create_comment(
            decision_id=decision_id,
            comment=comment_text,
            commented_by=implemented_by,
            comment_type=CommentType.SYSTEM
        )
        
        self.db.commit()
        self.db.refresh(decision)

        from services.notification_helpers import notify_decision_implemented
        notify_decision_implemented(self.db, decision, user_id=implemented_by)

        # Auto-generate implementation task
        try:
            from services.governance_auto_generation import GovernanceAutoGenerator
            GovernanceAutoGenerator(self.db).auto_task_from_decision(
                decision.id, implemented_by
            )
        except Exception:
            import logging
            logging.getLogger(__name__).error(
                f"Auto-task generation failed for decision {decision_id}",
                exc_info=True,
            )

        return decision

    def supersede_decision(
        self,
        decision_id: UUID,
        superseded_by_id: UUID,
        superseded_by_user: str,
        reason: Optional[str] = None
    ) -> Decision:
        """Mark decision as superseded by another decision"""
        decision = self.get_decision(decision_id)
        if not decision:
            raise ValueError(f"Decision {decision_id} not found")
        
        old_status = decision.status
        decision.status = DecisionStatus.SUPERSEDED
        decision.superseded_by_id = superseded_by_id
        decision.updated_by = superseded_by_user
        decision.updated_at = datetime.utcnow()
        
        # Update the superseding decision
        superseding = self.get_decision(superseded_by_id)
        if superseding:
            superseding.supersedes_id = decision_id
        
        # Create history entry
        self._create_history_entry(
            decision_id=decision_id,
            field_name="status",
            old_value=old_status.value,
            new_value=DecisionStatus.SUPERSEDED.value,
            change_type="superseded",
            change_description=f"Decision superseded by {superseded_by_id}",
            changed_by=superseded_by_user
        )
        
        # Create comment
        comment_text = reason or f"Decision superseded by {superseded_by_id}"
        self.create_comment(
            decision_id=decision_id,
            comment=comment_text,
            commented_by=superseded_by_user,
            comment_type=CommentType.SYSTEM
        )
        
        self.db.commit()
        self.db.refresh(decision)

        from services.notification_helpers import notify_approval_completed
        notify_approval_completed(
            self.db, approval_type="DECISION", item_id=decision.id,
            approved=False, reviewer_id=superseded_by_user,
            project_id=decision.project_id,
            title_detail=f"{decision.title} (superseded)",
            rejection_reason=reason,
        )

        return decision

    # ========================================================================
    # Comments
    # ========================================================================
    
    def create_comment(
        self,
        decision_id: UUID,
        comment: str,
        commented_by: str,
        comment_type: CommentType = CommentType.COMMENT,
        parent_comment_id: Optional[UUID] = None,
        mentions: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, str]]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> DecisionComment:
        """Create a comment on a decision"""
        decision_comment = DecisionComment(
            decision_id=decision_id,
            comment_type=comment_type,
            comment=comment,
            commented_by=commented_by,
            parent_comment_id=parent_comment_id,
            mentions=mentions or [],
            attachments=attachments or [],
            metadata=metadata or {}
        )
        
        self.db.add(decision_comment)
        self.db.commit()
        self.db.refresh(decision_comment)
        
        return decision_comment
    
    def update_comment(
        self,
        comment_id: UUID,
        comment: str,
        attachments: Optional[List[Dict[str, str]]] = None
    ) -> DecisionComment:
        """Update a comment"""
        decision_comment = self.db.query(DecisionComment).filter(
            DecisionComment.id == comment_id,
            DecisionComment.deleted_at.is_(None)
        ).first()
        
        if not decision_comment:
            raise ValueError(f"Comment {comment_id} not found")
        
        decision_comment.comment = comment
        if attachments is not None:
            decision_comment.attachments = attachments
        decision_comment.is_edited = True
        decision_comment.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(decision_comment)
        
        return decision_comment
    
    def delete_comment(self, comment_id: UUID) -> bool:
        """Soft delete a comment"""
        decision_comment = self.db.query(DecisionComment).filter(
            DecisionComment.id == comment_id
        ).first()
        
        if not decision_comment:
            return False
        
        decision_comment.deleted_at = datetime.utcnow()
        self.db.commit()
        
        return True
    
    def list_comments(
        self,
        decision_id: UUID,
        skip: int = 0,
        limit: int = 100,
        comment_type: Optional[CommentType] = None
    ) -> List[DecisionComment]:
        """List comments for a decision"""
        query = self.db.query(DecisionComment).filter(
            DecisionComment.decision_id == decision_id,
            DecisionComment.deleted_at.is_(None)
        )
        
        if comment_type:
            query = query.filter(DecisionComment.comment_type == comment_type)
        
        return query.order_by(DecisionComment.created_at.asc()).offset(skip).limit(limit).all()
    
    def count_comments(self, decision_id: UUID) -> int:
        """Count comments for a decision"""
        return self.db.query(func.count(DecisionComment.id)).filter(
            DecisionComment.decision_id == decision_id,
            DecisionComment.deleted_at.is_(None)
        ).scalar()
    
    # ========================================================================
    # History
    # ========================================================================
    
    def list_history(
        self,
        decision_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[DecisionHistory]:
        """List history for a decision"""
        return self.db.query(DecisionHistory).filter(
            DecisionHistory.decision_id == decision_id
        ).order_by(DecisionHistory.changed_at.desc()).offset(skip).limit(limit).all()
    
    def count_history(self, decision_id: UUID) -> int:
        """Count history entries for a decision"""
        return self.db.query(func.count(DecisionHistory.id)).filter(
            DecisionHistory.decision_id == decision_id
        ).scalar()
    
    def _create_history_entry(
        self,
        decision_id: UUID,
        field_name: str,
        change_type: str,
        changed_by: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        old_value_json: Optional[Dict] = None,
        new_value_json: Optional[Dict] = None,
        change_description: Optional[str] = None
    ) -> DecisionHistory:
        """Create a history entry"""
        history = DecisionHistory(
            decision_id=decision_id,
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
    
    def get_decision_statistics(
        self,
        filters: Optional[Dict[str, Any]] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get decision statistics"""
        base_query = self.db.query(Decision).filter(Decision.deleted_at.is_(None))
        
        if filters:
            if 'project_id' in filters:
                base_query = base_query.filter(Decision.project_id == filters['project_id'])
            if 'wave_id' in filters:
                base_query = base_query.filter(Decision.wave_id == filters['wave_id'])
        
        # Filter by date range
        since = datetime.utcnow() - timedelta(days=days)
        recent_query = base_query.filter(Decision.created_at >= since)
        
        # Total counts
        total_decisions = base_query.count()
        
        # By status
        by_status = {}
        for status in DecisionStatus:
            count = base_query.filter(Decision.status == status).count()
            by_status[status.value] = count
        
        # By type
        by_type = {}
        for decision_type in DecisionType:
            count = base_query.filter(Decision.decision_type == decision_type).count()
            by_type[decision_type.value] = count
        
        # By impact
        by_impact = {}
        for impact in DecisionImpact:
            count = base_query.filter(Decision.impact == impact).count()
            by_impact[impact.value] = count
        
        # Pending approval
        pending_approval = base_query.filter(
            Decision.status == DecisionStatus.PENDING_APPROVAL
        ).count()
        
        # Approved
        approved_decisions = base_query.filter(
            Decision.status == DecisionStatus.APPROVED
        ).count()
        
        # Implemented
        implemented_decisions = base_query.filter(
            Decision.status == DecisionStatus.IMPLEMENTED
        ).count()
        
        # Requiring client approval
        requiring_client_approval = base_query.filter(
            Decision.requires_client_approval == True,
            Decision.client_approved_by.is_(None)
        ).count()
        
        # Average approval time
        approved_with_time = base_query.filter(
            Decision.status.in_([DecisionStatus.APPROVED, DecisionStatus.IMPLEMENTED]),
            Decision.approved_at.isnot(None)
        ).all()
        
        avg_approval_time = None
        if approved_with_time:
            total_hours = sum([
                (decision.approved_at - decision.proposed_at).total_seconds() / 3600
                for decision in approved_with_time
            ])
            avg_approval_time = total_hours / len(approved_with_time)
        
        return {
            'total_decisions': total_decisions,
            'by_status': by_status,
            'by_type': by_type,
            'by_impact': by_impact,
            'pending_approval': pending_approval,
            'approved_decisions': approved_decisions,
            'implemented_decisions': implemented_decisions,
            'requiring_client_approval': requiring_client_approval,
            'average_approval_time_hours': avg_approval_time
        }
    
    # ========================================================================
    # Helpers
    # ========================================================================
    
    def _is_project_deletion_decision(self, decision: Decision) -> bool:
        """
        Check if a decision is a project deletion decision.
        
        Project deletion decisions are identified by:
        1. Tag "project_deletion" in the tags JSONB array
        2. OR metadata containing deletion_target == "project" (future-proof)
        
        Returns True if the decision governs a project deletion workflow.
        """
        # Check tags (primary mechanism - JSONB array)
        if decision.tags and isinstance(decision.tags, list):
            if "project_deletion" in decision.tags:
                return True
        
        # Check metadata if column exists (future-proof for when metadata column is added)
        if hasattr(decision, 'metadata') and decision.metadata:
            if isinstance(decision.metadata, dict):
                if decision.metadata.get("deletion_target") == "project":
                    return True
        
        return False
    
    def _generate_decision_number(self, project_id: UUID) -> str:
        """Generate next decision number for project"""
        # Get project code (first 3 letters of project name or use DEC)
        from src.models.platform_models import Project
        project = self.db.query(Project).filter(Project.id == project_id).first()
        prefix = "DEC"
        if project and project.project_name:
            prefix = project.project_name[:3].upper()
        
        # Get last decision number for this project
        last_decision = self.db.query(Decision).filter(
            Decision.project_id == project_id
        ).order_by(Decision.created_at.desc()).first()
        
        if last_decision and last_decision.decision_number:
            # Extract number and increment
            try:
                last_num = int(last_decision.decision_number.split('-')[1])
                next_num = last_num + 1
            except:
                next_num = 1
        else:
            next_num = 1
        
        return f"{prefix}-{next_num:04d}"
