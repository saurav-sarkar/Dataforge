"""
Reporting & Analytics API Endpoints
Statistics, trends, quality metrics, and export capabilities
"""
from typing import Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from api.dependencies import get_platform_db
from services.analytics_service import AnalyticsService
from services.reporting_service import ReportingService
from schemas.reporting_schemas import (
    LoadStatisticsResponse,
    QualityMetricsResponse,
    PerformanceAnalyticsResponse,
    TrendsResponse,
    TrendRequest,
    ExecutiveDashboardResponse,
    LoadHistoryResponse,
    ExportLoadDataRequest,
    ExportQualityReportRequest,
    ExportDiscrepanciesRequest,
    ExportSignOffsRequest,
    GenerateReportRequest,
    ReportResponse,
    AnalyticsFilters
)

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


# ============================================================================
# Statistics & Analytics
# ============================================================================

@router.get(
    "/load-statistics",
    response_model=LoadStatisticsResponse,
    summary="Get Load Statistics",
    description="Get comprehensive load job statistics including success rates and record counts"
)
def get_load_statistics(
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    wave_id: Optional[UUID] = Query(None, description="Filter by wave"),
    date_from: Optional[datetime] = Query(None, description="Start date"),
    date_to: Optional[datetime] = Query(None, description="End date"),
    db: Session = Depends(get_platform_db)
):
    """
    Get comprehensive load statistics.
    
    **Metrics Included:**
    - Total jobs by status
    - Total records (submitted, loaded, failed)
    - Overall success rate
    - Average job duration
    
    **Use Cases:**
    - Executive dashboards
    - Performance monitoring
    - Capacity planning
    - Quality tracking
    """
    return AnalyticsService.get_load_statistics(
        db=db,
        project_id=project_id,
        wave_id=wave_id,
        date_from=date_from,
        date_to=date_to
    )


@router.get(
    "/quality-metrics",
    response_model=QualityMetricsResponse,
    summary="Get Data Quality Metrics",
    description="Get data quality metrics including reconciliation results and discrepancies"
)
def get_quality_metrics(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_platform_db)
):
    """
    Get comprehensive data quality metrics.
    
    **Metrics Included:**
    - Average match percentage
    - Approval/rejection rates
    - Discrepancy counts and types
    - Severity distribution
    
    **Use Cases:**
    - Quality assurance
    - Data governance reporting
    - Continuous improvement
    - Stakeholder confidence
    """
    return AnalyticsService.get_quality_metrics(
        db=db,
        project_id=project_id,
        wave_id=wave_id,
        date_from=date_from,
        date_to=date_to
    )


@router.get(
    "/performance-analytics",
    response_model=PerformanceAnalyticsResponse,
    summary="Get Performance Analytics",
    description="Get performance metrics including duration, throughput, and efficiency"
)
def get_performance_analytics(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_platform_db)
):
    """
    Get performance analytics.
    
    **Metrics Included:**
    - Average/min/max job duration
    - Throughput (records/second)
    - Completed job counts
    
    **Use Cases:**
    - Performance optimization
    - Resource planning
    - Bottleneck identification
    - SLA tracking
    """
    return AnalyticsService.get_performance_analytics(
        db=db,
        project_id=project_id,
        wave_id=wave_id,
        date_from=date_from,
        date_to=date_to
    )


@router.post(
    "/trends",
    response_model=TrendsResponse,
    summary="Get Historical Trends",
    description="Get historical trend data for metrics over time"
)
def get_trends(
    request: TrendRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Get historical trends.
    
    **Metrics:**
    - success_rate: % of successfully loaded records
    - throughput: Records processed per time period
    - error_rate: % of failed records
    
    **Grouping:**
    - daily: Day-by-day trends
    - weekly: Week-by-week trends
    - monthly: Month-by-month trends
    
    **Use Cases:**
    - Trend analysis
    - Predictive planning
    - Quality improvement tracking
    - Performance trends
    """
    trend_data = AnalyticsService.get_trends(
        db=db,
        metric=request.metric,
        grouping=request.grouping,
        project_id=request.project_id,
        wave_id=request.wave_id,
        days_back=request.days_back
    )
    
    return TrendsResponse(
        metric=request.metric,
        grouping=request.grouping,
        data_points=trend_data
    )


@router.get(
    "/dashboard",
    response_model=ExecutiveDashboardResponse,
    summary="Get Executive Dashboard",
    description="Get comprehensive executive dashboard with all key metrics"
)
def get_executive_dashboard(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_platform_db)
):
    """
    Get executive dashboard.
    
    **Includes:**
    - Load statistics
    - Quality metrics
    - Performance analytics
    - Sign-off progress
    - Executive summary
    
    **Use Cases:**
    - Executive reporting
    - Project status reviews
    - Stakeholder updates
    - Go/no-go decisions
    """
    return AnalyticsService.get_executive_dashboard(
        db=db,
        project_id=project_id,
        wave_id=wave_id
    )


@router.get(
    "/load-history",
    response_model=LoadHistoryResponse,
    summary="Get Load History",
    description="Get detailed load history with reconciliation and sign-off status"
)
def get_load_history(
    project_id: Optional[UUID] = Query(None),
    wave_id: Optional[UUID] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_platform_db)
):
    """
    Get detailed load history.
    
    **Includes for Each Job:**
    - Job details and status
    - Record counts and success rates
    - Reconciliation status and match %
    - Sign-off status and stage
    - Duration and timestamps
    
    **Use Cases:**
    - Historical analysis
    - Audit trails
    - Pattern identification
    - Issue investigation
    """
    history = AnalyticsService.get_load_history(
        db=db,
        project_id=project_id,
        wave_id=wave_id,
        limit=limit
    )
    
    return LoadHistoryResponse(
        history=history,
        total=len(history)
    )


# ============================================================================
# Export Endpoints
# ============================================================================

@router.post(
    "/export/loads",
    summary="Export Load Data",
    description="Export load job data as CSV or JSON"
)
def export_load_data(
    request: ExportLoadDataRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Export load job data.
    
    **Formats:**
    - CSV: Comma-separated values for Excel
    - JSON: Structured data for programmatic use
    
    **Includes:**
    - All load job details
    - Record counts and success rates
    - Duration and timestamps
    - Project and wave context
    """
    if request.format == "CSV":
        csv_data = ReportingService.export_load_data_csv(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id,
            date_from=request.date_from,
            date_to=request.date_to
        )
        
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=load_data.csv"}
        )
    else:  # JSON
        json_data = ReportingService.export_load_data_json(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id,
            date_from=request.date_from,
            date_to=request.date_to
        )
        
        return json_data


