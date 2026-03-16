"""
DFSecure — Segregation of Duties Endpoints
SoD rules CRUD, seed, conflict detection, violation management.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.auth import get_current_user_id
from src.schemas.sod import (
    SoDRuleResponse,
    SoDRuleListResponse,
    SoDRuleCreateRequest,
    SoDRuleUpdateRequest,
    SoDViolationResponse,
    SoDViolationListResponse,
    SoDCheckResponse,
    SoDSeedResponse,
    SoDSimulateRequest,
    SoDSimulateResponse,
)
from src.services.sod_service import SoDService
from src.services.audit_service import AuditService

router = APIRouter(prefix="/sod", tags=["sod"])


def _get_ip(request: Request) -> str:
    return request.headers.get("X-Forwarded-For", request.client.host if request.client else "unknown").split(",")[0].strip()


# ── Rules ─────────────────────────────────────────

@router.get("/rules", response_model=SoDRuleListResponse)
def list_rules(
    category: str | None = None,
    severity: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    items, total = svc.list_rules(category=category, severity=severity, is_active=is_active, skip=skip, limit=limit)
    return SoDRuleListResponse(
        items=[SoDRuleResponse.model_validate(r) for r in items],
        total=total,
    )


@router.post("/rules", response_model=SoDRuleResponse, status_code=201)
def create_rule(
    data: SoDRuleCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    rule = svc.create_rule(data.model_dump())

    AuditService(db).log(
        user_id=user_id,
        action="CREATE_SOD_RULE",
        resource_type="sod_rules",
        resource_id=str(rule.id),
        detail={"name": rule.name, "role_a": rule.role_code_a, "role_b": rule.role_code_b},
        ip_address=_get_ip(request),
    )

    return SoDRuleResponse.model_validate(rule)


@router.patch("/rules/{rule_id}", response_model=SoDRuleResponse)
def update_rule(
    rule_id: str,
    data: SoDRuleUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    rule = svc.update_rule(rule_id, updates)

    AuditService(db).log(
        user_id=user_id,
        action="UPDATE_SOD_RULE",
        resource_type="sod_rules",
        resource_id=rule_id,
        detail=updates,
        ip_address=_get_ip(request),
    )

    return SoDRuleResponse.model_validate(rule)


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(
    rule_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    rule = svc.get_rule(rule_id)
    name = rule.name
    svc.delete_rule(rule_id)

    AuditService(db).log(
        user_id=user_id,
        action="DELETE_SOD_RULE",
        resource_type="sod_rules",
        resource_id=rule_id,
        detail={"name": name},
        ip_address=_get_ip(request),
    )


@router.post("/rules/seed", response_model=SoDSeedResponse)
def seed_rules(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Seed SoD rules from built-in data."""
    svc = SoDService(db)
    stats = svc.seed()

    AuditService(db).log(
        user_id=user_id,
        action="SEED_SOD_RULES",
        resource_type="sod_rules",
        detail=stats,
        ip_address=_get_ip(request),
    )

    return SoDSeedResponse(**stats)


# ── Simulation / What-If (v2 Phase 2) ────────────

@router.post("/simulate", response_model=SoDSimulateResponse)
def simulate_sod(
    data: SoDSimulateRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Simulate assigning proposed roles to a user. Returns all SoD conflicts
    that would exist (both pre-existing and newly introduced).
    Read-only — nothing is persisted.
    """
    svc = SoDService(db)
    result = svc.simulate(
        fusion_user_id=data.fusion_user_id,
        proposed_role_codes=data.proposed_role_codes,
        connection_id=data.connection_id,
    )
    return SoDSimulateResponse(**result)


# ── Pre-Check (v2) ────────────────────────────────

@router.get("/pre-check/{fusion_user_id}")
def pre_check_sod(
    fusion_user_id: str,
    role_code: str,
    connection_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Pre-check if assigning a role would create SoD conflicts."""
    svc = SoDService(db)
    conflicts = svc.pre_check(fusion_user_id, role_code, connection_id)
    return {
        "fusion_user_id": fusion_user_id,
        "role_code": role_code,
        "conflicts": conflicts,
        "would_violate": len(conflicts) > 0,
    }


# ── Check ─────────────────────────────────────────

@router.get("/check/{fusion_user_id}", response_model=SoDCheckResponse)
def check_user(
    fusion_user_id: str,
    connection_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Check a user's roles against SoD rules."""
    svc = SoDService(db)
    violations = svc.check_user_conflicts(fusion_user_id, connection_id)
    return SoDCheckResponse(
        fusion_user_id=fusion_user_id,
        violations=violations,
        total=len(violations),
    )


# ── Violations ────────────────────────────────────

@router.get("/violations", response_model=SoDViolationListResponse)
def list_violations(
    scan_id: str | None = None,
    fusion_user_id: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    items, total = svc.list_violations(
        scan_id=scan_id, fusion_user_id=fusion_user_id,
        severity=severity, status=status, skip=skip, limit=limit,
    )
    return SoDViolationListResponse(
        items=[SoDViolationResponse.model_validate(v) for v in items],
        total=total,
    )


@router.post("/violations/{violation_id}/acknowledge", response_model=SoDViolationResponse)
def acknowledge_violation(
    violation_id: str,
    notes: str | None = None,
    request: Request = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    v = svc.acknowledge_violation(violation_id, user_id, notes)

    AuditService(db).log(
        user_id=user_id,
        action="ACKNOWLEDGE_SOD_VIOLATION",
        resource_type="sod_violations",
        resource_id=violation_id,
        detail={"notes": notes},
        ip_address=_get_ip(request) if request else "unknown",
    )

    return SoDViolationResponse.model_validate(v)


@router.post("/violations/{violation_id}/mitigate", response_model=SoDViolationResponse)
def mitigate_violation(
    violation_id: str,
    notes: str,
    request: Request = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    svc = SoDService(db)
    v = svc.mitigate_violation(violation_id, user_id, notes)

    AuditService(db).log(
        user_id=user_id,
        action="MITIGATE_SOD_VIOLATION",
        resource_type="sod_violations",
        resource_id=violation_id,
        detail={"notes": notes},
        ip_address=_get_ip(request) if request else "unknown",
    )

    return SoDViolationResponse.model_validate(v)
