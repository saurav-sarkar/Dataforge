"""
Oracle Fusion Endpoint Discovery API

11 endpoints for the discovery workflow:
  1. POST   /runs              - Start discovery
  2. GET    /runs              - List runs
  3. GET    /runs/{run_id}     - Get run detail
  4. POST   /runs/{run_id}/cancel - Cancel
  5. GET    /runs/{run_id}/results - Get results
  6. GET    /runs/{run_id}/results/summary - Summary
  7. PATCH  /runs/{run_id}/results/{result_id} - Review single
  8. POST   /runs/{run_id}/results/bulk-review - Bulk review
  9. POST   /runs/{run_id}/commit - Commit approved
  10. GET   /runs/{run_id}/diff-report - Diff report
  11. POST  /preview           - Preview/dry-run
"""

from typing import Optional
from uuid import UUID

import io

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from src.core.database import get_platform_db
from services.oracle_discovery_service import OracleDiscoveryService
from schemas.oracle_discovery_schemas import (
    StartDiscoveryRequest,
    DiscoveryPreviewRequest,
    ReviewResultRequest,
    BulkReviewRequest,
    CommitDiscoveryRequest,
    DiscoveryRunResponse,
    DiscoveryRunListResponse,
    DiscoveryRunSummaryResponse,
    DiscoveryResultResponse,
    DiscoveryResultListResponse,
    DiscoveryPreviewResponse,
    DiffDetailResponse,
    CommitResponse,
)

router = APIRouter(
    prefix="/oracle-discovery",
    tags=["Oracle Discovery"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"},
    },
)


# ──────────────────────────────────────────────────────────────
# 1. POST /runs — Start discovery
# ──────────────────────────────────────────────────────────────
@router.post(
    "/runs",
    response_model=DiscoveryRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new endpoint discovery run",
)
def start_discovery(
    request: StartDiscoveryRequest,
    db: Session = Depends(get_platform_db),
):
    """
    Start a new Oracle Fusion endpoint discovery run.

    Creates a DiscoveryRun record and dispatches a Celery task
    to execute the actual discovery asynchronously.
    """
    try:
        run = OracleDiscoveryService.start_discovery(
            db=db,
            project_id=request.project_id,
            pod_base_url=request.pod_base_url,
            discovery_type=request.discovery_type,
            rest_version=request.rest_version,
            auth_type=request.auth_type,
            oracle_config_id=request.oracle_config_id,
            erp_system_id=request.erp_system_id,
            max_rps=request.throttle.max_requests_per_second,
            max_concurrent=request.throttle.max_concurrent_requests,
            timeout=request.throttle.timeout_seconds,
            initiated_by=request.initiated_by,
        )

        # Dispatch Celery task
        try:
            from src.workers.oracle_discovery_worker import execute_discovery_task
            execute_discovery_task.delay(
                run_id=str(run.id),
                username=request.username,
                password=request.password,
            )
        except Exception as e:
            # If Celery is unavailable, mark as failed but still return the run
            run.status_message = f"Celery dispatch failed: {e}"
            db.commit()

        return run
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start discovery: {str(e)}",
        )


# ──────────────────────────────────────────────────────────────
# 2. GET /runs — List runs
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs",
    response_model=DiscoveryRunListResponse,
    summary="List discovery runs",
)
def list_runs(
    project_id: Optional[UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_platform_db),
):
    items, total = OracleDiscoveryService.list_runs(
        db=db,
        project_id=project_id,
        status=status_filter,
        skip=skip,
        limit=limit,
    )
    return DiscoveryRunListResponse(items=items, total=total, skip=skip, limit=limit)


# ──────────────────────────────────────────────────────────────
# 3. GET /runs/{run_id} — Get run detail
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs/{run_id}",
    response_model=DiscoveryRunResponse,
    summary="Get discovery run detail",
)
def get_run(
    run_id: UUID,
    db: Session = Depends(get_platform_db),
):
    run = OracleDiscoveryService.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Discovery run {run_id} not found")
    return run


# ──────────────────────────────────────────────────────────────
# 4. POST /runs/{run_id}/cancel — Cancel
# ──────────────────────────────────────────────────────────────
@router.post(
    "/runs/{run_id}/cancel",
    response_model=DiscoveryRunResponse,
    summary="Cancel a running discovery",
)
def cancel_run(
    run_id: UUID,
    db: Session = Depends(get_platform_db),
):
    run = OracleDiscoveryService.cancel_discovery(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Discovery run {run_id} not found")
    return run


# ──────────────────────────────────────────────────────────────
# 5. GET /runs/{run_id}/results — Get results
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs/{run_id}/results",
    response_model=DiscoveryResultListResponse,
    summary="Get discovery results for a run",
)
def get_results(
    run_id: UUID,
    action: Optional[str] = Query(None, description="Filter by action: new, updated, unchanged, deprecated"),
    review_status: Optional[str] = Query(None, description="Filter by review: pending, approved, rejected, deferred"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_platform_db),
):
    items, total = OracleDiscoveryService.get_results(
        db=db,
        run_id=run_id,
        action=action,
        review_status=review_status,
        skip=skip,
        limit=limit,
    )
    return DiscoveryResultListResponse(items=items, total=total, skip=skip, limit=limit)


