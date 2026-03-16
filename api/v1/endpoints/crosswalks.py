"""
Crosswalk Mapping API Endpoints.

Phase 4 of Reference Data Framework:
CRUD + approval workflow for source-to-Fusion target code mappings.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import structlog

from api.dependencies.auth import get_current_user
from schemas.ref_crosswalk_schemas import (
    CrosswalkRuleApprove,
    CrosswalkRuleBulkApprove,
    CrosswalkRuleBulkCreate,
    CrosswalkRuleCreate,
    CrosswalkRuleListResponse,
    CrosswalkRuleResponse,
    CrosswalkRuleUpdate,
    CrosswalkSetCreate,
    CrosswalkSetListResponse,
    CrosswalkSetResponse,
    CrosswalkSetStats,
    CrosswalkSetUpdate,
)
from services.crosswalk_service import CrosswalkService
from src.core.database import get_db

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/crosswalks", tags=["Crosswalk Mapping"])


# ========================================================================
# CrosswalkSet endpoints
# ========================================================================


@router.get(
    "/sets",
    response_model=CrosswalkSetListResponse,
    summary="List crosswalk sets for a project",
)
def list_sets(
    project_id: str = Query(..., description="DASM project UUID"),
    status_filter: str | None = Query(None, alias="status", description="ACTIVE or ARCHIVED"),
    object_name: str | None = Query(None, description="Filter by object name"),
    source_system: str | None = Query(None, description="Filter by source system"),
    search: str | None = Query(None, description="Search key, name, description"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    items, total = service.list_sets(
        project_id=project_id,
        status=status_filter,
        object_name=object_name,
        source_system=source_system,
        search=search,
        skip=skip,
        limit=limit,
    )
    return CrosswalkSetListResponse(
        items=[CrosswalkSetResponse(**item) for item in items],
        total=total,
    )


@router.get(
    "/sets/{set_id}",
    response_model=CrosswalkSetResponse,
    summary="Get a crosswalk set by ID",
)
def get_set(
    set_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    cw_set = service.get_set(set_id)
    if not cw_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Crosswalk set not found: {set_id}",
        )
    stats = service.get_set_stats(set_id)
    return CrosswalkSetResponse(
        **{c.key: getattr(cw_set, c.key) for c in cw_set.__table__.columns},
        rule_count=stats["total_rules"],
        approved_count=stats["approved_count"],
        pending_count=stats["pending_count"],
        unmapped_count=stats["unmapped_count"],
    )


@router.post(
    "/sets",
    response_model=CrosswalkSetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new crosswalk set",
)
def create_set(
    body: CrosswalkSetCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        cw_set = service.create_set(body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    return CrosswalkSetResponse(
        **{c.key: getattr(cw_set, c.key) for c in cw_set.__table__.columns},
        rule_count=0,
        approved_count=0,
        pending_count=0,
        unmapped_count=0,
    )


@router.patch(
    "/sets/{set_id}",
    response_model=CrosswalkSetResponse,
    summary="Update a crosswalk set",
)
def update_set(
    set_id: str,
    body: CrosswalkSetUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        cw_set = service.update_set(set_id, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    stats = service.get_set_stats(set_id)
    return CrosswalkSetResponse(
        **{c.key: getattr(cw_set, c.key) for c in cw_set.__table__.columns},
        rule_count=stats["total_rules"],
        approved_count=stats["approved_count"],
        pending_count=stats["pending_count"],
        unmapped_count=stats["unmapped_count"],
    )


@router.delete(
    "/sets/{set_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a crosswalk set and all its rules",
)
def delete_set(
    set_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        service.delete_set(set_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/sets/{set_id}/stats",
    response_model=CrosswalkSetStats,
    summary="Get statistics for a crosswalk set",
)
def get_set_stats(
    set_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        stats = service.get_set_stats(set_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return CrosswalkSetStats(**stats)


# ========================================================================
# CrosswalkRule endpoints
# ========================================================================


@router.get(
    "/sets/{set_id}/rules",
    response_model=CrosswalkRuleListResponse,
    summary="List rules in a crosswalk set",
)
def list_rules(
    set_id: str,
    approval_status: str | None = Query(None, description="PENDING, APPROVED, REJECTED"),
    suggested_by: str | None = Query(None, description="USER, AI, RULE"),
    unmapped_only: bool = Query(False, description="Only show unmapped rules"),
    search: str | None = Query(None, description="Search source/target codes"),
    active_only: bool = Query(True),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    rules, total = service.list_rules(
        crosswalk_set_id=set_id,
        approval_status=approval_status,
        suggested_by=suggested_by,
        unmapped_only=unmapped_only,
        search=search,
        active_only=active_only,
        skip=skip,
        limit=limit,
    )
    return CrosswalkRuleListResponse(
        items=[CrosswalkRuleResponse.model_validate(r) for r in rules],
        total=total,
        crosswalk_set_id=set_id,
    )


@router.get(
    "/rules/{rule_id}",
    response_model=CrosswalkRuleResponse,
    summary="Get a single crosswalk rule",
)
def get_rule(
    rule_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    rule = service.get_rule(rule_id)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Crosswalk rule not found: {rule_id}",
        )
    return CrosswalkRuleResponse.model_validate(rule)


@router.post(
    "/sets/{set_id}/rules",
    response_model=CrosswalkRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a crosswalk rule",
)
def create_rule(
    set_id: str,
    body: CrosswalkRuleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        rule = service.create_rule(set_id, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return CrosswalkRuleResponse.model_validate(rule)


@router.post(
    "/sets/{set_id}/rules/bulk",
    summary="Bulk create crosswalk rules",
)
def bulk_create_rules(
    set_id: str,
    body: CrosswalkRuleBulkCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        created, skipped = service.bulk_create_rules(
            set_id, [r.model_dump(exclude_unset=True) for r in body.rules]
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {"created": created, "skipped": skipped, "total_submitted": len(body.rules)}


@router.patch(
    "/rules/{rule_id}",
    response_model=CrosswalkRuleResponse,
    summary="Update a crosswalk rule",
)
def update_rule(
    rule_id: str,
    body: CrosswalkRuleUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        rule = service.update_rule(rule_id, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return CrosswalkRuleResponse.model_validate(rule)


@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a crosswalk rule",
)
def delete_rule(
    rule_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    try:
        service.delete_rule(rule_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ========================================================================
# Approval workflow endpoints
# ========================================================================


@router.post(
    "/rules/{rule_id}/approve",
    response_model=CrosswalkRuleResponse,
    summary="Approve or reject a crosswalk rule",
)
def approve_rule(
    rule_id: str,
    body: CrosswalkRuleApprove,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    user_id = getattr(current_user, "id", None) or "system"
    try:
        rule = service.approve_rule(
            rule_id=rule_id,
            approval_status=body.approval_status,
            user_id=user_id,
            rejection_reason=body.rejection_reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return CrosswalkRuleResponse.model_validate(rule)


@router.post(
    "/rules/bulk-approve",
    summary="Bulk approve or reject crosswalk rules",
)
def bulk_approve_rules(
    body: CrosswalkRuleBulkApprove,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    user_id = getattr(current_user, "id", None) or "system"
    try:
        count = service.bulk_approve_rules(
            rule_ids=body.rule_ids,
            approval_status=body.approval_status,
            user_id=user_id,
            rejection_reason=body.rejection_reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return {"updated": count, "approval_status": body.approval_status}


# ========================================================================
# Lookup endpoints (for pipeline integration)
# ========================================================================


@router.get(
    "/lookup",
    summary="Look up target code for a source code",
)
def lookup_target(
    project_id: str = Query(..., description="DASM project UUID"),
    crosswalk_key: str = Query(..., description="Crosswalk set key"),
    source_code: str = Query(..., description="Source system value"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = CrosswalkService(db)
    target = service.lookup_target_by_key(project_id, crosswalk_key, source_code)
    return {
        "project_id": project_id,
        "crosswalk_key": crosswalk_key,
        "source_code": source_code,
        "target_code": target,
        "mapped": target is not None,
    }
