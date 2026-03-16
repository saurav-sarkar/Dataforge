"""
Sign-off Service
Manages multi-stage business approval workflows with gating logic
"""
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from fastapi import HTTPException, status

from src.models.sign_off_models import (
    WorkflowSignOff,
    SignOffStage,
    SignOffRole,
    SignOffStatus
)
from src.models.oracle_models import OracleLoadJob
from src.models.reconciliation_models import Reconciliation


class SignOffService:
    """Service for multi-stage sign-off workflows"""
    
    # Define stage prerequisites and required roles
    STAGE_REQUIREMENTS = {
        SignOffStage.DATA_MAPPING: {
            "required_roles": [SignOffRole.DATA_STEWARD, SignOffRole.FUNCTIONAL_CONSULTANT],
            "prerequisites": [],
            "min_approvals": 2
        },
        SignOffStage.LOAD_PREPARATION: {
            "required_roles": [SignOffRole.DATA_STEWARD, SignOffRole.BUSINESS_OWNER],
            "prerequisites": [SignOffStage.DATA_MAPPING],
            "min_approvals": 2
        },
        SignOffStage.SAMPLE_LOAD: {
            "required_roles": [SignOffRole.FUNCTIONAL_CONSULTANT, SignOffRole.BUSINESS_OWNER],
            "prerequisites": [SignOffStage.LOAD_PREPARATION],
            "min_approvals": 2,
            "requires_load_job": True,
            "max_records": 10  # Sample load limit
        },
        SignOffStage.FULL_LOAD: {
            "required_roles": [SignOffRole.PROJECT_MANAGER, SignOffRole.BUSINESS_OWNER],
            "prerequisites": [SignOffStage.SAMPLE_LOAD],
            "min_approvals": 2,
            "requires_sample_approval": True
        },
        SignOffStage.POST_LOAD_VALIDATION: {
            "required_roles": [SignOffRole.BUSINESS_OWNER, SignOffRole.DATA_STEWARD],
            "prerequisites": [SignOffStage.FULL_LOAD],
            "min_approvals": 2,
            "requires_reconciliation": True
        },
        SignOffStage.PRODUCTION_RELEASE: {
            "required_roles": [
                SignOffRole.PROJECT_MANAGER,
                SignOffRole.BUSINESS_OWNER,
                SignOffRole.TECHNICAL_LEAD
            ],
            "prerequisites": [SignOffStage.POST_LOAD_VALIDATION],
            "min_approvals": 3,
            "requires_all_stages_approved": True
        }
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Sign-off Creation
    # ========================================================================
    
    @staticmethod
    def create_sign_off(
        db: Session,
        project_id: UUID,
        stage: str,
        role: str,
        wave_id: Optional[UUID] = None,
        dataset_id: Optional[UUID] = None,
        load_job_id: Optional[UUID] = None,
        reconciliation_id: Optional[UUID] = None,
        user_id: str = "admin"
    ) -> WorkflowSignOff:
        """
        Create a sign-off request
        
        Validates prerequisites before creating
        """
        stage_enum = SignOffStage[stage]
        role_enum = SignOffRole[role]
        
        # Check if sign-off already exists
        existing = db.query(WorkflowSignOff).filter(
            SignOff.project_id == project_id,
            SignOff.stage == stage_enum,
            SignOff.role == role_enum,
            SignOff.status != SignOffStatus.WITHDRAWN
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sign-off already exists for {stage} - {role}"
            )
        
        # Check prerequisites
        prereqs_met = SignOffService._check_prerequisites(
            db=db,
            project_id=project_id,
            stage=stage_enum,
            wave_id=wave_id
        )
        
        # Create sign-off
        sign_off = WorkflowSignOff(
            project_id=project_id,
            wave_id=wave_id,
            dataset_id=dataset_id,
            load_job_id=load_job_id,
            reconciliation_id=reconciliation_id,
            stage=stage_enum,
            role=role_enum,
            status=SignOffStatus.PENDING,
            prerequisites_met=prereqs_met,
            created_by=user_id
        )
        
        db.add(sign_off)
        db.commit()
        db.refresh(sign_off)

        from services.notification_helpers import notify_approval_requested
        notify_approval_requested(
            db, approval_type="SIGN_OFF", item_id=sign_off.id,
            requester_id=user_id, project_id=project_id,
            title_detail=stage,
        )

        return sign_off

    # ========================================================================
    # Approval & Rejection
    # ========================================================================
    
    @staticmethod
    def approve_sign_off(
        db: Session,
        sign_off_id: UUID,
        user_id: str,
        user_email: str,
        comments: Optional[str] = None,
        evidence: Optional[Dict[str, Any]] = None,
        metrics: Optional[Dict[str, Any]] = None
    ) -> WorkflowSignOff:
        """
        Approve a sign-off
        
        Checks prerequisites and updates gating logic
        """
        sign_off = SignOffService.get_sign_off_or_404(db, sign_off_id)
        
        if sign_off.status != SignOffStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot approve sign-off in {sign_off.status.value} status"
            )
        
        # Check prerequisites
        if not sign_off.prerequisites_met:
            prereqs_met = SignOffService._check_prerequisites(
                db=db,
                project_id=sign_off.project_id,
                stage=sign_off.stage,
                wave_id=sign_off.wave_id
            )
            
            if not prereqs_met:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Prerequisites not met for this stage"
                )
            
            sign_off.prerequisites_met = True
        
        # Validate evidence/metrics for specific stages
        if sign_off.stage == SignOffStage.SAMPLE_LOAD:
            if not metrics or 'records_tested' not in metrics:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Sample load metrics required (records_tested, success_rate)"
                )
            
            if metrics.get('records_tested', 0) > 10:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Sample load should not exceed 10 records"
                )
        
        # Update sign-off
        sign_off.status = SignOffStatus.APPROVED
        sign_off.signed_by = user_id
        sign_off.signed_by_email = user_email
        sign_off.signed_at = datetime.utcnow()
        sign_off.comments = comments
        sign_off.evidence = evidence
        sign_off.metrics = metrics
        
        # Check if all required approvals for this stage are complete
        can_proceed = SignOffService._check_stage_completion(
            db=db,
            project_id=sign_off.project_id,
            stage=sign_off.stage,
            wave_id=sign_off.wave_id
        )
        
        sign_off.can_proceed = can_proceed

        db.commit()
        db.refresh(sign_off)

        from services.notification_helpers import notify_approval_completed
        notify_approval_completed(
            db, approval_type="SIGN_OFF", item_id=sign_off.id,
            approved=True, reviewer_id=user_id,
            project_id=sign_off.project_id,
            title_detail=sign_off.stage.value,
        )

        return sign_off

    @staticmethod
    def reject_sign_off(
        db: Session,
        sign_off_id: UUID,
        user_id: str,
        user_email: str,
        rejection_reason: str,
        comments: Optional[str] = None
    ) -> WorkflowSignOff:
        """
        Reject a sign-off
        """
        sign_off = SignOffService.get_sign_off_or_404(db, sign_off_id)
        
        if sign_off.status != SignOffStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot reject sign-off in {sign_off.status.value} status"
            )
        
        sign_off.status = SignOffStatus.REJECTED
        sign_off.signed_by = user_id
        sign_off.signed_by_email = user_email
        sign_off.signed_at = datetime.utcnow()
        sign_off.rejection_reason = rejection_reason
        sign_off.comments = comments
        sign_off.can_proceed = False

        db.commit()
        db.refresh(sign_off)

        from services.notification_helpers import notify_approval_completed
        notify_approval_completed(
            db, approval_type="SIGN_OFF", item_id=sign_off.id,
            approved=False, reviewer_id=user_id,
            project_id=sign_off.project_id,
            title_detail=sign_off.stage.value,
            rejection_reason=rejection_reason,
        )

        return sign_off

    # ========================================================================
    # Gating Logic & Prerequisites
    # ========================================================================
    
    @staticmethod
    def _check_prerequisites(
        db: Session,
        project_id: UUID,
        stage: SignOffStage,
        wave_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if prerequisites are met for a stage
        """
        requirements = SignOffService.STAGE_REQUIREMENTS.get(stage, {})
        prerequisite_stages = requirements.get("prerequisites", [])
        
        if not prerequisite_stages:
            return True  # No prerequisites
        
        # Check each prerequisite stage
        for prereq_stage in prerequisite_stages:
            # Get minimum required approvals for prerequisite stage
            prereq_reqs = SignOffService.STAGE_REQUIREMENTS.get(prereq_stage, {})
            min_approvals = prereq_reqs.get("min_approvals", 1)
            
            # Count approved sign-offs for prerequisite stage
            query = db.query(WorkflowSignOff).filter(
                SignOff.project_id == project_id,
                SignOff.stage == prereq_stage,
                SignOff.status == SignOffStatus.APPROVED
            )
            
            if wave_id:
                query = query.filter(SignOff.wave_id == wave_id)
            
            approved_count = query.count()
            
            if approved_count < min_approvals:
                return False
        
        return True
    
    @staticmethod
    def _check_stage_completion(
        db: Session,
        project_id: UUID,
        stage: SignOffStage,
        wave_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if all required approvals for a stage are complete
        """
        requirements = SignOffService.STAGE_REQUIREMENTS.get(stage, {})
        min_approvals = requirements.get("min_approvals", 1)
        
        # Count approved sign-offs for this stage
        query = db.query(WorkflowSignOff).filter(
            SignOff.project_id == project_id,
            SignOff.stage == stage,
            SignOff.status == SignOffStatus.APPROVED
        )
        
        if wave_id:
            query = query.filter(SignOff.wave_id == wave_id)
        
        approved_count = query.count()
        
        return approved_count >= min_approvals
    
    @staticmethod
    def can_proceed_to_stage(
        db: Session,
        project_id: UUID,
        target_stage: str,
        wave_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Check if project can proceed to target stage
        
        Returns gating information and blockers
        """
        target_stage_enum = SignOffStage[target_stage]
        requirements = SignOffService.STAGE_REQUIREMENTS.get(target_stage_enum, {})
        
        # Check prerequisites
        prereqs_met = SignOffService._check_prerequisites(
            db=db,
            project_id=project_id,
            stage=target_stage_enum,
            wave_id=wave_id
        )
        
        blockers = []
        
        if not prereqs_met:
            prerequisite_stages = requirements.get("prerequisites", [])
            for prereq_stage in prerequisite_stages:
                prereq_reqs = SignOffService.STAGE_REQUIREMENTS.get(prereq_stage, {})
                min_approvals = prereq_reqs.get("min_approvals", 1)
                
                query = db.query(WorkflowSignOff).filter(
                    SignOff.project_id == project_id,
                    SignOff.stage == prereq_stage,
                    SignOff.status == SignOffStatus.APPROVED
                )
                
                if wave_id:
                    query = query.filter(SignOff.wave_id == wave_id)
                
                approved_count = query.count()
                
                if approved_count < min_approvals:
                    blockers.append({
                        "stage": prereq_stage.value,
                        "required_approvals": min_approvals,
                        "current_approvals": approved_count,
                        "missing": min_approvals - approved_count
                    })
        
        # Check special requirements
        if target_stage_enum == SignOffStage.SAMPLE_LOAD:
            if requirements.get("requires_load_job"):
                # Check if sample load job exists
                sample_job = db.query(OracleLoadJob).filter(
                    OracleLoadJob.project_id == project_id,
                    OracleLoadJob.records_submitted <= 10  # Sample size
                ).first()
                
                if not sample_job:
                    blockers.append({
                        "requirement": "Sample load job (≤10 records) must be created"
                    })
        
        return {
            "can_proceed": len(blockers) == 0,
            "target_stage": target_stage,
            "prerequisites_met": prereqs_met,
            "blockers": blockers,
            "required_roles": [role.value for role in requirements.get("required_roles", [])],
            "min_approvals": requirements.get("min_approvals", 1)
        }
    
    # ========================================================================
    # Query Methods
    # ========================================================================
    
    @staticmethod
    def get_sign_off(db: Session, sign_off_id: UUID) -> Optional[WorkflowSignOff]:
        """Get sign-off by ID"""
        return db.query(WorkflowSignOff).filter(SignOff.id == sign_off_id).first()
    
    @staticmethod
    def get_sign_off_or_404(db: Session, sign_off_id: UUID) -> WorkflowSignOff:
        """Get sign-off or raise 404"""
        sign_off = SignOffService.get_sign_off(db, sign_off_id)
        if not sign_off:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sign-off '{sign_off_id}' not found"
            )
        return sign_off
    
    @staticmethod
    def list_sign_offs(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        stage: Optional[str] = None,
        role: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> Tuple[List[WorkflowSignOff], int]:
        """List sign-offs with filtering"""
        query = db.query(WorkflowSignOff)
        
        if project_id:
            query = query.filter(SignOff.project_id == project_id)
        if wave_id:
            query = query.filter(SignOff.wave_id == wave_id)
        if stage:
            query = query.filter(SignOff.stage == SignOffStage[stage])
        if role:
            query = query.filter(SignOff.role == SignOffRole[role])
        if status_filter:
            query = query.filter(SignOff.status == SignOffStatus[status_filter])
        
        total = query.count()
        
        sign_offs = query.order_by(
            SignOff.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return sign_offs, total
    
    @staticmethod
    def get_pending_sign_offs(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        user_role: Optional[str] = None
    ) -> List[WorkflowSignOff]:
        """Get pending sign-offs"""
        query = db.query(WorkflowSignOff).filter(SignOff.status == SignOffStatus.PENDING)
        
        if project_id:
            query = query.filter(SignOff.project_id == project_id)
        if wave_id:
            query = query.filter(SignOff.wave_id == wave_id)
        if user_role:
            query = query.filter(SignOff.role == SignOffRole[user_role])
        
        return query.order_by(SignOff.created_at).all()
    
    @staticmethod
    def get_stage_progress(
        db: Session,
        project_id: UUID,
        wave_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Get progress through all stages
        """
        progress = {}
        
        for stage in SignOffStage:
            requirements = SignOffService.STAGE_REQUIREMENTS.get(stage, {})
            min_approvals = requirements.get("min_approvals", 1)
            
            query = db.query(WorkflowSignOff).filter(
                SignOff.project_id == project_id,
                SignOff.stage == stage
            )
            
            if wave_id:
                query = query.filter(SignOff.wave_id == wave_id)
            
            total = query.count()
            approved = query.filter(SignOff.status == SignOffStatus.APPROVED).count()
            rejected = query.filter(SignOff.status == SignOffStatus.REJECTED).count()
            pending = query.filter(SignOff.status == SignOffStatus.PENDING).count()
            
            can_proceed = SignOffService._check_stage_completion(
                db=db,
                project_id=project_id,
                stage=stage,
                wave_id=wave_id
            )
            
            progress[stage.value] = {
                "required_approvals": min_approvals,
                "total_sign_offs": total,
                "approved": approved,
                "rejected": rejected,
                "pending": pending,
                "stage_complete": can_proceed,
                "required_roles": [role.value for role in requirements.get("required_roles", [])]
            }
        
        return progress