@router.post(
    "/export/quality",
    summary="Export Quality Report",
    description="Export data quality metrics as CSV or JSON"
)
def export_quality_report(
    request: ExportQualityReportRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Export quality metrics.
    
    **Includes:**
    - Reconciliation results
    - Match percentages
    - Approval/rejection status
    - Discrepancy counts
    """
    if request.format == "CSV":
        csv_data = ReportingService.export_quality_report_csv(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id
        )
        
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=quality_report.csv"}
        )
    else:  # JSON
        # Return quality metrics as JSON
        metrics = AnalyticsService.get_quality_metrics(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id
        )
        return metrics


@router.post(
    "/export/discrepancies",
    summary="Export Discrepancies",
    description="Export discrepancies for a reconciliation"
)
def export_discrepancies(
    request: ExportDiscrepanciesRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Export discrepancies.
    
    **Includes:**
    - Discrepancy type and severity
    - Source vs Oracle values
    - Resolution status
    - Field-level details
    """
    csv_data = ReportingService.export_discrepancies_csv(
        db=db,
        reconciliation_id=request.reconciliation_id
    )
    
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=discrepancies_{request.reconciliation_id}.csv"}
    )


@router.post(
    "/export/sign-offs",
    summary="Export Sign-offs",
    description="Export sign-off data for a project"
)
def export_sign_offs(
    request: ExportSignOffsRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Export sign-offs.
    
    **Includes:**
    - All stages and roles
    - Approval/rejection status
    - Signed by and timestamps
    - Prerequisites and gates
    """
    csv_data = ReportingService.export_sign_offs_csv(
        db=db,
        project_id=request.project_id,
        wave_id=request.wave_id
    )
    
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=sign_offs_{request.project_id}.csv"}
    )


# ============================================================================
# Report Generation
# ============================================================================

@router.post(
    "/generate",
    response_model=ReportResponse,
    summary="Generate Custom Report",
    description="Generate comprehensive custom reports"
)
def generate_report(
    request: GenerateReportRequest,
    db: Session = Depends(get_platform_db)
):
    """
    Generate custom report.
    
    **Report Types:**
    - **EXECUTIVE_SUMMARY**: Complete executive dashboard
    - **DATA_QUALITY**: Quality metrics and discrepancies
    - **PERFORMANCE_ANALYTICS**: Performance trends and metrics
    - **SIGN_OFF_PROGRESS**: Approval workflow status
    
    **Output:** Structured JSON report with all relevant metrics
    """
    if request.report_type == "EXECUTIVE_SUMMARY":
        if not request.project_id:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=400,
                detail="project_id required for executive summary"
            )
        
        data = ReportingService.generate_executive_report(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id
        )
    
    elif request.report_type == "DATA_QUALITY":
        data = ReportingService.generate_quality_report(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id,
            date_from=request.date_from,
            date_to=request.date_to
        )
    
    elif request.report_type == "PERFORMANCE_ANALYTICS":
        data = ReportingService.generate_performance_report(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id,
            days_back=30
        )
    
    elif request.report_type == "SIGN_OFF_PROGRESS":
        if not request.project_id:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=400,
                detail="project_id required for sign-off progress report"
            )
        
        data = ReportingService.generate_sign_off_report(
            db=db,
            project_id=request.project_id,
            wave_id=request.wave_id
        )
    
    return ReportResponse(
        report_type=request.report_type,
        generated_at=datetime.utcnow().isoformat(),
        data=data
    )
