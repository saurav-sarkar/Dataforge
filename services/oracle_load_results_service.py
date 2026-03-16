"""
Oracle Load Results Service
Manages results from Oracle data load jobs
Handles result storage, retrieval, and reconciliation tracking
"""
from typing import Dict, Any, List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status
import logging

from src.models.oracle_models import OracleLoadResult, OracleLoadJob

logger = logging.getLogger(__name__)


class OracleLoadResultsService:
    """Service for managing Oracle load results"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Result Storage
    # ========================================================================
    
    @staticmethod
    def store_load_results(
        db: Session,
        job_id: UUID,
        results: List[Dict[str, Any]]
    ) -> List[OracleLoadResult]:
        """
        Store load results from Oracle
        
        Args:
            db: Database session
            job_id: Load job ID
            results: List of result records from Oracle
            
        Returns:
            List of created OracleLoadResult instances
        """
        # Verify job exists
        job = db.query(OracleLoadJob).filter(OracleLoadJob.id == job_id).first()
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Load job '{job_id}' not found"
            )
        
        stored_results = []
        
        for idx, result in enumerate(results):
            # Parse Oracle result
            # Structure varies by Oracle API, common fields:
            # - status: SUCCESS/FAILED
            # - recordNumber: source row number
            # - objectId: Oracle object ID if created
            # - errorMessage: error if failed
            
            db_result = OracleLoadResult(
                load_job_id=job_id,
                source_row_number=result.get('recordNumber', idx),
                oracle_object_id=result.get('objectId') or result.get('id'),
                load_status=OracleLoadResultsService._map_result_status(
                    result.get('status', 'SUCCESS')
                ),
                error_message=result.get('errorMessage') or result.get('error'),
                oracle_response=result
            )
            
            db.add(db_result)
            stored_results.append(db_result)
        
        db.commit()
        
        logger.info(f"Stored {len(stored_results)} results for job {job_id}")
        
        return stored_results
    
    @staticmethod
    def create_result(
        db: Session,
        job_id: UUID,
        source_row_number: int,
        oracle_object_id: Optional[str] = None,
        load_status: str = "SUCCESS",
        error_message: Optional[str] = None,
        oracle_response: Optional[Dict[str, Any]] = None
    ) -> OracleLoadResult:
        """Create a single result record"""
        result = OracleLoadResult(
            load_job_id=job_id,
            source_row_number=source_row_number,
            oracle_object_id=oracle_object_id,
            load_status=load_status,
            error_message=error_message,
            oracle_response=oracle_response
        )
        
        db.add(result)
        db.commit()
        db.refresh(result)
        
        return result
    
    # ========================================================================
    # Result Retrieval
    # ========================================================================
    
    @staticmethod
    def get_job_results(
        db: Session,
        job_id: UUID,
        skip: int = 0,
        limit: int = 1000,
        status_filter: Optional[str] = None
    ) -> tuple[List[OracleLoadResult], int]:
        """
        Get all results for a job
        
        Args:
            db: Database session
            job_id: Load job ID
            skip: Pagination offset
            limit: Pagination limit
            status_filter: Filter by status (SUCCESS/FAILED)
            
        Returns:
            Tuple of (results, total_count)
        """
        query = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id
        )
        
        if status_filter:
            query = query.filter(OracleLoadResult.load_status == status_filter)
        
        total = query.count()
        
        results = query.order_by(
            OracleLoadResult.source_row_number
        ).offset(skip).limit(limit).all()
        
        return results, total
    
    @staticmethod
    def get_failed_results(
        db: Session,
        job_id: UUID,
        skip: int = 0,
        limit: int = 1000
    ) -> tuple[List[OracleLoadResult], int]:
        """Get only failed results for a job"""
        return OracleLoadResultsService.get_job_results(
            db=db,
            job_id=job_id,
            skip=skip,
            limit=limit,
            status_filter="FAILED"
        )
    
    @staticmethod
    def get_success_results(
        db: Session,
        job_id: UUID,
        skip: int = 0,
        limit: int = 1000
    ) -> tuple[List[OracleLoadResult], int]:
        """Get only successful results for a job"""
        return OracleLoadResultsService.get_job_results(
            db=db,
            job_id=job_id,
            skip=skip,
            limit=limit,
            status_filter="SUCCESS"
        )
    
    @staticmethod
    def get_result_by_row_number(
        db: Session,
        job_id: UUID,
        row_number: int
    ) -> Optional[OracleLoadResult]:
        """Get result for a specific source row number"""
        return db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.source_row_number == row_number
        ).first()
    
    # ========================================================================
    # Statistics & Summaries
    # ========================================================================
    
    @staticmethod
    def get_results_summary(db: Session, job_id: UUID) -> Dict[str, Any]:
        """
        Get summary statistics for job results
        
        Returns:
            Dictionary with counts and percentages
        """
        # Get counts by status
        status_counts = db.query(
            OracleLoadResult.load_status,
            func.count(OracleLoadResult.id)
        ).filter(
            OracleLoadResult.load_job_id == job_id
        ).group_by(OracleLoadResult.load_status).all()
        
        total = sum(count for _, count in status_counts)
        success = next((count for st, count in status_counts if st == 'SUCCESS'), 0)
        failed = next((count for st, count in status_counts if st == 'FAILED'), 0)
        
        # Calculate reconciliation status
        reconciled = db.query(func.count(OracleLoadResult.id)).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.reconciled == True
        ).scalar()
        
        return {
            "total_records": total,
            "success_count": success,
            "failed_count": failed,
            "success_rate": (success / total * 100) if total > 0 else 0,
            "failure_rate": (failed / total * 100) if total > 0 else 0,
            "reconciled_count": reconciled,
            "reconciliation_rate": (reconciled / total * 100) if total > 0 else 0,
            "status_breakdown": dict(status_counts)
        }
    
    @staticmethod
    def get_error_summary(db: Session, job_id: UUID) -> List[Dict[str, Any]]:
        """
        Get summary of errors grouped by error message
        
        Returns:
            List of error groups with counts
        """
        error_groups = db.query(
            OracleLoadResult.error_message,
            func.count(OracleLoadResult.id).label('count')
        ).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'FAILED',
            OracleLoadResult.error_message.isnot(None)
        ).group_by(
            OracleLoadResult.error_message
        ).order_by(
            func.count(OracleLoadResult.id).desc()
        ).all()
        
        return [
            {
                "error_message": error,
                "count": count,
                "percentage": (count / sum(c for _, c in error_groups) * 100) if error_groups else 0
            }
            for error, count in error_groups
        ]
    
    # ========================================================================
    # Reconciliation Management
    # ========================================================================
    
    @staticmethod
    def mark_reconciled(
        db: Session,
        job_id: UUID,
        row_numbers: Optional[List[int]] = None
    ) -> int:
        """
        Mark results as reconciled
        
        Args:
            db: Database session
            job_id: Load job ID
            row_numbers: Optional list of specific row numbers to mark
                        If None, marks all successful records
            
        Returns:
            Count of records marked as reconciled
        """
        query = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'SUCCESS'
        )
        
        if row_numbers:
            query = query.filter(OracleLoadResult.source_row_number.in_(row_numbers))
        
        count = query.update(
            {"reconciled": True, "reconciled_at": func.now()},
            synchronize_session=False
        )
        
        db.commit()
        
        logger.info(f"Marked {count} results as reconciled for job {job_id}")
        
        return count
    
    @staticmethod
    def get_unreconciled_results(
        db: Session,
        job_id: UUID,
        skip: int = 0,
        limit: int = 1000
    ) -> tuple[List[OracleLoadResult], int]:
        """Get successful but unreconciled results"""
        query = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'SUCCESS',
            OracleLoadResult.reconciled == False
        )
        
        total = query.count()
        
        results = query.order_by(
            OracleLoadResult.source_row_number
        ).offset(skip).limit(limit).all()
        
        return results, total
    
    @staticmethod
    def get_reconciliation_status(db: Session, job_id: UUID) -> Dict[str, Any]:
        """Get reconciliation status for a job"""
        total_success = db.query(func.count(OracleLoadResult.id)).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'SUCCESS'
        ).scalar()
        
        reconciled = db.query(func.count(OracleLoadResult.id)).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'SUCCESS',
            OracleLoadResult.reconciled == True
        ).scalar()
        
        return {
            "total_success_records": total_success,
            "reconciled_count": reconciled,
            "unreconciled_count": total_success - reconciled,
            "reconciliation_complete": reconciled == total_success,
            "reconciliation_percentage": (reconciled / total_success * 100) if total_success > 0 else 0
        }
    
    # ========================================================================
    # Data Export
    # ========================================================================
    
    @staticmethod
    def export_failed_records(db: Session, job_id: UUID) -> List[Dict[str, Any]]:
        """
        Export failed records with details for analysis
        
        Returns:
            List of failed record details
        """
        failed_results, _ = OracleLoadResultsService.get_failed_results(
            db=db,
            job_id=job_id,
            limit=10000  # Large limit for export
        )
        
        export_data = []
        
        for result in failed_results:
            export_data.append({
                "source_row_number": result.source_row_number,
                "error_message": result.error_message,
                "oracle_response": result.oracle_response,
                "created_at": result.created_at.isoformat() if result.created_at else None
            })
        
        return export_data
    
    @staticmethod
    def export_success_records(db: Session, job_id: UUID) -> List[Dict[str, Any]]:
        """
        Export successful records with Oracle object IDs
        
        Returns:
            List of successful record details
        """
        success_results, _ = OracleLoadResultsService.get_success_results(
            db=db,
            job_id=job_id,
            limit=10000
        )
        
        export_data = []
        
        for result in success_results:
            export_data.append({
                "source_row_number": result.source_row_number,
                "oracle_object_id": result.oracle_object_id,
                "reconciled": result.reconciled,
                "reconciled_at": result.reconciled_at.isoformat() if result.reconciled_at else None,
                "created_at": result.created_at.isoformat() if result.created_at else None
            })
        
        return export_data
    
    # ========================================================================
    # Bulk Operations
    # ========================================================================
    
    @staticmethod
    def delete_job_results(db: Session, job_id: UUID) -> int:
        """
        Delete all results for a job
        
        Returns:
            Count of deleted results
        """
        count = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id
        ).delete(synchronize_session=False)
        
        db.commit()
        
        logger.info(f"Deleted {count} results for job {job_id}")
        
        return count
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    @staticmethod
    def _map_result_status(oracle_status: str) -> str:
        """Map Oracle result status to our internal status"""
        status_mapping = {
            'SUCCESS': 'SUCCESS',
            'COMPLETED': 'SUCCESS',
            'OK': 'SUCCESS',
            'FAILED': 'FAILED',
            'ERROR': 'FAILED',
            'REJECTED': 'FAILED'
        }
        
        return status_mapping.get(oracle_status.upper(), 'SUCCESS')
