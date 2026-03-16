"""
Rule Execution API Schemas
Pydantic schemas for Rule Execution endpoints
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Rule Execution Schemas
# ============================================================================

class RuleExecutionBase(BaseModel):
    """Base schema for Rule Execution"""
    rule_id: UUID = Field(..., description="Rule to execute")
    dataset_id: Optional[UUID] = Field(None, description="Target dataset")
    executed_by: str = Field(..., description="User executing the rule")
    execution_context: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Execution context and parameters"
    )


class RuleExecutionCreate(RuleExecutionBase):
    """Schema for creating a rule execution"""
    pass


class RuleExecutionUpdate(BaseModel):
    """Schema for updating a rule execution"""
    status: Optional[str] = Field(None, description="Execution status")
    result: Optional[Dict[str, Any]] = Field(None, description="Execution result")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    execution_context: Optional[Dict[str, Any]] = Field(None, description="Updated context")


class RuleExecutionResponse(RuleExecutionBase):
    """Schema for Rule Execution response"""
    id: UUID
    status: str = Field(..., description="Execution status: pending, running, completed, failed")
    started_at: Optional[datetime] = Field(None, description="Execution start time")
    completed_at: Optional[datetime] = Field(None, description="Execution completion time")
    duration_seconds: Optional[float] = Field(None, description="Execution duration")
    records_processed: int = Field(0, description="Number of records processed")
    records_passed: int = Field(0, description="Number of records that passed")
    records_failed: int = Field(0, description="Number of records that failed")
    result: Optional[Dict[str, Any]] = Field(None, description="Execution result")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class RuleExecutionDetailResponse(RuleExecutionResponse):
    """Extended schema with execution details"""
    rule_name: Optional[str] = Field(None, description="Name of executed rule")
    dataset_name: Optional[str] = Field(None, description="Name of target dataset")
    execution_details: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list,
        description="Detailed execution logs"
    )


class RuleExecutionListResponse(BaseModel):
    """Schema for paginated list of rule executions"""
    items: List[RuleExecutionResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Batch Execution Schemas
# ============================================================================

class BatchExecutionRequest(BaseModel):
    """Schema for batch rule execution"""
    rule_ids: List[UUID] = Field(..., min_length=1, description="List of rules to execute")
    dataset_id: Optional[UUID] = Field(None, description="Target dataset for all rules")
    executed_by: str = Field(..., description="User executing the rules")
    execution_context: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Shared execution context"
    )
    parallel: bool = Field(False, description="Execute rules in parallel")


class BatchExecutionResponse(BaseModel):
    """Schema for batch execution response"""
    batch_id: UUID = Field(..., description="Batch execution identifier")
    total_rules: int = Field(..., description="Total number of rules")
    executions: List[RuleExecutionResponse] = Field(..., description="Individual executions")
    status: str = Field(..., description="Overall batch status")
    started_at: datetime
    

class BatchExecutionStatus(BaseModel):
    """Schema for batch execution status"""
    batch_id: UUID
    total_rules: int
    completed: int
    failed: int
    pending: int
    status: str
    progress_percentage: float


# ============================================================================
# Retry Schemas
# ============================================================================

class RetryExecutionRequest(BaseModel):
    """Schema for retrying a failed execution"""
    reset_context: bool = Field(
        False,
        description="Reset execution context to original"
    )
    modified_context: Optional[Dict[str, Any]] = Field(
        None,
        description="Modified context for retry"
    )
    

class RetryExecutionResponse(BaseModel):
    """Schema for retry execution response"""
    original_execution_id: UUID
    new_execution_id: UUID
    status: str
    message: str


# ============================================================================
# Execution Details Schemas
# ============================================================================

class ExecutionDetailResponse(BaseModel):
    """Schema for detailed execution results"""
    id: UUID
    execution_id: UUID
    record_id: Optional[str] = Field(None, description="Record identifier")
    field_name: Optional[str] = Field(None, description="Field name")
    original_value: Optional[str] = Field(None, description="Original value")
    new_value: Optional[str] = Field(None, description="New value after rule")
    status: str = Field(..., description="Detail status: pass, fail, skip")
    validation_message: Optional[str] = Field(None, description="Validation message")
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ExecutionDetailsListResponse(BaseModel):
    """Schema for paginated execution details"""
    items: List[ExecutionDetailResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Statistics Schemas
# ============================================================================

class ExecutionStatistics(BaseModel):
    """Schema for execution statistics"""
    total_executions: int
    completed: int
    failed: int
    pending: int
    running: int
    success_rate: float
    average_duration_seconds: Optional[float]
    total_records_processed: int
    total_records_passed: int
    total_records_failed: int


class RuleExecutionSummary(BaseModel):
    """Schema for rule-specific execution summary"""
    rule_id: UUID
    rule_name: str
    total_executions: int
    last_execution_at: Optional[datetime]
    success_rate: float
    average_duration_seconds: Optional[float]


# ============================================================================
# Filter Schemas
# ============================================================================

class ExecutionFilters(BaseModel):
    """Schema for filtering executions"""
    rule_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    status: Optional[str] = None
    executed_by: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    min_duration: Optional[float] = None
    max_duration: Optional[float] = None
