"""
DFSecure — Security Scan Endpoints
Start, list, and view compliance scan results.
"""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.scan import (
    ScanCreateRequest,
    ScanResponse,
    ScanListResponse,
    ScanStartResponse,
    ScanResultResponse,
    ScanResultListResponse,
    QuickCheckRequest,
    QuickCheckResponse,
    ScanDashboardResponse,
)
from src.services.security_scan_service import SecurityScanService
from src.services.connection_service import ConnectionService
from src.services.user_service import UserService
from src.services.audit_service import AuditService
from src.workers.tasks import run_security_scan_task

router = APIRouter(prefix="/scans", tags=["scans"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.post("", response_model=ScanStartResponse)
def create_scan(
    data: ScanCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    conn_svc = ConnectionService(db)
    conn = conn_svc.get(data.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    scan_svc = SecurityScanService(db)
    scan = scan_svc.create_scan(
        connection_id=data.connection_id,
        user_id=user_id,
        project_id=data.project_id,
        scan_type=data.scan_type,
        target_entity_codes=data.target_entity_codes,
        target_user_ids=data.target_user_ids,
    )

    # Flush to get scan.id before dispatching task
    db.flush()

    task = run_security_scan_task.delay(scan_id=scan.id, user_id=user_id)

    AuditService(db).log(
        user_id=user_id,
        action="SECURITY_SCAN_STARTED",
        resource_type="security_scan",
        resource_id=scan.id,
        connection_id=data.connection_id,
        detail={
            "scan_type": data.scan_type,
            "task_id": task.id,
            "entity_codes": data.target_entity_codes,
        },
        ip_address=_get_ip(request),
    )

    return ScanStartResponse(
        scan_id=scan.id,
        task_id=task.id,
        message="Security scan started. Poll scan status for progress.",
    )


@router.get("", response_model=ScanListResponse)
def list_scans(
    connection_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    scan_svc = SecurityScanService(db)
    items, total = scan_svc.list_scans(connection_id=connection_id, skip=skip, limit=limit)
    return ScanListResponse(
        items=[ScanResponse.model_validate(s) for s in items],
        total=total,
    )


@router.get("/dashboard", response_model=ScanDashboardResponse)
def scan_dashboard(
    connection_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    scan_svc = SecurityScanService(db)
    stats = scan_svc.dashboard(connection_id=connection_id)
    return ScanDashboardResponse(**stats)


@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    scan_svc = SecurityScanService(db)
    scan = scan_svc.get(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return ScanResponse.model_validate(scan)


@router.get("/{scan_id}/results", response_model=ScanResultListResponse)
def get_scan_results(
    scan_id: str,
    entity_code: str | None = None,
    fusion_user_id: str | None = None,
    compliance_status: str | None = None,
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    scan_svc = SecurityScanService(db)
    scan = scan_svc.get(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    items, total = scan_svc.get_results(
        scan_id=scan_id,
        entity_code=entity_code,
        fusion_user_id=fusion_user_id,
        compliance_status=compliance_status,
        skip=skip,
        limit=limit,
    )
    return ScanResultListResponse(
        items=[ScanResultResponse.model_validate(r) for r in items],
        total=total,
    )


@router.get("/{scan_id}/export/csv")
def export_scan_csv(
    scan_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Export scan results as CSV."""
    scan_svc = SecurityScanService(db)
    scan = scan_svc.get(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    items, total = scan_svc.get_results(scan_id=scan_id, skip=0, limit=10000)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Entity Code", "Operation Type", "Required Role",
        "Has Role", "Has Data Access", "Compliance Status", "Recommendation",
    ])
    for r in items:
        writer.writerow([
            r.entity_code, r.operation_type or "", r.required_role_code,
            "Yes" if r.has_role else "No",
            "Yes" if r.has_data_access else "No",
            r.compliance_status, r.recommendation or "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=scan_{scan_id[:8]}_results.csv"},
    )


@router.get("/{scan_id}/export/pdf")
def export_scan_pdf(scan_id: str, db: Session = Depends(get_db)):
    """Export scan results as a PDF compliance report."""
    from src.services.report_export_service import ReportExportService
    svc = ReportExportService(db)
    pdf_bytes = svc.export_scan_pdf(scan_id)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=dfsecure_report_{scan_id[:8]}.pdf"},
    )


@router.get("/{scan_id}/export/xlsx")
def export_scan_xlsx(scan_id: str, db: Session = Depends(get_db)):
    """Export scan results as an XLSX spreadsheet."""
    from src.services.report_export_service import ReportExportService
    svc = ReportExportService(db)
    xlsx_bytes = svc.export_scan_xlsx(scan_id)
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=dfsecure_report_{scan_id[:8]}.xlsx"},
    )


@router.post("/quick-check", response_model=QuickCheckResponse)
async def quick_check(
    data: QuickCheckRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Quick compliance check: does user X have access for entity Y?"""
    conn_svc = ConnectionService(db)
    conn = conn_svc.get(data.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    user_svc = UserService(db)
    user = user_svc.get(data.fusion_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    client = conn_svc.build_http_client(conn)
    scan_svc = SecurityScanService(db)
    result = await scan_svc.quick_check(client, user, data.entity_code)
    return QuickCheckResponse(**result)
