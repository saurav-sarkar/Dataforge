"""
Reporting & Sign-off Schemas
Pydantic models for analytics, reporting, and sign-off APIs
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from uuid import UUID
from decimal import Decimal


# ============================================================================
# Analytics & Statistics Schemas
# ============================================================================

class LoadStatisticsResponse(BaseModel):
    """Load statistics response"""
    total_jobs: int
    jobs_by_status: Dict[str, int]
    total_records_submitted: int
    total_records_loaded: int
    total_records_failed: int
    overall_success_rate: float
    average_job_duration_seconds: int


class QualityMetricsResponse(BaseModel):
    """Data quality metrics response"""
    total_reconciliations: int
    average_match_percentage: float
    approved_reconciliations: int
    rejected_reconciliations: int
    approval_rate: float
    total_discrepancies: int
    discrepancies_by_type: Dict[str, int]
    discrepancies_by_severity: Dict[str, int]


class PerformanceAnalyticsResponse(BaseModel):
    """Performance analytics response"""
    completed_jobs: int
    average_duration_seconds: float
    min_duration_seconds: float
    max_duration_seconds: float
    average_throughput_records_per_second: float


class TrendDataPoint(BaseModel):
    """Single trend data point"""
    date: str
    job_count: int
    total_submitted: int
    total_loaded: int
    total_failed: int
    success_rate: float
    error_rate: float


class TrendsResponse(BaseModel):
    """Historical trends response"""
    metric: str
    grouping: str
    data_points: List[TrendDataPoint]


class ExecutiveDashboardResponse(BaseModel):
    """Executive dashboard response"""
    summary: Dict[str, Any]
    load_statistics: LoadStatisticsResponse
    quality_metrics: QualityMetricsResponse
    performance_metrics: PerformanceAnalyticsResponse
    sign_off_progress: Dict[str, Any]


class LoadHistoryItem(BaseModel):
    """Single load history item"""
    job_id: UUID
    job_name: str
    status: str
    submitted_at: Optional[str]
    completed_at: Optional[str]
    duration_seconds: Optional[int]
    records_submitted: Optional[int]
    records_loaded: Optional[int]
    records_failed: Optional[int]
    success_rate: float
    reconciliation_status: Optional[str]
    reconciliation_match: Optional[float]
    sign_off_status: Optional[str]
    sign_off_stage: Optional[str]


class LoadHistoryResponse(BaseModel):
    """Load history response"""
    history: List[LoadHistoryItem]
    total: int


# ============================================================================
# Sign-off Schemas
# ============================================================================

class SignOffCreate(BaseModel):
    """Create sign-off request"""
    project_id: UUID = Field(..., description="Project ID")
    stage: Literal[
        "DATA_MAPPING",
        "LOAD_PREPARATION",
        "SAMPLE_LOAD",
        "FULL_LOAD",
        "POST_LOAD_VALIDATION",
        "PRODUCTION_RELEASE"
    ] = Field(..., description="Sign-off stage")
    role: Literal[
        "PROJECT_MANAGER",
        "FUNCTIONAL_CONSULTANT",
        "BUSINESS_OWNER",
        "DATA_STEWARD",
        "TECHNICAL_LEAD",
        "COMPLIANCE_OFFICER"
    ] = Field(..., description="Required role")
    wave_id: Optional[UUID] = Field(None, description="Wave ID (optional)")
    dataset_id: Optional[UUID] = Field(None, description="Dataset ID (optional)")
    load_job_id: Optional[UUID] = Field(None, description="Load job ID (for load-related sign-offs)")
    reconciliation_id: Optional[UUID] = Field(None, description="Reconciliation ID (for validation sign-offs)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "uuid-here",
                "stage": "SAMPLE_LOAD",
                "role": "FUNCTIONAL_CONSULTANT",
                "load_job_id": "uuid-here"
            }
        }


class ApproveSignOffRequest(BaseModel):
    """Approve sign-off request"""
    user_id: str = Field(..., min_length=1, max_length=100, description="User ID")
    user_email: str = Field(..., description="User email for notifications")
    comments: Optional[str] = Field(None, max_length=2000, description="Approval comments")
    evidence: Optional[Dict[str, Any]] = Field(None, description="Evidence/attachments metadata")
    metrics: Optional[Dict[str, Any]] = Field(None, description="Metrics for data-driven approval")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "john.doe",
                "user_email": "john.doe@company.com",
                "comments": "Sample load validated successfully. All 10 records loaded without errors.",
                "metrics": {
                    "records_tested": 10,
                    "success_rate": 100.0,
                    "errors": 0
                }
            }
        }


class RejectSignOffRequest(BaseModel):
    """Reject sign-off request"""
    user_id: str = Field(..., min_length=1, max_length=100)
    user_email: str = Field(...)
    rejection_reason: str = Field(..., min_length=10, max_length=2000, description="Rejection reason (required)")
    comments: Optional[str] = Field(None, max_length=2000)
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "jane.smith",
                "user_email": "jane.smith@company.com",
                "rejection_reason": "Sample load failed validation. 3 out of 10 records had data quality issues that need to be corrected before proceeding."
            }
        }


class SignOffResponse(BaseModel):
    """Sign-off response"""
    id: UUID
    project_id: UUID
    wave_id: Optional[UUID]
    dataset_id: Optional[UUID]
    load_job_id: Optional[UUID]
    reconciliation_id: Optional[UUID]
    stage: str
    role: str
    status: str
    signed_by: Optional[str]
    signed_by_email: Optional[str]
    signed_at: Optional[datetime]
    comments: Optional[str]
    rejection_reason: Optional[str]
    prerequisites_met: bool
    can_proceed: bool
    evidence: Optional[Dict[str, Any]]
    metrics: Optional[Dict[str, Any]]
    created_at: datetime
    created_by: str
    
    class Config:
        from_attributes = True


class SignOffList(BaseModel):
    """List of sign-offs"""
    sign_offs: List[SignOffResponse]
    total: int
    skip: int
    limit: int


class StageGateCheckResponse(BaseModel):
    """Stage gate check response"""
    can_proceed: bool
    target_stage: str
    prerequisites_met: bool
    blockers: List[Dict[str, Any]]
    required_roles: List[str]
    min_approvals: int


class StageProgressResponse(BaseModel):
    """Stage progress response"""
    stage: str
    required_approvals: int
    total_sign_offs: int
    approved: int
    rejected: int
    pending: int
    stage_complete: bool
    required_roles: List[str]


class AllStagesProgressResponse(BaseModel):
    """All stages progress"""
    stages: Dict[str, StageProgressResponse]


# ============================================================================
# Export & Report Generation Schemas
# ============================================================================

class ExportFormat(str):
    """Export format enumeration"""
    CSV = "CSV"
    JSON = "JSON"
    EXCEL = "EXCEL"


class ExportLoadDataRequest(BaseModel):
    """Export load data request"""
    format: Literal["CSV", "JSON"] = Field(default="CSV")
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class ExportQualityReportRequest(BaseModel):
    """Export quality report request"""
    format: Literal["CSV", "JSON"] = Field(default="CSV")
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None


class ExportDiscrepanciesRequest(BaseModel):
    """Export discrepancies request"""
    reconciliation_id: UUID
    format: Literal["CSV", "JSON"] = Field(default="CSV")


class ExportSignOffsRequest(BaseModel):
    """Export sign-offs request"""
    project_id: UUID
    wave_id: Optional[UUID] = None
    format: Literal["CSV", "JSON"] = Field(default="CSV")


class GenerateReportRequest(BaseModel):
    """Generate custom report request"""
    report_type: Literal[
        "EXECUTIVE_SUMMARY",
        "DATA_QUALITY",
        "PERFORMANCE_ANALYTICS",
        "SIGN_OFF_PROGRESS"
    ] = Field(...)
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    include_details: bool = Field(default=True)
    
    class Config:
        json_schema_extra = {
            "example": {
                "report_type": "EXECUTIVE_SUMMARY",
                "project_id": "uuid-here",
                "include_details": True
            }
        }


class ReportResponse(BaseModel):
    """Generated report response"""
    report_type: str
    generated_at: str
    data: Dict[str, Any]


# ============================================================================
# Filter & Query Schemas
# ============================================================================

class AnalyticsFilters(BaseModel):
    """Analytics filters"""
    project_id: Optional[UUID] = Field(None, description="Filter by project")
    wave_id: Optional[UUID] = Field(None, description="Filter by wave")
    date_from: Optional[datetime] = Field(None, description="Start date")
    date_to: Optional[datetime] = Field(None, description="End date")


class TrendRequest(BaseModel):
    """Trend analysis request"""
    metric: Literal["success_rate", "throughput", "error_rate"] = Field(
        default="success_rate",
        description="Metric to analyze"
    )
    grouping: Literal["daily", "weekly", "monthly"] = Field(
        default="daily",
        description="Time grouping"
    )
    days_back: int = Field(default=30, ge=1, le=365, description="Days to look back")
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None


# ============================================================================
# Notification Schemas (for future webhook integration)
# ============================================================================

class NotificationCreate(BaseModel):
    """Create notification"""
    notification_type: Literal["EMAIL", "WEBHOOK", "SLACK", "TEAMS"]
    event_type: str
    recipients: List[str]
    subject: Optional[str] = None
    message: str
    project_id: Optional[UUID] = None
    wave_id: Optional[UUID] = None
    load_job_id: Optional[UUID] = None
    reconciliation_id: Optional[UUID] = None
    sign_off_id: Optional[UUID] = None


class NotificationResponse(BaseModel):
    """Notification response"""
    id: UUID
    notification_type: str
    event_type: str
    status: str
    sent_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================================
# Dashboard Widget Schemas
# ============================================================================

class KPIWidget(BaseModel):
    """KPI widget data"""
    title: str
    value: Any
    unit: Optional[str] = None
    trend: Optional[str] = None  # "up", "down", "stable"
    change_percentage: Optional[float] = None


class ChartWidget(BaseModel):
    """Chart widget data"""
    title: str
    chart_type: str  # "line", "bar", "pie", "area"
    data: List[Dict[str, Any]]
    x_axis: Optional[str] = None
    y_axis: Optional[str] = None


class DashboardResponse(BaseModel):
    """Complete dashboard response"""
    kpis: List[KPIWidget]
    charts: List[ChartWidget]
    recent_activity: List[Dict[str, Any]]
    alerts: List[Dict[str, Any]]


# ============================================================================
# Batch Operations Schemas
# ============================================================================

class BatchCreateSignOffsRequest(BaseModel):
    """Batch create sign-offs"""
    project_id: UUID
    wave_id: Optional[UUID] = None
    stages: List[Literal[
        "DATA_MAPPING",
        "LOAD_PREPARATION",
        "SAMPLE_LOAD",
        "FULL_LOAD",
        "POST_LOAD_VALIDATION",
        "PRODUCTION_RELEASE"
    ]]
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "uuid-here",
                "stages": ["DATA_MAPPING", "LOAD_PREPARATION"]
            }
        }


class BatchCreateSignOffsResponse(BaseModel):
    """Batch create sign-offs response"""
    created_count: int
    sign_off_ids: List[UUID]
    failed: List[Dict[str, str]]


# ============================================================================
# Scheduled Reports Schemas
# ============================================================================

class ScheduleReportRequest(BaseModel):
    """Schedule report request"""
    report_name: str = Field(..., min_length=1, max_length=200)
    report_type: str
    schedule_type: Literal["DAILY", "WEEKLY", "MONTHLY", "ADHOC"]
    schedule_config: Dict[str, Any]
    parameters: Optional[Dict[str, Any]] = None
    recipients: Dict[str, Any]
    enabled: bool = Field(default=True)


class ScheduledReportResponse(BaseModel):
    """Scheduled report response"""
    id: UUID
    report_name: str
    report_type: str
    schedule_type: str
    enabled: bool
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True
