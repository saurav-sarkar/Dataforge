"""
DFSecure — Connection Endpoints
CRUD + test for Oracle Fusion connections.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.connection import (
    ConnectionCreate,
    ConnectionUpdate,
    ConnectionFromDFMiner,
    ConnectionResponse,
    ConnectionTestResponse,
    ConnectionListResponse,
)
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/connections", tags=["connections"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


@router.get("", response_model=ConnectionListResponse)
def list_connections(
    project_id: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    items, total = svc.list(user_id=user_id, project_id=project_id, skip=skip, limit=limit)
    return ConnectionListResponse(
        items=[ConnectionResponse(**svc.to_response(c)) for c in items],
        total=total,
    )


@router.post("", response_model=ConnectionResponse, status_code=status.HTTP_201_CREATED)
def create_connection(
    data: ConnectionCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.create(data, user_id)
    AuditService(db).log(
        user_id=user_id,
        action="CREATE_CONNECTION",
        resource_type="connection",
        resource_id=conn.id,
        detail={"name": conn.name, "pod_url": conn.pod_url},
        ip_address=_get_ip(request),
    )
    return ConnectionResponse(**svc.to_response(conn))


@router.post("/from-dfminer", response_model=ConnectionResponse, status_code=status.HTTP_201_CREATED)
def create_from_dfminer(
    data: ConnectionFromDFMiner,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    try:
        conn = svc.create_from_dfminer(
            dfminer_connection_id=data.dfminer_connection_id,
            user_id=user_id,
            name_override=data.name,
            environment=data.environment,
            project_id=data.project_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    AuditService(db).log(
        user_id=user_id,
        action="CREATE_CONNECTION_FROM_DFMINER",
        resource_type="connection",
        resource_id=conn.id,
        detail={"dfminer_connection_id": data.dfminer_connection_id},
        ip_address=_get_ip(request),
    )
    return ConnectionResponse(**svc.to_response(conn))


@router.get("/{connection_id}", response_model=ConnectionResponse)
def get_connection(
    connection_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    return ConnectionResponse(**svc.to_response(conn))


@router.patch("/{connection_id}", response_model=ConnectionResponse)
def update_connection(
    connection_id: str,
    data: ConnectionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    conn = svc.update(connection_id, data, user_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    AuditService(db).log(
        user_id=user_id,
        action="UPDATE_CONNECTION",
        resource_type="connection",
        resource_id=connection_id,
        detail=data.model_dump(exclude_unset=True, exclude={"password", "oauth_client_secret"}),
        ip_address=_get_ip(request),
    )
    return ConnectionResponse(**svc.to_response(conn))


@router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_connection(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    if not svc.delete(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")

    AuditService(db).log(
        user_id=user_id,
        action="DELETE_CONNECTION",
        resource_type="connection",
        resource_id=connection_id,
        ip_address=_get_ip(request),
    )


@router.post("/{connection_id}/test", response_model=ConnectionTestResponse)
async def test_connection(
    connection_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = ConnectionService(db)
    result = await svc.test_connection(connection_id)

    AuditService(db).log(
        user_id=user_id,
        action="TEST_CONNECTION",
        resource_type="connection",
        resource_id=connection_id,
        detail={"success": result["success"], "message": result["message"]},
        ip_address=_get_ip(request),
    )
    return ConnectionTestResponse(**result)
