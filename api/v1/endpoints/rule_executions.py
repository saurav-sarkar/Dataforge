"""
Rule Execution API Endpoints
FastAPI router for rule execution management
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.rule_execution_service import RuleExecutionService
from services.rule_service import RuleService
from services.dataset_service import DatasetService
from schemas.rule_execution_schemas import (
    RuleExecutionCreate,
    RuleExecutionUpdate,
    RuleExecutionResponse,
    RuleExecutionDetailResponse,
    RuleExecutionListResponse,
    BatchExecutionRequest,
    BatchExecutionResponse,
    RetryExecutionRequest,
    RetryExecutionResponse,
    ExecutionDetailsListResponse,
    ExecutionStatistics,
)


router = APIRouter(prefix="/rule-executions", tags=["Rule Executions"])


# ============================================================================
# POST /api/v1/rule-executions - Execute a Rule
# ============================================================================

@router.post(
    "",
    response_model=RuleExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute a rule",
    description="Execute a single rule against a dataset or in simulation mode"
)
async def execute_rule(
    execution_data: RuleExecutionCreate,
    db: Session = Depends(get_db)
) -> RuleExecutionResponse:
    """
    Execute a rule and return the execution record.
    
    **Process:**
    1. Validates rule exists and is active
    2. Validates dataset if provided
    3. Creates execution record
    4. Triggers async execution worker (if enabled)
    5. Returns execution tracking record
    
    **Status Flow:**
    - pending → running → completed/failed
    """
    try:
        # Initialize services
        rule_service = RuleService(db)
        execution_service = RuleExecutionService(db)
        
        # Validate rule exists and is active
        rule = rule_service.get_rule(execution_data.rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule {execution_data.rule_id} not found"
            )
        
        if not rule.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rule {rule.name} is not active"
            )
        
        # Validate dataset if provided
        if execution_data.dataset_id:
            dataset_service = DatasetService(db)
            dataset = dataset_service.get_dataset(execution_data.dataset_id)
            if not dataset:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Dataset {execution_data.dataset_id} not found"
                )
        
        # Create execution record
        execution = execution_service.create_execution(
            rule_id=execution_data.rule_id,
            dataset_id=execution_data.dataset_id,
            executed_by=execution_data.executed_by,
            execution_context=execution_data.execution_context
        )
        
        # TODO: Trigger async Celery worker for actual execution
        # celery_app.send_task('execute_rule', args=[str(execution.id)])
        
        return RuleExecutionResponse.model_validate(execution)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute rule: {str(e)}"
        )


# ============================================================================
# POST /api/v1/rule-executions/batch - Batch Execute Rules
# ============================================================================

@router.post(
    "/batch",
    response_model=BatchExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute multiple rules in batch",
    description="Execute multiple rules against a dataset, optionally in parallel"
)
async def execute_rules_batch(
    batch_request: BatchExecutionRequest,
    db: Session = Depends(get_db)
) -> BatchExecutionResponse:
    """
    Execute multiple rules in batch mode.
    
    **Features:**
    - Sequential or parallel execution
    - Shared execution context
    - Atomic batch tracking
    - Individual execution records per rule
    
    **Use Cases:**
    - Apply multiple validation rules
    - Run transformation pipeline
    - Execute ruleset against dataset
    """
    try:
        execution_service = RuleExecutionService(db)
        rule_service = RuleService(db)
        
        # Validate all rules exist
        for rule_id in batch_request.rule_ids:
            rule = rule_service.get_rule(rule_id)
            if not rule:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Rule {rule_id} not found"
                )
            if not rule.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Rule {rule.name} is not active"
                )
        
        # Validate dataset if provided
        if batch_request.dataset_id:
            dataset_service = DatasetService(db)
            dataset = dataset_service.get_dataset(batch_request.dataset_id)
            if not dataset:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Dataset {batch_request.dataset_id} not found"
                )
        
        # Create batch execution
        batch_result = execution_service.create_batch_execution(
            rule_ids=batch_request.rule_ids,
            dataset_id=batch_request.dataset_id,
            executed_by=batch_request.executed_by,
            execution_context=batch_request.execution_context,
            parallel=batch_request.parallel
        )
        
        return batch_result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute batch: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions - List Executions
# ============================================================================

@router.get(
    "",
    response_model=RuleExecutionListResponse,
    summary="List rule executions",
    description="Get paginated list of rule executions with optional filters"
)
async def list_executions(
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Records per page"),
    rule_id: Optional[UUID] = Query(None, description="Filter by rule"),
    dataset_id: Optional[UUID] = Query(None, description="Filter by dataset"),
    status: Optional[str] = Query(None, description="Filter by status"),
    executed_by: Optional[str] = Query(None, description="Filter by user"),
    db: Session = Depends(get_db)
) -> RuleExecutionListResponse:
    """
    List rule executions with pagination and filters.
    
    **Filters:**
    - rule_id: Show executions for specific rule
    - dataset_id: Show executions for specific dataset
    - status: Filter by execution status
    - executed_by: Filter by user
    
    **Sorting:** Most recent first
    """
    try:
        execution_service = RuleExecutionService(db)
        
        # Build filters
        filters = {}
        if rule_id:
            filters['rule_id'] = rule_id
        if dataset_id:
            filters['dataset_id'] = dataset_id
        if status:
            filters['status'] = status
        if executed_by:
            filters['executed_by'] = executed_by
        
        # Get executions
        executions = execution_service.list_executions(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        # Get total count
        total = execution_service.count_executions(filters=filters)
        
        # Calculate pagination
        pages = (total + limit - 1) // limit if limit > 0 else 0
        page = (skip // limit) + 1 if limit > 0 else 1
        
        return RuleExecutionListResponse(
            items=[RuleExecutionResponse.model_validate(e) for e in executions],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list executions: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions/{id} - Get Execution Details
# ============================================================================

@router.get(
    "/{execution_id}",
    response_model=RuleExecutionDetailResponse,
    summary="Get execution details",
    description="Get detailed information about a specific rule execution"
)
async def get_execution(
    execution_id: UUID,
    db: Session = Depends(get_db)
) -> RuleExecutionDetailResponse:
    """
    Get detailed execution information including:
    - Execution metadata
    - Rule and dataset information
    - Execution statistics
    - Result summary
    """
    try:
        execution_service = RuleExecutionService(db)
        
        execution = execution_service.get_execution(execution_id)
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution {execution_id} not found"
            )
        
        # Get detailed information with relationships
        execution_detail = execution_service.get_execution_detail(execution_id)
        
        return RuleExecutionDetailResponse.model_validate(execution_detail)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get execution: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions/rule/{rule_id} - Get Executions by Rule
# ============================================================================

@router.get(
    "/rule/{rule_id}",
    response_model=RuleExecutionListResponse,
    summary="Get executions for a rule",
    description="Get all executions for a specific rule"
)
async def get_executions_by_rule(
    rule_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
) -> RuleExecutionListResponse:
    """
    Get execution history for a specific rule.
    
    **Use Cases:**
    - Monitor rule performance
    - Analyze rule effectiveness
    - Debug rule issues
    - Track rule usage
    """
    try:
        # Verify rule exists
        rule_service = RuleService(db)
        rule = rule_service.get_rule(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule {rule_id} not found"
            )
        
        execution_service = RuleExecutionService(db)
        
        # Build filters
        filters = {'rule_id': rule_id}
        if status:
            filters['status'] = status
        
        executions = execution_service.list_executions(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = execution_service.count_executions(filters=filters)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1
        
        return RuleExecutionListResponse(
            items=[RuleExecutionResponse.model_validate(e) for e in executions],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rule executions: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions/dataset/{dataset_id} - Get Executions by Dataset
# ============================================================================

@router.get(
    "/dataset/{dataset_id}",
    response_model=RuleExecutionListResponse,
    summary="Get executions for a dataset",
    description="Get all executions for a specific dataset"
)
async def get_executions_by_dataset(
    dataset_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
) -> RuleExecutionListResponse:
    """
    Get execution history for a specific dataset.
    
    **Use Cases:**
    - Track dataset quality checks
    - Monitor validation history
    - Analyze dataset processing
    - Debug dataset issues
    """
    try:
        # Verify dataset exists
        dataset_service = DatasetService(db)
        dataset = dataset_service.get_dataset(dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset {dataset_id} not found"
            )
        
        execution_service = RuleExecutionService(db)
        
        # Build filters
        filters = {'dataset_id': dataset_id}
        if status:
            filters['status'] = status
        
        executions = execution_service.list_executions(
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        total = execution_service.count_executions(filters=filters)
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1
        
        return RuleExecutionListResponse(
            items=[RuleExecutionResponse.model_validate(e) for e in executions],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dataset executions: {str(e)}"
        )


# ============================================================================
# POST /api/v1/rule-executions/{id}/retry - Retry Failed Execution
# ============================================================================

@router.post(
    "/{execution_id}/retry",
    response_model=RetryExecutionResponse,
    summary="Retry failed execution",
    description="Retry a failed rule execution with optional context modifications"
)
async def retry_execution(
    execution_id: UUID,
    retry_request: RetryExecutionRequest,
    db: Session = Depends(get_db)
) -> RetryExecutionResponse:
    """
    Retry a failed execution.
    
    **Features:**
    - Reuse original execution context
    - Modify context for retry
    - Reset context to defaults
    - Create new execution record
    - Link to original execution
    
    **Requirements:**
    - Original execution must be in 'failed' status
    """
    try:
        execution_service = RuleExecutionService(db)
        
        # Get original execution
        original = execution_service.get_execution(execution_id)
        if not original:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution {execution_id} not found"
            )
        
        # Verify execution is in failed state
        if original.status != 'failed':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Can only retry failed executions. Current status: {original.status}"
            )
        
        # Create retry execution
        new_execution = execution_service.retry_execution(
            execution_id=execution_id,
            reset_context=retry_request.reset_context,
            modified_context=retry_request.modified_context
        )
        
        return RetryExecutionResponse(
            original_execution_id=execution_id,
            new_execution_id=new_execution.id,
            status='pending',
            message='Retry execution created successfully'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry execution: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions/{id}/details - Get Detailed Results
# ============================================================================

@router.get(
    "/{execution_id}/details",
    response_model=ExecutionDetailsListResponse,
    summary="Get execution detail records",
    description="Get record-level execution details and results"
)
async def get_execution_details(
    execution_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by detail status"),
    db: Session = Depends(get_db)
) -> ExecutionDetailsListResponse:
    """
    Get detailed record-level execution results.
    
    **Returns:**
    - Record-by-record processing results
    - Field-level changes
    - Validation messages
    - Pass/fail status per record
    
    **Use Cases:**
    - Debug rule behavior
    - Analyze validation failures
    - Review transformation results
    - Generate audit reports
    """
    try:
        execution_service = RuleExecutionService(db)
        
        # Verify execution exists
        execution = execution_service.get_execution(execution_id)
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution {execution_id} not found"
            )
        
        # Get execution details
        details = execution_service.get_execution_details(
            execution_id=execution_id,
            skip=skip,
            limit=limit,
            status_filter=status_filter
        )
        
        # Get total count
        total = execution_service.count_execution_details(
            execution_id=execution_id,
            status_filter=status_filter
        )
        
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1
        
        return ExecutionDetailsListResponse(
            items=details,
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get execution details: {str(e)}"
        )


# ============================================================================
# GET /api/v1/rule-executions/statistics - Get Execution Statistics
# ============================================================================

@router.get(
    "/statistics/summary",
    response_model=ExecutionStatistics,
    summary="Get execution statistics",
    description="Get aggregated execution statistics"
)
async def get_execution_statistics(
    rule_id: Optional[UUID] = Query(None, description="Filter by rule"),
    dataset_id: Optional[UUID] = Query(None, description="Filter by dataset"),
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_db)
) -> ExecutionStatistics:
    """
    Get execution statistics and metrics.
    
    **Metrics:**
    - Total executions
    - Success/failure rates
    - Average duration
    - Records processed
    - Performance trends
    
    **Filters:**
    - By rule
    - By dataset
    - By time period
    """
    try:
        execution_service = RuleExecutionService(db)
        
        stats = execution_service.get_execution_statistics(
            rule_id=rule_id,
            dataset_id=dataset_id,
            days=days
        )
        
        return ExecutionStatistics(**stats)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get statistics: {str(e)}"
        )
