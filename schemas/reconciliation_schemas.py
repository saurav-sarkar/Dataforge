"""
Reconciliation Schemas
Pydantic models for reconciliation API endpoints
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from uuid import UUID
from decimal import Decimal


# ============================================================================
# Reconciliation Trigger Schemas
# ============================================================================

class TriggerReconciliationRequest(BaseModel):
    """Request to trigger reconciliation for a load job"""
    load_job_id: UUID = Field(..., description="Load job to reconcile")
    reconciliation_type: Literal["COUNT", "DETAIL", "FULL"] = Field(
        default="FULL",
        description="Type of reconciliation"
    )
    download_oracle_data: bool = Field(
        default=True,
        description="Download data from Oracle for comparison"
    )
    compare_fields: Optional[List[str]] = Field(
        None,
        description="Specific fields to compare (None = all fields)"
    )
    auto_approve: bool = Field(
        default=False,
        description="Auto-approve if 100% match"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "load_job_id": "uuid-here",
                "reconciliation_type": "FULL",
                "download_oracle_data": True,
                "compare_fields": ["Supplier", "TaxpayerId", "Status"],
                "auto_approve": False
            }
        }


class TriggerReconciliationResponse(BaseModel):
    """Response after triggering reconciliation"""
    reconciliation_id: UUID
    status: str
    message: str
    started_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Reconciliation Base Schemas
# ============================================================================

class ReconciliationBase(BaseModel):
    """Base schema for reconciliation"""
    load_job_id: UUID
    reconciliation_name: Optional[str] = None
    reconciliation_type: str
    status: str


class ReconciliationCreate(ReconciliationBase):
    """Schema for creating reconciliation"""
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    config: Optional[Dict[str, Any]] = None


class ReconciliationResponse(ReconciliationBase):
    """Schema for reconciliation response"""
    id: UUID
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    
    # Counts
    source_record_count: Optional[int] = None
    oracle_record_count: Optional[int] = None
    matched_record_count: Optional[int] = None
    discrepancy_count: Optional[int] = None
    match_percentage: Optional[Decimal] = None
    
    # Config & Results
    config: Optional[Dict[str, Any]] = None
    reconciliation_result: Optional[Dict[str, Any]] = None
    
    # Execution
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    
    # Approval
    approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approval_comments: Optional[str] = None
    
    # Rejection
    rejected: bool
    rejected_by: Optional[str] = None
    rejected_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    
    # Errors
    error_message: Optional[str] = None
    
    # Audit
    created_at: datetime
    created_by: str
    
    class Config:
        from_attributes = True


class ReconciliationList(BaseModel):
    """List of reconciliations with pagination"""
    reconciliations: List[ReconciliationResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Reconciliation Status Schema
# ============================================================================

class ReconciliationStatusResponse(BaseModel):
    """Reconciliation status response"""
    reconciliation_id: UUID
    status: str
    progress: Optional[str] = None
    source_record_count: Optional[int] = None
    oracle_record_count: Optional[int] = None
    matched_record_count: Optional[int] = None
    discrepancy_count: Optional[int] = None
    match_percentage: Optional[float] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


# ============================================================================
# Approval & Rejection Schemas
# ============================================================================

class ApproveReconciliationRequest(BaseModel):
    """Request to approve reconciliation"""
    comments: Optional[str] = Field(
        None,
        max_length=1000,
        description="Approval comments"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "comments": "Data validated and approved for production use"
            }
        }


class ApproveReconciliationResponse(BaseModel):
    """Response after approving reconciliation"""
    reconciliation_id: UUID
    approved: bool
    approved_by: str
    approved_at: datetime
    status: str
    message: str


class RejectReconciliationRequest(BaseModel):
    """Request to reject reconciliation"""
    reason: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Rejection reason (required)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "reason": "Data discrepancies exceed acceptable threshold. Load needs to be corrected and resubmitted."
            }
        }


class RejectReconciliationResponse(BaseModel):
    """Response after rejecting reconciliation"""
    reconciliation_id: UUID
    rejected: bool
    rejected_by: str
    rejected_at: datetime
    status: str
    message: str


# ============================================================================
# Discrepancy Schemas
# ============================================================================

class ReconciliationDiscrepancyBase(BaseModel):
    """Base schema for discrepancy"""
    reconciliation_id: UUID
    source_row_number: Optional[int] = None
    source_record_id: Optional[str] = None
    oracle_object_id: Optional[str] = None
    discrepancy_type: str
    field_name: Optional[str] = None
    source_value: Optional[str] = None
    oracle_value: Optional[str] = None
    severity: Optional[str] = None
    status: str


class ReconciliationDiscrepancyResponse(ReconciliationDiscrepancyBase):
    """Schema for discrepancy response"""
    id: UUID
    resolution_notes: Optional[str] = None
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    details: Optional[Dict[str, Any]] = None
    created_at: datetime
    created_by: str
    
    class Config:
        from_attributes = True


class DiscrepancyList(BaseModel):
    """List of discrepancies with pagination"""
    discrepancies: List[ReconciliationDiscrepancyResponse]
    total: int
    skip: int
    limit: int


class ResolveDiscrepancyRequest(BaseModel):
    """Request to resolve a discrepancy"""
    resolution_notes: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Resolution notes"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "resolution_notes": "Value corrected in Oracle. Verified with business owner."
            }
        }


class ResolveDiscrepancyResponse(BaseModel):
    """Response after resolving discrepancy"""
    discrepancy_id: UUID
    status: str
    resolved_by: str
    resolved_at: datetime
    message: str


# ============================================================================
# Report Schemas
# ============================================================================

class ReconciliationReportResponse(BaseModel):
    """Comprehensive reconciliation report"""
    reconciliation_id: UUID
    reconciliation_name: Optional[str]
    reconciliation_type: str
    status: str
    
    summary: Dict[str, Any] = Field(
        description="Summary statistics"
    )
    discrepancies_by_type: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Discrepancies grouped by type"
    )
    resolution_status: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Resolution status breakdown"
    )
    approval: Dict[str, Any] = Field(
        description="Approval details"
    )
    execution: Dict[str, Any] = Field(
        description="Execution details"
    )


class ReconciliationStatsResponse(BaseModel):
    """Overall reconciliation statistics"""
    total_reconciliations: int
    by_status: List[Dict[str, Any]]
    approved_count: int
    rejected_count: int
    average_match_percentage: float


# ============================================================================
# Batch Reconciliation Schemas
# ============================================================================

class BatchReconciliationRequest(BaseModel):
    """Request to reconcile multiple load jobs"""
    load_job_ids: List[UUID] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="List of load job IDs to reconcile"
    )
    reconciliation_type: Literal["COUNT", "DETAIL", "FULL"] = Field(
        default="FULL"
    )
    auto_approve: bool = Field(default=False)
    
    class Config:
        json_schema_extra = {
            "example": {
                "load_job_ids": ["uuid-1", "uuid-2", "uuid-3"],
                "reconciliation_type": "FULL",
                "auto_approve": False
            }
        }


class BatchReconciliationResponse(BaseModel):
    """Response after batch reconciliation"""
    total_jobs: int
    reconciliations_created: int
    reconciliation_ids: List[UUID]
    failed_jobs: List[Dict[str, Any]] = Field(default_factory=list)
    message: str


# ============================================================================
# Summary Schemas
# ============================================================================

class ReconciliationSummary(BaseModel):
    """Quick summary of reconciliation"""
    reconciliation_id: UUID
    load_job_id: UUID
    status: str
    match_percentage: Optional[float]
    discrepancy_count: int
    approved: bool
    created_at: datetime
