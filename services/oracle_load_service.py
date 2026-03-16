"""
Oracle Load Service
Manages Oracle Fusion Cloud data load jobs
Handles submission, monitoring, and result processing
"""
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException, status
import logging
import time

from src.models.oracle_models import (
    OracleLoadJob,
    OracleLoadResult,
    OracleAPIConfig,
    OraclePayloadTemplate
)
from src.models.dataset_models import Dataset
from services.oracle_http_client import OracleHTTPClient
from services.oracle_auth_handler import OracleAuthHandler

logger = logging.getLogger(__name__)


class OracleLoadService:
    """Service for managing Oracle data load jobs"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Job Submission
    # ========================================================================
    
    @staticmethod
    def submit_load_job(
        db: Session,
        job_name: str,
        config_id: UUID,
        template_id: UUID,
        dataset_id: UUID,
        payload: Dict[str, Any],
        batch_mode: bool = False,
        user_id: str = "admin"
    ) -> OracleLoadJob:
        """
        Submit a load job to Oracle Fusion Cloud
        
        Args:
            db: Database session
            job_name: Descriptive job name
            config_id: Oracle API config ID
            template_id: Payload template ID
            dataset_id: Source dataset ID
            payload: Oracle JSON payload
            batch_mode: Use batch mode if supported
            user_id: User submitting the job
            
        Returns:
            OracleLoadJob with submission details
            
        Raises:
            HTTPException: If submission fails
        """
        # Get config
        config = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.id == config_id
        ).first()
        
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Oracle config '{config_id}' not found"
            )
        
        # Validate template and dataset exist
        template = db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.id == template_id
        ).first()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template '{template_id}' not found"
            )
        
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found"
            )
        
        # Calculate record counts
        items = payload.get('items', [payload] if isinstance(payload, dict) else [])
        total_records = len(items)
        
        # Create job record
        job = OracleLoadJob(
            job_name=job_name,
            oracle_api_config_id=config_id,
            oracle_payload_template_id=template_id,
            dataset_id=dataset_id,
            payload_json=payload,
            status="PENDING",
            records_submitted=total_records,
            submitted_by=user_id,
            submitted_at=datetime.utcnow()
        )
        
        db.add(job)
        db.flush()  # Get job ID
        
        try:
            # Initialize HTTP client
            auth_handler = OracleAuthHandler(config)
            http_client = OracleHTTPClient(config, auth_handler)
            
            # Submit to Oracle
            logger.info(f"Submitting load job '{job_name}' to Oracle ({total_records} records)")
            
            oracle_response = http_client.submit_load_job(
                payload=payload,
                batch_mode=batch_mode
            )
            
            # Parse Oracle response
            # Oracle typically returns: {"id": "job_id", "status": "PENDING"}
            oracle_job_id = oracle_response.get('id') or oracle_response.get('jobId')
            oracle_status = oracle_response.get('status', 'PENDING')
            
            # Update job with Oracle details
            job.oracle_job_id = oracle_job_id
            job.oracle_response = oracle_response
            job.status = OracleLoadService._map_oracle_status(oracle_status)
            
            db.commit()
            db.refresh(job)
            
            logger.info(f"Job submitted successfully. Oracle Job ID: {oracle_job_id}")
            
            return job
            
        except Exception as e:
            logger.error(f"Failed to submit load job: {str(e)}")
            
            # Update job with error
            job.status = "FAILED"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            
            db.commit()
            db.refresh(job)
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to submit load job: {str(e)}"
            )
    
    # ========================================================================
    # Job Status Monitoring
    # ========================================================================
    
    @staticmethod
    def poll_job_status(
        db: Session,
        job_id: UUID,
        update_results: bool = True
    ) -> OracleLoadJob:
        """
        Poll Oracle for job status and update database
        
        Args:
            db: Database session
            job_id: Load job ID
            update_results: If True, fetch and store results when complete
            
        Returns:
            Updated OracleLoadJob
        """
        job = OracleLoadService.get_job_or_404(db, job_id)
        
        # Don't poll if job is already terminal
        if job.status in ['COMPLETED', 'FAILED', 'CANCELLED']:
            return job
        
        # Get config
        config = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.id == job.oracle_api_config_id
        ).first()
        
        try:
            # Initialize HTTP client
            auth_handler = OracleAuthHandler(config)
            http_client = OracleHTTPClient(config, auth_handler)
            
            # Get job status from Oracle
            oracle_status = http_client.get_job_status(job.oracle_job_id)
            
            # Update job
            job.oracle_response = oracle_status
            job.status = OracleLoadService._map_oracle_status(
                oracle_status.get('status', 'PENDING')
            )
            
            # Parse counts if available
            if 'recordsProcessed' in oracle_status:
                job.records_loaded = oracle_status.get('recordsProcessed', 0)
                job.records_failed = oracle_status.get('recordsFailed', 0)
            
            # If job is complete, fetch results
            if job.status == 'COMPLETED' and update_results:
                job.completed_at = datetime.utcnow()
                OracleLoadService._fetch_and_store_results(db, job, oracle_status)
            
            elif job.status == 'FAILED':
                job.completed_at = datetime.utcnow()
                job.error_message = oracle_status.get('errorMessage', 'Job failed')
            
            db.commit()
            db.refresh(job)
            
            return job
            
        except Exception as e:
            logger.error(f"Failed to poll job status: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to poll job status: {str(e)}"
            )
    
    @staticmethod
    def monitor_job_until_complete(
        db: Session,
        job_id: UUID,
        max_polls: int = 60,
        poll_interval_seconds: int = 5
    ) -> OracleLoadJob:
        """
        Monitor job until completion or timeout
        
        Args:
            db: Database session
            job_id: Load job ID
            max_polls: Maximum number of status checks
            poll_interval_seconds: Seconds between polls
            
        Returns:
            Final OracleLoadJob state
        """
        for i in range(max_polls):
            job = OracleLoadService.poll_job_status(db, job_id)
            
            if job.status in ['COMPLETED', 'FAILED', 'CANCELLED']:
                return job
            
            if i < max_polls - 1:
                time.sleep(poll_interval_seconds)
        
        # Timeout reached
        logger.warning(f"Job {job_id} monitoring timeout after {max_polls} polls")
        return job
    
    # ========================================================================
    # Job Management
    # ========================================================================
    
    @staticmethod
    def cancel_job(db: Session, job_id: UUID) -> OracleLoadJob:
        """Cancel a running load job"""
        job = OracleLoadService.get_job_or_404(db, job_id)
        
        if job.status in ['COMPLETED', 'FAILED', 'CANCELLED']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel job in {job.status} status"
            )
        
        # Get config
        config = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.id == job.oracle_api_config_id
        ).first()
        
        try:
            # Try to cancel in Oracle (if API supports it)
            auth_handler = OracleAuthHandler(config)
            http_client = OracleHTTPClient(config, auth_handler)
            
            # Most Oracle APIs don't support cancel, so this might not work
            # But we'll update our status anyway
            try:
                cancel_url = f"{config.instance_url}/jobs/{job.oracle_job_id}/cancel"
                http_client.post(cancel_url, data={})
            except:
                pass  # Cancel not supported, proceed anyway
            
            # Update our status
            job.status = "CANCELLED"
            job.completed_at = datetime.utcnow()
            
            db.commit()
            db.refresh(job)
            
            logger.info(f"Job {job_id} cancelled")
            
            return job
            
        except Exception as e:
            logger.error(f"Error cancelling job: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to cancel job: {str(e)}"
            )
    
    @staticmethod
    def retry_failed_records(
        db: Session,
        job_id: UUID,
        user_id: str = "admin"
    ) -> OracleLoadJob:
        """
        Retry failed records from a completed job
        
        Creates a new job with only the failed records
        """
        original_job = OracleLoadService.get_job_or_404(db, job_id)
        
        if original_job.status != 'COMPLETED':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only retry failed records from completed jobs"
            )
        
        # Get failed results
        failed_results = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id,
            OracleLoadResult.load_status == 'FAILED'
        ).all()
        
        if not failed_results:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No failed records to retry"
            )
        
        # Reconstruct payload with only failed records
        original_payload = original_job.payload_json
        failed_items = []
        
        for result in failed_results:
            # Get original item from payload
            items = original_payload.get('items', [])
            if result.source_row_number < len(items):
                failed_items.append(items[result.source_row_number])
        
        retry_payload = {"items": failed_items}
        
        # Submit new job
        retry_job = OracleLoadService.submit_load_job(
            db=db,
            job_name=f"{original_job.job_name} (Retry)",
            config_id=original_job.oracle_api_config_id,
            template_id=original_job.oracle_payload_template_id,
            dataset_id=original_job.dataset_id,
            payload=retry_payload,
            user_id=user_id
        )
        
        logger.info(f"Created retry job {retry_job.id} for {len(failed_items)} failed records")
        
        return retry_job
    
    # ========================================================================
    # Query Methods
    # ========================================================================
    
    @staticmethod
    def get_job(db: Session, job_id: UUID) -> Optional[OracleLoadJob]:
        """Get job by ID"""
        return db.query(OracleLoadJob).filter(
            OracleLoadJob.id == job_id
        ).first()
    
    @staticmethod
    def get_job_or_404(db: Session, job_id: UUID) -> OracleLoadJob:
        """Get job by ID or raise 404"""
        job = OracleLoadService.get_job(db, job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Load job '{job_id}' not found"
            )
        return job
    
    @staticmethod
    def list_jobs(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        dataset_id: Optional[UUID] = None,
        config_id: Optional[UUID] = None,
        search: Optional[str] = None
    ) -> tuple[List[OracleLoadJob], int]:
        """List jobs with filtering"""
        query = db.query(OracleLoadJob)
        
        if status:
            query = query.filter(OracleLoadJob.status == status)
        
        if dataset_id:
            query = query.filter(OracleLoadJob.dataset_id == dataset_id)
        
        if config_id:
            query = query.filter(OracleLoadJob.oracle_api_config_id == config_id)
        
        if search:
            query = query.filter(
                or_(
                    OracleLoadJob.job_name.ilike(f"%{search}%"),
                    OracleLoadJob.oracle_job_id.ilike(f"%{search}%")
                )
            )
        
        total = query.count()
        
        jobs = query.order_by(
            OracleLoadJob.submitted_at.desc()
        ).offset(skip).limit(limit).all()
        
        return jobs, total
    
    @staticmethod
    def get_active_jobs(db: Session) -> List[OracleLoadJob]:
        """Get all active (non-terminal) jobs"""
        return db.query(OracleLoadJob).filter(
            OracleLoadJob.status.in_(['PENDING', 'RUNNING'])
        ).order_by(OracleLoadJob.submitted_at.desc()).all()
    
    @staticmethod
    def get_job_summary(db: Session, job_id: UUID) -> Dict[str, Any]:
        """Get job summary with statistics"""
        job = OracleLoadService.get_job_or_404(db, job_id)
        
        # Get result counts
        results_query = db.query(OracleLoadResult).filter(
            OracleLoadResult.load_job_id == job_id
        )
        
        total_results = results_query.count()
        succeeded_count = results_query.filter(
            OracleLoadResult.load_status == 'SUCCESS'
        ).count()
        failed_count = results_query.filter(
            OracleLoadResult.load_status == 'FAILED'
        ).count()
        
        return {
            "job_id": job.id,
            "job_name": job.job_name,
            "status": job.status,
            "oracle_job_id": job.oracle_job_id,
            "submitted_at": job.submitted_at,
            "completed_at": job.completed_at,
            "records_submitted": job.records_submitted,
            "records_loaded": job.records_loaded,
            "records_failed": job.records_failed,
            "results_stored": total_results,
            "results_succeeded": succeeded_count,
            "results_failed": failed_count,
            "error_message": job.error_message
        }
    
    # ========================================================================
    # Batch Operations
    # ========================================================================
    
    @staticmethod
    def submit_batch_jobs(
        db: Session,
        jobs: List[Dict[str, Any]],
        user_id: str = "admin"
    ) -> List[OracleLoadJob]:
        """
        Submit multiple load jobs
        
        Args:
            db: Database session
            jobs: List of job configurations
            user_id: User submitting jobs
            
        Returns:
            List of created OracleLoadJob instances
        """
        created_jobs = []
        
        for job_config in jobs:
            try:
                job = OracleLoadService.submit_load_job(
                    db=db,
                    user_id=user_id,
                    **job_config
                )
                created_jobs.append(job)
            except Exception as e:
                logger.error(f"Failed to submit batch job: {str(e)}")
                # Continue with other jobs
        
        return created_jobs
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    @staticmethod
    def _map_oracle_status(oracle_status: str) -> str:
        """Map Oracle status to our internal status"""
        status_mapping = {
            'PENDING': 'PENDING',
            'RUNNING': 'RUNNING',
            'IN_PROGRESS': 'RUNNING',
            'COMPLETED': 'COMPLETED',
            'SUCCESS': 'COMPLETED',
            'FAILED': 'FAILED',
            'ERROR': 'FAILED',
            'CANCELLED': 'CANCELLED',
            'CANCELED': 'CANCELLED'
        }
        
        return status_mapping.get(oracle_status.upper(), 'PENDING')
    
    @staticmethod
    def _fetch_and_store_results(
        db: Session,
        job: OracleLoadJob,
        oracle_status: Dict[str, Any]
    ):
        """Fetch results from Oracle and store in database"""
        # This is a placeholder - actual implementation depends on Oracle API
        # Some Oracle APIs return results in the status response
        # Others require a separate API call
        
        results = oracle_status.get('results', [])
        
        # If results not in status, they might need to be fetched separately
        if not results and oracle_status.get('resultsUrl'):
            # Fetch from results URL
            # config = job.oracle_api_config
            # http_client = OracleHTTPClient(config, OracleAuthHandler(config))
            # results = http_client.get(oracle_status['resultsUrl'])
            pass
        
        # Store results
        from services.oracle_load_results_service import OracleLoadResultsService
        
        if results:
            OracleLoadResultsService.store_load_results(
                db=db,
                job_id=job.id,
                results=results
            )
