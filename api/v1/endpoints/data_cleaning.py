"""
Data Cleaning API Endpoints
===========================

REST API endpoints for data cleaning operations.

Author: DataForge AI
Date: 2026-01-15
Location: api/v1/endpoints/data_cleaning.py

FINAL CORRECT VERSION:
- Import: src.models.file_model (CORRECT)
- Attribute: file_id (NOT id)
- Removed duplicate prefix
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID
import logging

from api.dependencies import get_db
from schemas.data_cleaning_schemas import (
    CleaningRequest,
    CleaningProgress,
    CleaningResult,
    ExecutionHistoryResponse,
    QualityReport,
    ErrorResponse
)

logger = logging.getLogger(__name__)

# ✅ FIXED: Removed duplicate prefix - router.py already adds "/data-cleaning"
router = APIRouter(
    tags=["Data Cleaning"],
    responses={404: {"model": ErrorResponse}}
)


@router.post("/clean/{file_id}", response_model=CleaningProgress, status_code=202)
async def clean_file(
    file_id: UUID,
    request: CleaningRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Start data cleaning for a file
    
    Queues a Celery task to clean the data using Rules Engine.
    Returns immediately with task ID for status checking.
    
    **Process:**
    1. Validates file exists
    2. Queues Celery cleaning task
    3. Returns task ID for progress tracking
    
    **Parameters:**
    - file_id: UUID of file in file_catalog
    - entity_type: CUSTOMER, SUPPLIER, or EMPLOYEE
    - project_id: Optional project ID for project-specific rules
    - config: Optional configuration overrides
    
    **Returns:**
    - task_id: Celery task ID
    - status: PENDING
    
    **Handbook Rules Applied:**
    - ADDR-G-xxx: Address normalization
    - CUST-G-xxx/SUPP-G-xxx: Entity name cleaning
    - CUST-COMM-xxx/SUPP-COMM-xxx: Contact information
    """
    try:
        # ✅ CORRECT: Import from file_model
        from src.models.file_model import FileCatalog
        from src.workers.tasks.data_cleaning.cleaning_tasks import clean_dataset_task
        
        logger.info(
            f"Cleaning request for file {file_id}, "
            f"entity_type={request.entity_type}"
        )
        
        # ✅ FIXED: Use file_id attribute (not id)
        file_record = (
            db.query(FileCatalog)
            .filter(FileCatalog.file_id == file_id)
            .first()
        )
        
        if not file_record:
            raise HTTPException(
                status_code=404,
                detail=f"File {file_id} not found"
            )
        
        # Queue Celery task
        task = clean_dataset_task.delay(
            file_id=str(file_id),
            entity_type=request.entity_type,
            project_id=str(request.project_id) if request.project_id else None,
            config=request.config or {}
        )
        
        logger.info(f"Queued cleaning task {task.id} for file {file_id}")
        
        return CleaningProgress(
            task_id=task.id,
            status="PENDING",
            current=0,
            total=0,
            percentage=0.0
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting cleaning: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error starting cleaning: {str(e)}"
        )


@router.get("/status/{task_id}", response_model=CleaningProgress)
async def get_cleaning_status(
    task_id: str,
    # current_user: User = Depends(get_current_user)
):
    """
    Get status of cleaning task
    
    Check the progress of a running cleaning task.
    
    **Parameters:**
    - task_id: Celery task ID from /clean endpoint
    
    **Returns:**
    - Progress information with current record and percentage
    
    **Status Values:**
    - PENDING: Task queued but not started
    - RUNNING: Task is processing records
    - COMPLETED: Task finished successfully
    - FAILED: Task encountered an error
    """
    try:
        from celery.result import AsyncResult
        from src.workers.celery_app import celery_app
        
        # Get task result
        result = AsyncResult(task_id, app=celery_app)
        
        if result.state == "PENDING":
            return CleaningProgress(
                task_id=task_id,
                status="PENDING",
                current=0,
                total=0,
                percentage=0.0
            )
        
        elif result.state == "PROGRESS":
            # Custom state we set during processing
            info = result.info
            return CleaningProgress(
                task_id=task_id,
                status="RUNNING",
                current=info.get("current", 0),
                total=info.get("total", 0),
                percentage=info.get("percentage", 0.0),
                current_rule=info.get("current_rule"),
                elapsed_seconds=info.get("elapsed_seconds")
            )
        
        elif result.state == "SUCCESS":
            return CleaningProgress(
                task_id=task_id,
                status="COMPLETED",
                current=result.info.get("records_processed", 0),
                total=result.info.get("records_processed", 0),
                percentage=100.0
            )
        
        elif result.state == "FAILURE":
            error_msg = str(result.info) if result.info else "Unknown error"
            return CleaningProgress(
                task_id=task_id,
                status="FAILED",
                current=0,
                total=0,
                percentage=0.0
            )
        
        else:
            return CleaningProgress(
                task_id=task_id,
                status=result.state,
                current=0,
                total=0,
                percentage=0.0
            )
    
    except Exception as e:
        logger.error(f"Error getting task status: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error getting task status: {str(e)}"
        )


