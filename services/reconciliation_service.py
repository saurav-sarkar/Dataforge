"""
Reconciliation Service
Manages Oracle load reconciliation - compares source data vs Oracle data
"""
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status
import pandas as pd
import logging

from src.models.reconciliation_models import (
    Reconciliation,
    ReconciliationDiscrepancy,
    ReconciliationStatus,
    ReconciliationType,
    DiscrepancyStatus
)
from src.models.oracle_models import OracleLoadJob, OracleLoadResult
from src.models.dataset_models import Dataset
from services.oracle_http_client import OracleHTTPClient
from services.oracle_auth_handler import OracleAuthHandler

logger = logging.getLogger(__name__)


class ReconciliationService:
    """Service for managing Oracle load reconciliation"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Reconciliation Triggering
    # ========================================================================
    
    @staticmethod
    def trigger_reconciliation(
        db: Session,
        load_job_id: UUID,
        reconciliation_type: str = "FULL",
        download_oracle_data: bool = True,
        compare_fields: Optional[List[str]] = None,
        auto_approve: bool = False,
        user_id: str = "admin"
    ) -> Reconciliation:
        """
        Trigger reconciliation for a completed load job
        
        Args:
            db: Database session
            load_job_id: Load job to reconcile
            reconciliation_type: COUNT, DETAIL, or FULL
            download_oracle_data: Download data from Oracle for comparison
            compare_fields: Specific fields to compare (None = all fields)
            auto_approve: Auto-approve if match is 100%
            user_id: User triggering reconciliation
            
        Returns:
            Reconciliation record
        """
        # Get load job
        load_job = db.query(OracleLoadJob).filter(
            OracleLoadJob.id == load_job_id
        ).first()
        
        if not load_job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Load job '{load_job_id}' not found"
            )
        
        if load_job.status != "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot reconcile job in {load_job.status} status. Job must be COMPLETED."
            )
        
        # Create reconciliation record
        recon = Reconciliation(
            load_job_id=load_job_id,
            project_id=load_job.project_id,
            wave_id=load_job.wave_id,
            dataset_id=load_job.dataset_id,
            reconciliation_name=f"Reconciliation - {load_job.job_name}",
            reconciliation_type=ReconciliationType[reconciliation_type],
            status=ReconciliationStatus.PENDING,
            config={
                "download_oracle_data": download_oracle_data,
                "compare_fields": compare_fields,
                "auto_approve": auto_approve
            },
            created_by=user_id,
            started_at=datetime.utcnow()
        )
        
        db.add(recon)
        db.commit()
        db.refresh(recon)
        
        # Execute reconciliation
        try:
            ReconciliationService._execute_reconciliation(db, recon, load_job)
            
            # Auto-approve if configured and 100% match
            if auto_approve and recon.match_percentage == 100.0:
                ReconciliationService.approve_reconciliation(
                    db=db,
                    reconciliation_id=recon.id,
                    user_id=user_id,
                    comments="Auto-approved: 100% match"
                )
            
        except Exception as e:
            logger.error(f"Reconciliation failed: {str(e)}")
            recon.status = ReconciliationStatus.FAILED
            recon.error_message = str(e)
            recon.completed_at = datetime.utcnow()
            db.commit()
            raise
        
        return recon
    
    @staticmethod
    def _execute_reconciliation(
        db: Session,
        recon: Reconciliation,
        load_job: OracleLoadJob
    ):
        """Execute the reconciliation process"""
        recon.status = ReconciliationStatus.IN_PROGRESS
        db.commit()
        
        # Step 1: Count reconciliation
        ReconciliationService._reconcile_counts(db, recon, load_job)
        
        # Step 2: Detail reconciliation (if requested)
        if recon.reconciliation_type in [ReconciliationType.DETAIL, ReconciliationType.FULL]:
            ReconciliationService._reconcile_details(db, recon, load_job)
        
        # Step 3: Calculate match percentage
        if recon.source_record_count and recon.source_record_count > 0:
            recon.match_percentage = (
                (recon.matched_record_count / recon.source_record_count) * 100
            )
        
        # Complete
        recon.status = ReconciliationStatus.COMPLETED
        recon.completed_at = datetime.utcnow()
        
        if recon.started_at:
            duration = (recon.completed_at - recon.started_at).total_seconds()
            recon.duration_seconds = int(duration)
        
        db.commit()
    
    @staticmethod
    def _reconcile_counts(
        db: Session,
        recon: Reconciliation,
        load_job: OracleLoadJob
    ):
        """Perform count reconciliation"""
        # Get source count from dataset or load job
        recon.source_record_count = load_job.records_submitted or 0
        
        # Get Oracle count from load results
        success_count = db.query(func.count(OracleLoadResult.id)).filter(
            OracleLoadResult.load_job_id == load_job.id,
            OracleLoadResult.load_status == "SUCCESS"
        ).scalar()
        
        recon.oracle_record_count = success_count or 0
        
        # Calculate matched
        recon.matched_record_count = min(
            recon.source_record_count,
            recon.oracle_record_count
        )
        
        # Create discrepancy if counts don't match
        if recon.source_record_count != recon.oracle_record_count:
            discrepancy = ReconciliationDiscrepancy(
                reconciliation_id=recon.id,
                discrepancy_type="COUNT_MISMATCH",
                severity="HIGH",
                status=DiscrepancyStatus.OPEN,
                details={
                    "source_count": recon.source_record_count,
                    "oracle_count": recon.oracle_record_count,
                    "difference": abs(recon.source_record_count - recon.oracle_record_count)
                },
                created_by="system"
            )
            db.add(discrepancy)
            recon.discrepancy_count = 1
        else:
            recon.discrepancy_count = 0
        
        db.commit()
    
    @staticmethod
    def _reconcile_details(
        db: Session,
        recon: Reconciliation,
        load_job: OracleLoadJob
    ):
        """Perform field-level reconciliation"""
        # Get load results
        results = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == load_job.id
        ).all()
        
        # Check for missing records in Oracle
        failed_results = [r for r in results if r.load_status == "FAILED"]
        
        for failed in failed_results:
            discrepancy = ReconciliationDiscrepancy(
                reconciliation_id=recon.id,
                source_row_number=failed.source_row_number,
                discrepancy_type="MISSING_IN_ORACLE",
                severity="HIGH",
                status=DiscrepancyStatus.OPEN,
                details={
                    "error_message": failed.error_message,
                    "oracle_response": failed.oracle_response
                },
                created_by="system"
            )
            db.add(discrepancy)
        
        # Update discrepancy count
        recon.discrepancy_count = db.query(func.count(ReconciliationDiscrepancy.id)).filter(
            ReconciliationDiscrepancy.reconciliation_id == recon.id
        ).scalar()
        
        db.commit()
    
    # ========================================================================
    # Approval & Rejection
    # ========================================================================
    
    @staticmethod
    def approve_reconciliation(
        db: Session,
        reconciliation_id: UUID,
        user_id: str,
        comments: Optional[str] = None
    ) -> Reconciliation:
        """Approve reconciliation"""
        recon = ReconciliationService.get_reconciliation_or_404(db, reconciliation_id)
        
        if recon.status != ReconciliationStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only approve completed reconciliations"
            )
        
        recon.approved = True
        recon.approved_by = user_id
        recon.approved_at = datetime.utcnow()
        recon.approval_comments = comments
        recon.status = ReconciliationStatus.APPROVED
        recon.rejected = False
        
        db.commit()
        db.refresh(recon)
        
        return recon
    
    @staticmethod
    def reject_reconciliation(
        db: Session,
        reconciliation_id: UUID,
        user_id: str,
        reason: str
    ) -> Reconciliation:
        """Reject reconciliation"""
        recon = ReconciliationService.get_reconciliation_or_404(db, reconciliation_id)
        
        if recon.status != ReconciliationStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only reject completed reconciliations"
            )
        
        recon.rejected = True
        recon.rejected_by = user_id
        recon.rejected_at = datetime.utcnow()
        recon.rejection_reason = reason
        recon.status = ReconciliationStatus.REJECTED
        recon.approved = False
        
        db.commit()
        db.refresh(recon)
        
        return recon
    
    # ========================================================================
    # Discrepancy Management
    # ========================================================================
    
    @staticmethod
    def get_discrepancies(
        db: Session,
        reconciliation_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status_filter: Optional[str] = None,
        type_filter: Optional[str] = None
    ) -> Tuple[List[ReconciliationDiscrepancy], int]:
        """Get discrepancies for a reconciliation"""
        query = db.query(ReconciliationDiscrepancy).filter(
            ReconciliationDiscrepancy.reconciliation_id == reconciliation_id
        )
        
        if status_filter:
            query = query.filter(ReconciliationDiscrepancy.status == status_filter)
        
        if type_filter:
            query = query.filter(ReconciliationDiscrepancy.discrepancy_type == type_filter)
        
        total = query.count()
        
        discrepancies = query.order_by(
            ReconciliationDiscrepancy.severity.desc(),
            ReconciliationDiscrepancy.created_at
        ).offset(skip).limit(limit).all()
        
        return discrepancies, total
    
    @staticmethod
    def resolve_discrepancy(
        db: Session,
        discrepancy_id: UUID,
        resolution_notes: str,
        user_id: str
    ) -> ReconciliationDiscrepancy:
        """Resolve a discrepancy"""
        discrepancy = db.query(ReconciliationDiscrepancy).filter(
            ReconciliationDiscrepancy.id == discrepancy_id
        ).first()
        
        if not discrepancy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Discrepancy '{discrepancy_id}' not found"
            )
        
        discrepancy.status = DiscrepancyStatus.RESOLVED
        discrepancy.resolution_notes = resolution_notes
        discrepancy.resolved_by = user_id
        discrepancy.resolved_at = datetime.utcnow()
        
        db.commit()
        db.refresh(discrepancy)
        
        return discrepancy
    
    # ========================================================================
    # Reporting
    # ========================================================================
    
    @staticmethod
    def get_reconciliation_report(
        db: Session,
        reconciliation_id: UUID
    ) -> Dict[str, Any]:
        """Generate comprehensive reconciliation report"""
        recon = ReconciliationService.get_reconciliation_or_404(db, reconciliation_id)
        
        # Get discrepancy statistics
        discrepancy_stats = db.query(
            ReconciliationDiscrepancy.discrepancy_type,
            ReconciliationDiscrepancy.severity,
            func.count(ReconciliationDiscrepancy.id)
        ).filter(
            ReconciliationDiscrepancy.reconciliation_id == reconciliation_id
        ).group_by(
            ReconciliationDiscrepancy.discrepancy_type,
            ReconciliationDiscrepancy.severity
        ).all()
        
        # Get resolution statistics
        resolution_stats = db.query(
            ReconciliationDiscrepancy.status,
            func.count(ReconciliationDiscrepancy.id)
        ).filter(
            ReconciliationDiscrepancy.reconciliation_id == reconciliation_id
        ).group_by(ReconciliationDiscrepancy.status).all()
        
        return {
            "reconciliation_id": recon.id,
            "reconciliation_name": recon.reconciliation_name,
            "reconciliation_type": recon.reconciliation_type.value,
            "status": recon.status.value,
            "summary": {
                "source_record_count": recon.source_record_count,
                "oracle_record_count": recon.oracle_record_count,
                "matched_record_count": recon.matched_record_count,
                "discrepancy_count": recon.discrepancy_count,
                "match_percentage": float(recon.match_percentage) if recon.match_percentage else 0.0
            },
            "discrepancies_by_type": [
                {
                    "type": dtype,
                    "severity": sev,
                    "count": count
                }
                for dtype, sev, count in discrepancy_stats
            ],
            "resolution_status": [
                {
                    "status": stat.value,
                    "count": count
                }
                for stat, count in resolution_stats
            ],
            "approval": {
                "approved": recon.approved,
                "approved_by": recon.approved_by,
                "approved_at": recon.approved_at.isoformat() if recon.approved_at else None,
                "comments": recon.approval_comments
            },
            "execution": {
                "started_at": recon.started_at.isoformat() if recon.started_at else None,
                "completed_at": recon.completed_at.isoformat() if recon.completed_at else None,
                "duration_seconds": recon.duration_seconds
            }
        }
    
    @staticmethod
    def get_reconciliation_stats(db: Session) -> Dict[str, Any]:
        """Get overall reconciliation statistics"""
        total = db.query(func.count(Reconciliation.id)).scalar()
        
        by_status = db.query(
            Reconciliation.status,
            func.count(Reconciliation.id)
        ).group_by(Reconciliation.status).all()
        
        approved = db.query(func.count(Reconciliation.id)).filter(
            Reconciliation.approved == True
        ).scalar()
        
        rejected = db.query(func.count(Reconciliation.id)).filter(
            Reconciliation.rejected == True
        ).scalar()
        
        avg_match = db.query(
            func.avg(Reconciliation.match_percentage)
        ).scalar()
        
        return {
            "total_reconciliations": total,
            "by_status": [
                {"status": stat.value, "count": count}
                for stat, count in by_status
            ],
            "approved_count": approved,
            "rejected_count": rejected,
            "average_match_percentage": float(avg_match) if avg_match else 0.0
        }
    
    # ========================================================================
    # Query Methods
    # ========================================================================
    
    @staticmethod
    def get_reconciliation(
        db: Session,
        reconciliation_id: UUID
    ) -> Optional[Reconciliation]:
        """Get reconciliation by ID"""
        return db.query(Reconciliation).filter(
            Reconciliation.id == reconciliation_id
        ).first()
    
    @staticmethod
    def get_reconciliation_or_404(
        db: Session,
        reconciliation_id: UUID
    ) -> Reconciliation:
        """Get reconciliation or raise 404"""
        recon = ReconciliationService.get_reconciliation(db, reconciliation_id)
        if not recon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Reconciliation '{reconciliation_id}' not found"
            )
        return recon
    
    @staticmethod
    def list_reconciliations(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        load_job_id: Optional[UUID] = None,
        status: Optional[str] = None
    ) -> Tuple[List[Reconciliation], int]:
        """List reconciliations with filtering"""
        query = db.query(Reconciliation)
        
        if load_job_id:
            query = query.filter(Reconciliation.load_job_id == load_job_id)
        
        if status:
            query = query.filter(Reconciliation.status == status)
        
        total = query.count()
        
        reconciliations = query.order_by(
            Reconciliation.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return reconciliations, total
