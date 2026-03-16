"""
DFMiner — Data Masking Rule endpoints.
CRUD for column-level data masking rules.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.schemas.data_masking_rule import (
    DataMaskingRuleCreate,
    DataMaskingRuleUpdate,
    DataMaskingRuleResponse,
    DataMaskingRuleListResponse,
)
from src.services.data_masking_service import DataMaskingService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/admin/data-masking", tags=["admin"])


def _get_user_id(request: Request) -> str:
    return request.headers.get("x-user-id", "system")


@router.get("", response_model=DataMaskingRuleListResponse)
def list_rules(
    connection_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    svc = DataMaskingService(db)
    return svc.list(connection_id=connection_id, skip=skip, limit=limit)


@router.post("", response_model=DataMaskingRuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(
    data: DataMaskingRuleCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = DataMaskingService(db)
    rule = svc.create(data, user_id)
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="data_masking.create",
        resource_type="data_masking_rule",
        resource_id=rule.id,
        details={
            "table_pattern": data.table_pattern,
            "column_pattern": data.column_pattern,
            "masking_type": data.masking_type,
        },
        request=request,
    )
    db.commit()

    return DataMaskingRuleResponse.model_validate(rule)


@router.put("/{rule_id}", response_model=DataMaskingRuleResponse)
def update_rule(
    rule_id: str,
    data: DataMaskingRuleUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = DataMaskingService(db)
    rule = svc.update(rule_id, data, user_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="data_masking.update",
        resource_type="data_masking_rule",
        resource_id=rule_id,
        details=data.model_dump(exclude_unset=True),
        request=request,
    )
    db.commit()

    return DataMaskingRuleResponse.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = _get_user_id(request)
    svc = DataMaskingService(db)
    if not svc.delete(rule_id):
        raise HTTPException(status_code=404, detail="Rule not found")
    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="data_masking.delete",
        resource_type="data_masking_rule",
        resource_id=rule_id,
        request=request,
    )
    db.commit()