# ──────────────────────────────────────────────────────────────
# 5b. GET /runs/{run_id}/results/export — CSV export
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs/{run_id}/results/export",
    summary="Export discovery results as CSV",
)
def export_results(
    run_id: UUID,
    format: str = Query("csv", description="Export format (csv)"),
    db: Session = Depends(get_platform_db),
):
    """Download all discovery results for a run as a CSV file."""
    run = OracleDiscoveryService.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Discovery run {run_id} not found")

    csv_data = OracleDiscoveryService.export_results_csv(db, run_id)
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="discovery_{run_id}.csv"'},
    )


# ──────────────────────────────────────────────────────────────
# 6. GET /runs/{run_id}/results/summary — Summary
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs/{run_id}/results/summary",
    response_model=DiscoveryRunSummaryResponse,
    summary="Get discovery run summary statistics",
)
def get_summary(
    run_id: UUID,
    db: Session = Depends(get_platform_db),
):
    summary = OracleDiscoveryService.get_summary(db, run_id)
    if not summary:
        raise HTTPException(status_code=404, detail=f"Discovery run {run_id} not found")
    return summary


# ──────────────────────────────────────────────────────────────
# 7. PATCH /runs/{run_id}/results/{result_id} — Review single
# ──────────────────────────────────────────────────────────────
@router.patch(
    "/runs/{run_id}/results/{result_id}",
    response_model=DiscoveryResultResponse,
    summary="Review a single discovery result",
)
def review_result(
    run_id: UUID,
    result_id: UUID,
    request: ReviewResultRequest,
    db: Session = Depends(get_platform_db),
):
    result = OracleDiscoveryService.review_result(
        db=db,
        result_id=result_id,
        review_status=request.review_status,
        reviewed_by=request.reviewed_by,
        review_notes=request.review_notes,
        override_entity_code=request.override_entity_code,
        override_entity_name=request.override_entity_name,
        override_module_code=request.override_module_code,
    )
    if not result:
        raise HTTPException(status_code=404, detail=f"Result {result_id} not found")
    return result


# ──────────────────────────────────────────────────────────────
# 8. POST /runs/{run_id}/results/bulk-review — Bulk review
# ──────────────────────────────────────────────────────────────
@router.post(
    "/runs/{run_id}/results/bulk-review",
    summary="Bulk-review multiple discovery results",
)
def bulk_review(
    run_id: UUID,
    request: BulkReviewRequest,
    db: Session = Depends(get_platform_db),
):
    count = OracleDiscoveryService.bulk_review(
        db=db,
        result_ids=request.result_ids,
        review_status=request.review_status,
        reviewed_by=request.reviewed_by,
        review_notes=request.review_notes,
    )
    return {"updated": count, "run_id": str(run_id)}


# ──────────────────────────────────────────────────────────────
# 9. POST /runs/{run_id}/commit — Commit approved
# ──────────────────────────────────────────────────────────────
@router.post(
    "/runs/{run_id}/commit",
    response_model=CommitResponse,
    summary="Commit approved discovery results to the endpoint repository",
)
def commit_discovery(
    run_id: UUID,
    request: CommitDiscoveryRequest,
    db: Session = Depends(get_platform_db),
):
    try:
        result = OracleDiscoveryService.commit_discovery(
            db=db,
            run_id=run_id,
            commit_new=request.commit_new,
            commit_updated=request.commit_updated,
            committed_by=request.committed_by,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Commit failed: {str(e)}",
        )


# ──────────────────────────────────────────────────────────────
# 10. GET /runs/{run_id}/diff-report — Diff report
# ──────────────────────────────────────────────────────────────
@router.get(
    "/runs/{run_id}/diff-report",
    response_model=DiffDetailResponse,
    summary="Get the diff report for a discovery run",
)
def get_diff_report(
    run_id: UUID,
    db: Session = Depends(get_platform_db),
):
    report = OracleDiscoveryService.get_diff_report(db, run_id)
    if not report:
        raise HTTPException(status_code=404, detail=f"Discovery run {run_id} not found")
    return report


# ──────────────────────────────────────────────────────────────
# 11. POST /preview — Preview/dry-run
# ──────────────────────────────────────────────────────────────
@router.post(
    "/preview",
    response_model=DiscoveryPreviewResponse,
    summary="Preview what a discovery would find (dry-run, no DB writes)",
)
async def preview_discovery(
    request: DiscoveryPreviewRequest,
    db: Session = Depends(get_platform_db),
):
    """
    Dry-run discovery: connects to the Oracle pod and returns what would be found,
    without persisting anything to the database.
    """
    try:
        from services.oracle_rest_discoverer import OracleRESTDiscoverer

        discoverer = OracleRESTDiscoverer(
            pod_base_url=request.pod_base_url,
            rest_version=request.rest_version or "11.13.18.05",
            auth_type=request.auth_type,
            username=request.username,
            password=request.password,
            max_rps=request.throttle.max_requests_per_second,
            max_concurrent=request.throttle.max_concurrent_requests,
            timeout=request.throttle.timeout_seconds,
        )

        resources = await discoverer.discover_all()
        return DiscoveryPreviewResponse(
            resources_found=len(resources),
            resources=[
                {
                    "name": r.name,
                    "url": r.url,
                    "fields_count": len(r.fields),
                    "children_count": len(r.child_resources),
                    "error": r.error,
                }
                for r in resources
            ],
            errors=[r.error for r in resources if r.error],
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preview failed: {str(e)}",
        )