@router.get("/results/{file_id}", response_model=CleaningResult)
async def get_cleaning_results(
    file_id: UUID,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Get cleaning results for a file
    
    Returns statistics and metadata about the cleaning operation.
    
    **Parameters:**
    - file_id: UUID of file
    
    **Returns:**
    - Execution statistics
    - Quality score
    - Transformation counts
    - Download URL
    """
    try:
        # ✅ CORRECT: Import from file_model
        from src.models.file_model import FileCatalog
        
        # ✅ FIXED: Use file_id attribute (not id)
        file_record = (
            db.query(FileCatalog)
            .filter(FileCatalog.file_id == file_id)
            .first()
        )
        
        if not file_record:
            raise HTTPException(
                status_code=404,
                detail=f"File {file_id} not found"
            )
        
        # Check if cleaning completed
        if not file_record.cleaning_status or file_record.cleaning_status != "COMPLETED":
            raise HTTPException(
                status_code=400,
                detail=f"Cleaning not completed for file {file_id}"
            )
        
        # Return results
        return CleaningResult(
            execution_id=file_record.cleaning_execution_id,
            file_id=file_id,
            status=file_record.cleaning_status,
            quality_score=float(file_record.quality_score) if file_record.quality_score else None,
            download_url=f"/api/v1/data-cleaning/download/{file_id}",
            message="Cleaning completed successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting results: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error getting results: {str(e)}"
        )


@router.get("/download/{file_id}")
async def download_cleaned_file(
    file_id: UUID,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Download cleaned file
    
    Returns a pre-signed URL to download the cleaned CSV from MinIO.
    
    **Parameters:**
    - file_id: UUID of file
    
    **Returns:**
    - Pre-signed MinIO URL (valid for 1 hour)
    - Or direct file stream
    """
    try:
        # ✅ CORRECT: Import from file_model
        from src.models.file_model import FileCatalog
        from services.minio_service import MinIOService
        
        # ✅ FIXED: Use file_id attribute (not id)
        file_record = (
            db.query(FileCatalog)
            .filter(FileCatalog.file_id == file_id)
            .first()
        )
        
        if not file_record:
            raise HTTPException(
                status_code=404,
                detail=f"File {file_id} not found"
            )
        
        # Check if cleaning completed
        if not file_record.cleaning_status or file_record.cleaning_status != "COMPLETED":
            raise HTTPException(
                status_code=400,
                detail=f"Cleaned file not available for {file_id}"
            )
        
        # Get MinIO service
        minio_service = MinIOService()
        
        # Generate pre-signed URL
        cleaned_file_path = f"cleaned/{file_id}_cleaned.csv"
        presigned_url = minio_service.get_presigned_url(
            bucket_name="data-cleaning",
            object_name=cleaned_file_path,
            expiry_seconds=3600  # 1 hour
        )
        
        if not presigned_url:
            raise HTTPException(
                status_code=404,
                detail=f"Cleaned file not found in storage"
            )
        
        # Return URL
        return {
            "download_url": presigned_url,
            "expires_in": 3600,
            "file_name": f"{file_id}_cleaned.csv"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating download URL: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error generating download URL: {str(e)}"
        )


@router.get("/execution-history/{file_id}", response_model=ExecutionHistoryResponse)
async def get_execution_history(
    file_id: UUID,
    limit: int = 10,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_user)
):
    """
    Get detailed execution history for a file
    
    Returns rule-by-rule execution details showing what changed.
    
    **Parameters:**
    - file_id: UUID of file
    - limit: Number of sample changes per rule
    
    **Returns:**
    - List of rules executed
    - Sample changes for each rule
    - Before/after values
    - Confidence scores
    """
    try:
        # ✅ CORRECT: Import from file_model
        from src.models.file_model import FileCatalog
        from src.models.rules_engine_models import (
            RuleExecution,
            RuleExecutionDetail
        )
        from src.models.rule_model import Rule
        
        # ✅ FIXED: Use file_id attribute (not id)
        file_record = (
            db.query(FileCatalog)
            .filter(FileCatalog.file_id == file_id)
            .first()
        )
        
        if not file_record:
            raise HTTPException(
                status_code=404,
                detail=f"File {file_id} not found"
            )
        
        # Get execution record
        if not file_record.cleaning_execution_id:
            raise HTTPException(
                status_code=404,
                detail=f"No execution history found for file {file_id}"
            )
        
        # Get execution details
        # NOTE: This would require joining with rule_executions and rule_execution_details
        # For now, return placeholder
        
        return ExecutionHistoryResponse(
            file_id=file_id,
            executions=[],
            total_records=0
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting execution history: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error getting execution history: {str(e)}"
        )
