"""
Mapping Approval Service (Phase 3 Enhanced)

Service for managing mapping approval workflows:
- Find matching approval rules (scope-based)
- Initiate approval workflows
- Process approval/rejection actions
- Get pending approvals for users
- Track approval status

Location: services/mapping_approval_service.py
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, update

from src.models.table_registry_clientdata_models import SourceToLoadMapping
from src.models.mapping_governance_models import (
    MappingVersion,
    MappingApproval,
    MappingApprovalRule,
    MappingChangelog,
)
from schemas.mapping_governance_schemas import (
    ApprovalActionRequest,
    RejectActionRequest,
    ApprovalStatusResponse,
    InitiateApprovalRequest,
    InitiateApprovalResponse,
    MappingApprovalResponse,
    PendingApprovalsForUser,
)

import structlog

logger = structlog.get_logger(__name__)


class MappingApprovalService:
    """
    Service for managing mapping approval workflows.
    
    Features:
    - Scope-based rule matching (entity_type, erp_module, opco)
    - Sequential approval workflow
    - Approval/rejection with notes
    - Auto-baseline on completion
    - Pending approvals dashboard
    """
    
    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db
    
    # =========================================================================
    # RULE MATCHING
    # =========================================================================
    
    def find_matching_rule(
        self,
        project_id: UUID,
        entity_type_id: Optional[UUID] = None,
        erp_module_id: Optional[UUID] = None,
        operating_company_id: Optional[UUID] = None,
    ) -> Optional[MappingApprovalRule]:
        """
        Find the best matching approval rule for a mapping.
        
        Priority order (highest to lowest):
        1. Exact match: entity_type + erp_module + opco
        2. Match: entity_type + erp_module
        3. Match: entity_type + opco
        4. Match: erp_module + opco
        5. Match: entity_type only
        6. Match: erp_module only
        7. Match: opco only
        8. Catch-all: applies_to_all = true
        """
        rules = self.db.query(MappingApprovalRule).filter(
            and_(
                or_(
                    MappingApprovalRule.project_id == project_id,
                    MappingApprovalRule.project_id.is_(None),  # Global rules
                ),
                MappingApprovalRule.is_active == True,
            )
        ).order_by(desc(MappingApprovalRule.priority)).all()
        
        # Score and rank rules
        best_rule = None
        best_score = -1
        
        for rule in rules:
            score = self._calculate_rule_score(
                rule,
                entity_type_id,
                erp_module_id,
                operating_company_id,
            )
            
            if score > best_score:
                best_score = score
                best_rule = rule
        
        return best_rule
    
    def _calculate_rule_score(
        self,
        rule: MappingApprovalRule,
        entity_type_id: Optional[UUID],
        erp_module_id: Optional[UUID],
        operating_company_id: Optional[UUID],
    ) -> int:
        """
        Calculate how well a rule matches the given criteria.
        
        Returns:
            Score from 0-100, where higher is better match.
            -1 means no match at all.
        """
        # Check if rule applies at all
        if rule.applies_to_all:
            return 10 + rule.priority
        
        # Check for mismatches
        if rule.entity_type_id and rule.entity_type_id != entity_type_id:
            return -1
        if rule.erp_module_id and rule.erp_module_id != erp_module_id:
            return -1
        if rule.operating_company_id and rule.operating_company_id != operating_company_id:
            return -1
        
        # Calculate match score
        score = 0
        
        if rule.entity_type_id and rule.entity_type_id == entity_type_id:
            score += 30
        if rule.erp_module_id and rule.erp_module_id == erp_module_id:
            score += 30
        if rule.operating_company_id and rule.operating_company_id == operating_company_id:
            score += 30
        
        score += rule.priority
        
        if score == rule.priority:
            return -1
        
        return score
    
    # =========================================================================
    # WORKFLOW INITIATION
    # =========================================================================
    
    def initiate_approval_workflow(
        self,
        version_id: UUID,
        initiated_by: str,
    ) -> InitiateApprovalResponse:
        """
        Initiate an approval workflow for a version.
        """
        # Get version
        version = self._get_version(version_id)
        if not version:
            return InitiateApprovalResponse(
                success=False,
                message="Version not found",
                error_message=f"Version {version_id} not found",
            )
        
        # Check if already has approvals
        existing = self._get_approvals_for_version(version_id)
        if existing:
            return InitiateApprovalResponse(
                success=False,
                message="Workflow already initiated",
                error_message="This version already has an approval workflow",
            )
        
        # Get mapping to find project scope
        mapping = self._get_mapping(version.mapping_id)
        if not mapping:
            return InitiateApprovalResponse(
                success=False,
                message="Mapping not found",
                error_message=f"Mapping {version.mapping_id} not found",
            )
        
        # Find matching rule
        rule = self.find_matching_rule(
            project_id=mapping.project_id,
            entity_type_id=getattr(mapping, 'entity_type_id', None),
            erp_module_id=getattr(mapping, 'erp_module_id', None),
            operating_company_id=getattr(mapping, 'operating_company_id', None),
        )
        
        if not rule:
            # No approval required
            version.baseline_status = 'approved'
            self.db.add(version)
            self.db.commit()
            
            return InitiateApprovalResponse(
                success=True,
                message="No approval rule found - auto-approved",
                required_approvals=0,
                total_steps=0,
            )
        
        # Create approval records
        approval_ids = []
        approval_sequence = rule.approval_sequence
        
        for step_config in approval_sequence:
            step_number = step_config.get('step', 1)
            is_first_step = step_number == 1
            
            due_at = None
            if rule.approval_timeout_hours:
                due_at = datetime.utcnow() + timedelta(hours=rule.approval_timeout_hours)
            
            approval = MappingApproval(
                mapping_id=mapping.id,
                version_id=version_id,
                rule_id=rule.id,
                step_number=step_number,
                approval_type=step_config.get('approval_type', 'general'),
                required_role_code=step_config.get('role_code'),
                approval_status='pending' if is_first_step else 'waiting',
                due_at=due_at if is_first_step else None,
            )
            
            self.db.add(approval)
            self.db.flush()
            approval_ids.append(str(approval.id))
        
        # Update version status
        version.baseline_status = 'pending_approval'
        self.db.add(version)
        
        # Log changelog
        self._log_changelog(
            mapping_id=mapping.id,
            version_id=version_id,
            change_type='approval_action',
            change_description=f"Approval workflow initiated with rule '{rule.rule_code}'",
            changed_by=initiated_by,
        )
        
        self.db.commit()
        
        logger.info(
            "approval_workflow_initiated",
            version_id=str(version_id),
            rule_code=rule.rule_code,
            total_steps=len(approval_sequence),
            initiated_by=initiated_by,
        )
        
        return InitiateApprovalResponse(
            success=True,
            approval_ids=approval_ids,
            rule_used=rule.rule_code,
            required_approvals=rule.min_approvals_required,
            total_steps=len(approval_sequence),
            message=f"Approval workflow initiated with {len(approval_sequence)} steps",
        )
    
    # =========================================================================
    # APPROVAL ACTIONS
    # =========================================================================
    
    def approve(
        self,
        approval_id: UUID,
        approver_user_id: UUID,
        approver_username: str,
        approver_role_code: str,
        request: ApprovalActionRequest,
    ) -> MappingApproval:
        """Approve a pending approval."""
        approval = self._get_approval(approval_id)
        if not approval:
            raise ValueError(f"Approval {approval_id} not found")
        
        if approval.approval_status != 'pending':
            raise ValueError(
                f"Cannot approve: status is '{approval.approval_status}', expected 'pending'"
            )
        
        if approval.required_role_code != approver_role_code:
            logger.warning(
                "approval_role_mismatch",
                required=approval.required_role_code,
                provided=approver_role_code,
            )
        
        # Update approval
        approval.approval_status = 'approved'
        approval.approver_user_id = approver_user_id
        approval.approver_username = approver_username
        approval.approver_role_code = approver_role_code
        approval.decision_at = datetime.utcnow()
        approval.decision_notes = request.notes
        
        self.db.add(approval)
        
        # Get rule to check settings
        rule = self._get_rule(approval.rule_id) if approval.rule_id else None
        
        # Activate next step if sequential
        if rule and rule.require_sequential:
            self._activate_next_step(approval.version_id, approval.step_number)
        
        # Check if all approvals complete
        all_approved = self._check_all_approved(approval.version_id)
        
        # Auto-baseline if configured
        if all_approved and rule and rule.auto_approve_on_all:
            self._auto_baseline_version(approval.version_id, approver_username)
        
        # Log changelog
        self._log_changelog(
            mapping_id=approval.mapping_id,
            version_id=approval.version_id,
            change_type='approval_action',
            change_description=f"Step {approval.step_number} approved by {approver_username}",
            changed_by=approver_username,
        )
        
        self.db.commit()
        self.db.refresh(approval)
        
        logger.info(
            "approval_approved",
            approval_id=str(approval_id),
            step=approval.step_number,
            approver=approver_username,
            all_approved=all_approved,
        )
        
        return approval
    
    def reject(
        self,
        approval_id: UUID,
        rejector_user_id: UUID,
        rejector_username: str,
        rejector_role_code: str,
        request: RejectActionRequest,
    ) -> MappingApproval:
        """Reject an approval."""
        approval = self._get_approval(approval_id)
        if not approval:
            raise ValueError(f"Approval {approval_id} not found")
        
        if approval.approval_status != 'pending':
            raise ValueError(
                f"Cannot reject: status is '{approval.approval_status}', expected 'pending'"
            )
        
        # Update approval
        approval.approval_status = 'rejected'
        approval.approver_user_id = rejector_user_id
        approval.approver_username = rejector_username
        approval.approver_role_code = rejector_role_code
        approval.decision_at = datetime.utcnow()
        approval.rejection_reason = request.rejection_reason
        
        self.db.add(approval)
        
        # Update version status to rejected
        version = self._get_version(approval.version_id)
        if version:
            version.baseline_status = 'rejected'
            self.db.add(version)
        
        # Log changelog
        self._log_changelog(
            mapping_id=approval.mapping_id,
            version_id=approval.version_id,
            change_type='approval_action',
            change_description=f"Step {approval.step_number} rejected by {rejector_username}: {request.rejection_reason}",
            changed_by=rejector_username,
        )
        
        self.db.commit()
        self.db.refresh(approval)
        
        logger.info(
            "approval_rejected",
            approval_id=str(approval_id),
            step=approval.step_number,
            rejector=rejector_username,
            reason=request.rejection_reason,
        )
        
        return approval
    
    # =========================================================================
    # STATUS QUERIES
    # =========================================================================
    
    def get_approval_status(self, version_id: UUID) -> ApprovalStatusResponse:
        """Get overall approval status for a version."""
        approvals = self._get_approvals_for_version(version_id)
        
        if not approvals:
            return ApprovalStatusResponse(
                has_approvals=False,
                total_steps=0,
                approved_count=0,
                pending_count=0,
                rejected=False,
                all_approved=False,
                steps=[],
            )
        
        approved_count = sum(1 for a in approvals if a.approval_status == 'approved')
        pending_count = sum(1 for a in approvals if a.approval_status == 'pending')
        rejected = any(a.approval_status == 'rejected' for a in approvals)
        
        steps = []
        for a in approvals:
            steps.append({
                'step': a.step_number,
                'approval_type': a.approval_type,
                'required_role': a.required_role_code,
                'status': a.approval_status,
                'approver': a.approver_username,
                'decision_at': a.decision_at.isoformat() if a.decision_at else None,
            })
        
        return ApprovalStatusResponse(
            has_approvals=True,
            total_steps=len(approvals),
            approved_count=approved_count,
            pending_count=pending_count,
            rejected=rejected,
            all_approved=approved_count == len(approvals),
            steps=steps,
        )
    
    def get_pending_for_user(
        self,
        user_id: UUID,
        username: str,
        user_roles: List[str],
        project_id: Optional[UUID] = None,
        limit: int = 50,
    ) -> PendingApprovalsForUser:
        """Get all pending approvals for a user based on their roles."""
        query = self.db.query(MappingApproval).filter(
            and_(
                MappingApproval.approval_status == 'pending',
                MappingApproval.required_role_code.in_(user_roles),
            )
        )

        if project_id:
            # Cross-DB filter: get mapping IDs for this project from Client Data DB
            project_mapping_ids = [
                row[0] for row in self.clientdata_db.query(SourceToLoadMapping.id).filter(
                    SourceToLoadMapping.project_id == project_id
                ).all()
            ]
            query = query.filter(MappingApproval.mapping_id.in_(project_mapping_ids))

        approvals = query.order_by(MappingApproval.created_at).limit(limit).all()
        
        approval_responses = []
        for a in approvals:
            approval_responses.append(MappingApprovalResponse(
                id=a.id,
                mapping_id=a.mapping_id,
                version_id=a.version_id,
                rule_id=a.rule_id,
                step_number=a.step_number,
                approval_type=a.approval_type,
                required_role_code=a.required_role_code,
                approval_status=a.approval_status,
                due_at=a.due_at,
                created_at=a.created_at,
                updated_at=a.updated_at,
            ))
        
        return PendingApprovalsForUser(
            user_id=user_id,
            username=username,
            user_roles=user_roles,
            pending_approvals=approval_responses,
            total_count=len(approval_responses),
        )
    
    def get_approvals_for_mapping(
        self,
        mapping_id: UUID,
        version_id: Optional[UUID] = None,
    ) -> List[MappingApproval]:
        """Get all approvals for a mapping, optionally filtered by version."""
        query = self.db.query(MappingApproval).filter(
            MappingApproval.mapping_id == mapping_id
        )
        
        if version_id:
            query = query.filter(MappingApproval.version_id == version_id)
        
        return query.order_by(MappingApproval.step_number).all()
    
    # =========================================================================
    # APPROVAL RULES CRUD
    # =========================================================================
    
    def create_rule(
        self,
        rule_data: Dict[str, Any],
        created_by: str,
    ) -> MappingApprovalRule:
        """Create a new approval rule."""
        rule = MappingApprovalRule(
            **rule_data,
            created_by=created_by,
        )
        
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        
        logger.info(
            "approval_rule_created",
            rule_code=rule.rule_code,
            created_by=created_by,
        )
        
        return rule
    
    def get_rule(self, rule_id: UUID) -> Optional[MappingApprovalRule]:
        """Get an approval rule by ID."""
        return self.db.query(MappingApprovalRule).filter(
            MappingApprovalRule.id == rule_id
        ).first()
    
    def list_rules(
        self,
        project_id: Optional[UUID] = None,
        include_global: bool = True,
        active_only: bool = True,
    ) -> List[MappingApprovalRule]:
        """List approval rules."""
        query = self.db.query(MappingApprovalRule)
        
        conditions = []
        if project_id:
            if include_global:
                conditions.append(
                    or_(
                        MappingApprovalRule.project_id == project_id,
                        MappingApprovalRule.project_id.is_(None),
                    )
                )
            else:
                conditions.append(MappingApprovalRule.project_id == project_id)
        
        if active_only:
            conditions.append(MappingApprovalRule.is_active == True)
        
        if conditions:
            query = query.filter(and_(*conditions))
        
        return query.order_by(desc(MappingApprovalRule.priority)).all()
    
    def update_rule(
        self,
        rule_id: UUID,
        updates: Dict[str, Any],
    ) -> Optional[MappingApprovalRule]:
        """Update an approval rule."""
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        
        for key, value in updates.items():
            if hasattr(rule, key) and value is not None:
                setattr(rule, key, value)
        
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        
        return rule
    
    def delete_rule(self, rule_id: UUID) -> bool:
        """Soft delete an approval rule."""
        rule = self.get_rule(rule_id)
        if not rule:
            return False
        
        rule.is_active = False
        self.db.add(rule)
        self.db.commit()
        
        return True
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _get_version(self, version_id: UUID) -> Optional[MappingVersion]:
        """Get a version by ID."""
        return self.db.query(MappingVersion).filter(
            MappingVersion.id == version_id
        ).first()
    
    def _get_mapping(self, mapping_id: UUID) -> Optional[SourceToLoadMapping]:
        """Get a mapping by ID (Client Data DB)."""
        return self.clientdata_db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id
        ).first()
    
    def _get_approval(self, approval_id: UUID) -> Optional[MappingApproval]:
        """Get an approval by ID."""
        return self.db.query(MappingApproval).filter(
            MappingApproval.id == approval_id
        ).first()
    
    def _get_rule(self, rule_id: UUID) -> Optional[MappingApprovalRule]:
        """Get a rule by ID."""
        return self.db.query(MappingApprovalRule).filter(
            MappingApprovalRule.id == rule_id
        ).first()
    
    def _get_approvals_for_version(
        self,
        version_id: UUID,
    ) -> List[MappingApproval]:
        """Get all approvals for a version."""
        return self.db.query(MappingApproval).filter(
            MappingApproval.version_id == version_id
        ).order_by(MappingApproval.step_number).all()
    
    def _activate_next_step(
        self,
        version_id: UUID,
        current_step: int,
    ) -> None:
        """Activate the next step in sequential workflow."""
        next_step_number = current_step + 1
        
        self.db.query(MappingApproval).filter(
            and_(
                MappingApproval.version_id == version_id,
                MappingApproval.step_number == next_step_number,
                MappingApproval.approval_status == 'waiting',
            )
        ).update({'approval_status': 'pending'})
    
    def _check_all_approved(self, version_id: UUID) -> bool:
        """Check if all approvals for a version are approved."""
        non_approved = self.db.query(MappingApproval).filter(
            and_(
                MappingApproval.version_id == version_id,
                MappingApproval.approval_status != 'approved',
            )
        ).count()
        return non_approved == 0
    
    def _auto_baseline_version(
        self,
        version_id: UUID,
        approved_by: str,
    ) -> None:
        """Auto-baseline a version after all approvals."""
        version = self._get_version(version_id)
        if version and version.baseline_status == 'pending_approval':
            version.baseline_status = 'approved'
            version.baselined_at = datetime.utcnow()
            version.baselined_by = f"Auto-baseline after approval by {approved_by}"
            self.db.add(version)
    
    def _log_changelog(
        self,
        mapping_id: UUID,
        version_id: UUID,
        change_type: str,
        change_description: str,
        changed_by: Optional[str] = None,
    ) -> None:
        """Log a changelog entry."""
        changelog = MappingChangelog(
            mapping_id=mapping_id,
            version_id=version_id,
            change_type=change_type,
            change_description=change_description,
            changed_by=changed_by,
            changed_at=datetime.utcnow(),
        )
        self.db.add(changelog)
