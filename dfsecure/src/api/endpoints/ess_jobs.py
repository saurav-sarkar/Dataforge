"""
DFSecure — ESS Job Endpoints
Submit and monitor Oracle Fusion ESS security sync jobs.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.ess_job_service import ESSJobService
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService
from src.schemas.ess_job import (
    ESSJobSubmitRequest,
    ESSJobResponse,
    ESSJobListResponse,
    ESSJobTemplatesResponse,
    ESSJobTemplateResponse,
)

router = APIRouter(prefix="/ess-jobs", tags=["ess-jobs"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("/templates", response_model=ESSJobTemplatesResponse)
def list_templates(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ESSJobService(db)
    items = svc.get_templates()
    return ESSJobTemplatesResponse(items=[ESSJobTemplateResponse(**t) for t in items])


@router.get("", response_model=ESSJobListResponse)
def list_jobs(
    connection_id: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ESSJobService(db)
    items, total = svc.list_jobs(connection_id=connection_id, status=status, skip=skip, limit=limit)
    return ESSJobListResponse(
        items=[ESSJobResponse.model_validate(j) for j in items],
        total=total,
    )


@router.post("")
def submit_job(
    data: ESSJobSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ESSJobService(db)
    result = svc.request_submit(
        connection_id=data.connection_id,
        job_type=data.job_type,
        user_id=user_id,
        parameters=data.parameters,
    )
    if result["status"] == "ERROR":
        raise HTTPException(status_code=400, detail=result["message"])
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="ESS_JOB_SUBMITTED",
        resource_type="ess_job", resource_id=result.get("job_id"),
        connection_id=data.connection_id,
        detail={"job_type": data.job_type, "railguard_action": result["status"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.get("/{job_id}", response_model=ESSJobResponse)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ESSJobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="ESS job not found")
    return ESSJobResponse.model_validate(job)


@router.post("/{job_id}/refresh", response_model=ESSJobResponse)
async def refresh_job(
    job_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ESSJobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="ESS job not found")
    if not job.ess_request_id:
        raise HTTPException(status_code=400, detail="Job has no ESS request ID to poll")

    conn_svc = ConnectionService(db)
    conn = conn_svc.get(job.connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    client = conn_svc.build_http_client(conn)
    await svc.poll_status(client, job)
    db.commit()
    return ESSJobResponse.model_validate(job)
