"""
DFMiner — Table Access Rule endpoints.
CRUD for allow/block lists + SQL validation.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.schemas.table_access_rule import (
    TableAccessRuleCreate,
    TableAccessRuleUpdate,
    TableAccessRuleResponse,
    TableAccessRuleListResponse,
    TableAccessValidationResult,
)
from src.services.table_access_service import TableAccessService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/admin/table-access", tags=["admin"])

# Placeholder user extraction — matches existing DFMiner pattern
def _get_user_id(request: Request) -> str:
    return request.headers.get("x-user-id", "system")


@router.get("", response_model=TableAccessRuleListResponse)
def list_rules(
    connection_id: str | None = Query(None),
    list_type: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    svc = TableAccessService(db)
    return svc.list(connection_id=connection_id, list_type=list_type, skip=skip, limit=limit)


@router.post("", response_model=TableAccessRuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(
    data: TableAccessRuleCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = TableAccessService(db)
    rule = svc.create(data, user_id)
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="table_access.create",
        resource_type="table_access_rule",
        resource_id=rule.id,
        details={"table_pattern": data.table_pattern, "list_type": data.list_type},
        request=request,
    )
    db.commit()

    return TableAccessRuleResponse.model_validate(rule)


@router.put("/{rule_id}", response_model=TableAccessRuleResponse)
def update_rule(
    rule_id: str,
    data: TableAccessRuleUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = TableAccessService(db)
    rule = svc.update(rule_id, data, user_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="table_access.update",
        resource_type="table_access_rule",
        resource_id=rule_id,
        details=data.model_dump(exclude_unset=True),
        request=request,
    )
    db.commit()

    return TableAccessRuleResponse.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = TableAccessService(db)
    if not svc.delete(rule_id):
        raise HTTPException(status_code=404, detail="Rule not found")
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="table_access.delete",
        resource_type="table_access_rule",
        resource_id=rule_id,
        request=request,
    )
    db.commit()


class _ValidateRequest:
    """Query params for validation endpoint."""
    def __init__(
        self,
        connection_id: str = Query(...),
        sql: str = Query(...),
    ):
        self.connection_id = connection_id
        self.sql = sql


@router.get("/validate", response_model=TableAccessValidationResult)
def validate_sql(
    params: _ValidateRequest = Depends(),
    db: Session = Depends(get_db),
):
    """Dry-run: check if SQL would be allowed for a connection."""
    svc = TableAccessService(db)
    return svc.validate_sql(params.connection_id, params.sql)
