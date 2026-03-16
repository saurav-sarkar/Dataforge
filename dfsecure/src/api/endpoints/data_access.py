"""
DFSecure — Data Access Endpoints
Assign/remove data security roles (BU, Ledger, Org).
All mutating operations go through Railguard.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.services.data_access_service import DataAccessService
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService
from src.schemas.data_access import (
    DataAccessAssignRequest,
    DataAccessRemoveRequest,
    DataAccessAssignmentResponse,
    DataAccessAssignmentListResponse,
    SecurityContextResponse,
    DataAccessProvisionRequest,
)

router = APIRouter(prefix="/data-access", tags=["data-access"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=DataAccessAssignmentListResponse)
def list_assignments(
    connection_id: str | None = None,
    fusion_user_id: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = DataAccessService(db)
    items, total = svc.list_assignments(
        connection_id=connection_id, fusion_user_id=fusion_user_id, skip=skip, limit=limit,
    )
    return DataAccessAssignmentListResponse(
        items=[DataAccessAssignmentResponse.model_validate(a) for a in items],
        total=total,
    )


@router.post("")
def assign_data_access(
    data: DataAccessAssignRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = DataAccessService(db)
    result = svc.request_assign(
        connection_id=data.connection_id,
        fusion_user_id=data.fusion_user_id,
        security_context=data.security_context,
        security_value=data.security_value,
        user_id=user_id,
        role_id=data.role_id,
        security_value_id=data.security_value_id,
        justification=data.justification,
    )
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="DATA_ACCESS_REQUESTED",
        resource_type="data_access", resource_id=result.get("assignment_id"),
        connection_id=data.connection_id,
        detail={"context": data.security_context, "value": data.security_value, "railguard_action": result["status"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.delete("/{assignment_id}")
def remove_data_access(
    assignment_id: str,
    data: DataAccessRemoveRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = DataAccessService(db)
    result = svc.request_remove(assignment_id, user_id, data.justification)
    if result["status"] == "ERROR":
        raise HTTPException(status_code=404, detail=result["message"])
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="DATA_ACCESS_REMOVAL_REQUESTED",
        resource_type="data_access", resource_id=assignment_id,
        detail={"railguard_action": result["status"]},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result


@router.get("/contexts/{context_type}", response_model=SecurityContextResponse)
async def fetch_contexts(
    context_type: str,
    connection_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    conn_svc = ConnectionService(db)
    conn = conn_svc.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    client = conn_svc.build_http_client(conn)
    svc = DataAccessService(db)
    items = await svc.fetch_contexts(client, context_type.upper())
    return SecurityContextResponse(context_type=context_type.upper(), items=items, total=len(items))


@router.post("/provision-for-entity")
def provision_for_entity(
    data: DataAccessProvisionRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = DataAccessService(db)
    result = svc.request_assign(
        connection_id=data.connection_id,
        fusion_user_id=data.fusion_user_id,
        security_context=data.security_context,
        security_value=data.security_value,
        user_id=user_id,
        justification=data.justification,
    )
    if result["status"] == "BLOCKED":
        raise HTTPException(status_code=403, detail=result["message"])
    AuditService(db).log(
        user_id=user_id, action="DATA_ACCESS_PROVISION_REQUESTED",
        resource_type="data_access", connection_id=data.connection_id,
        detail={"entity_code": data.entity_code, "context": data.security_context, "value": data.security_value},
        ip_address=_get_ip(request),
    )
    db.commit()
    return result
