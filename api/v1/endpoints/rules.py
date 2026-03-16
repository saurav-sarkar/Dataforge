"""
Rule Endpoints
RESTful API endpoints for rule management with advanced filtering and bulk operations.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required, get_pagination, PaginationParams
from schemas.rules_engine_schemas import (
    RuleCreate,
    RuleUpdate,
    RuleResponse,
    BulkImportRequest,
    BulkImportResult
)
from services.rule_service import RuleService
from services.rule_handlers import HANDLER_REGISTRY

router = APIRouter()


@router.post(
    "/",
    response_model=RuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new rule",
    description="Create a new transformation, validation, or enrichment rule"
)
async def create_rule(
    rule: RuleCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Create a new rule.
    
    - **rule_code**: Unique rule code (e.g., ADDR-001, VAL-002)
    - **rule_type**: Type (REGEX, VALIDATION, FUNCTION, SQL, PYTHON, LOOKUP, API, COMPOSITE)
    - **rule_definition**: Type-specific configuration (JSON)
    - **category_id**: Category assignment
    - **scope_id**: Scope assignment
    - **priority**: Execution priority (lower = higher priority)
    - **execution_order**: Order within priority group
    """
    service = RuleService(db)
    db_rule = service.create_rule(rule)
    
    return RuleResponse.model_validate(db_rule)


@router.get(
    "/",
    summary="List all rules",
    description="Get a list of all rules with advanced filtering"
)
async def list_rules(
    pagination: PaginationParams = Depends(get_pagination),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status (ACTIVE, INACTIVE, DRAFT)"),
    rule_type: Optional[str] = Query(None, description="Filter by rule type"),
    category_id: Optional[str] = Query(None, description="Filter by category ID"),
    scope_id: Optional[str] = Query(None, description="Filter by scope ID"),
    erp_system: Optional[str] = Query(None, description="Filter by ERP system applicability"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    search: Optional[str] = Query(None, description="Search in code, name, description"),
    pipeline_stage: Optional[str] = Query(None, description="Filter by pipeline stage (CLEANSING, TRANSFORMATION)"),
    project_id: Optional[str] = Query(None, description="Filter to rules assigned to this project"),
    db: Session = Depends(get_db)
):
    """
    List all rules with comprehensive filtering. Returns paginated response.
    """
    service = RuleService(db)
    rules, total = service.list_rules(
        skip=pagination.skip,
        limit=pagination.limit,
        status=status_filter,
        rule_type=rule_type,
        category_id=category_id,
        scope_id=scope_id,
        erp_system=erp_system,
        entity_type=entity_type,
        tags=[tag] if tag else None,
        search=search,
        pipeline_stage=pipeline_stage,
        project_id=project_id,
    )

    return {
        "items": [RuleResponse.model_validate(rule) for rule in rules],
        "total": total,
        "skip": pagination.skip,
        "limit": pagination.limit,
    }


@router.get(
    "/handler-coverage",
    summary="Get handler implementation coverage",
    description="Returns implemented vs pending handler counts by module and rule type"
)
async def get_handler_coverage(
    db: Session = Depends(get_db)
):
    """
    Get handler implementation coverage across all rules.

    Returns:
    - Total rules, implemented count, pending count
    - Per-module breakdown (CUSTOMER, SUPPLIER, EMPLOYEE, etc.)
    - List of registered handler types
    - List of unhandled rule types with affected rule codes
    """
    service = RuleService(db)
    all_rules_result = service.list_rules(skip=0, limit=1000)

    registered_types = set(HANDLER_REGISTRY.keys())
    implemented = []
    pending = []
    module_stats: dict = {}
    unhandled_types: dict = {}

    # list_rules returns (list, total_count) tuple
    if isinstance(all_rules_result, tuple):
        rules_list = all_rules_result[0]
    elif isinstance(all_rules_result, list):
        rules_list = all_rules_result
    else:
        rules_list = []

    for rule in rules_list:
        rule_def = rule.rule_definition or {} if hasattr(rule, 'rule_definition') else {}
        rule_type = rule_def.get("type", "") if isinstance(rule_def, dict) else ""
        rule_code = rule.rule_code if hasattr(rule, 'rule_code') else ""

        # Determine module from applicable_entity_types or rule_code prefix
        entity_types = []
        if hasattr(rule, 'applicable_entity_types') and rule.applicable_entity_types:
            entity_types = rule.applicable_entity_types if isinstance(rule.applicable_entity_types, list) else []
        module = entity_types[0] if entity_types else _infer_module(rule_code)

        is_implemented = rule_type in registered_types

        if module not in module_stats:
            module_stats[module] = {"implemented": 0, "pending": 0, "total": 0}
        module_stats[module]["total"] += 1

        if is_implemented:
            implemented.append(rule_code)
            module_stats[module]["implemented"] += 1
        else:
            pending.append(rule_code)
            module_stats[module]["pending"] += 1
            if rule_type:
                unhandled_types.setdefault(rule_type, []).append(rule_code)

    return {
        "total_rules": len(rules_list),
        "implemented_count": len(implemented),
        "pending_count": len(pending),
        "coverage_pct": round(len(implemented) / max(len(rules_list), 1) * 100, 1),
        "registered_handler_types": sorted(registered_types),
        "handler_type_count": len(registered_types),
        "by_module": module_stats,
        "unhandled_types": {k: v for k, v in sorted(unhandled_types.items())},
        "implemented_rules": sorted(implemented),
        "pending_rules": sorted(pending),
    }


@router.get(
    "/statistics/overview",
    summary="Get rules statistics",
    description="Get overall statistics about rules"
)
async def get_rules_statistics(
    db: Session = Depends(get_db)
):
    """
    Get overall rules statistics.

    Returns counts by:
    - Status (ACTIVE, INACTIVE, DRAFT)
    - Type (REGEX, VALIDATION, FUNCTION, etc.)
    - Category
    - Scope
    """
    service = RuleService(db)
    stats = service.get_rule_statistics()

    return stats


@router.get(
    "/{rule_id}",
    response_model=RuleResponse,
    summary="Get rule by ID",
    description="Get detailed information about a specific rule"
)
async def get_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Get a rule by ID.
    """
    service = RuleService(db)
    rule = service.get_rule(rule_id)

    if not rule:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with ID '{rule_id}' not found"
        )

    return RuleResponse.model_validate(rule)


@router.get(
    "/by-code/{rule_code}",
    response_model=RuleResponse,
    summary="Get rule by code",
    description="Get rule by unique rule code"
)
async def get_rule_by_code(
    rule_code: str = Path(..., description="Rule code"),
    db: Session = Depends(get_db)
):
    """
    Get a rule by its unique code.
    """
    service = RuleService(db)
    rule = service.get_rule_by_code(rule_code)
    
    if not rule:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with code '{rule_code}' not found"
        )
    
    return RuleResponse.model_validate(rule)


@router.put(
    "/{rule_id}",
    response_model=RuleResponse,
    summary="Update rule",
    description="Update an existing rule"
)
async def update_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    rule_update: RuleUpdate = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Update an existing rule.
    
    Only provided fields will be updated. Omitted fields remain unchanged.
    """
    service = RuleService(db)
    db_rule = service.update_rule(rule_id, rule_update)
    
    if not db_rule:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with ID '{rule_id}' not found"
        )
    
    return RuleResponse.model_validate(db_rule)


@router.delete(
    "/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete rule",
    description="Delete a rule (soft delete by default)"
)
async def delete_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    hard_delete: bool = Query(False, description="Permanently delete vs soft delete"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Delete a rule.
    
    By default, performs a soft delete (sets status to INACTIVE).
    Use hard_delete=true for permanent deletion.
    
    ⚠️ **Warning**: Hard delete will permanently remove the rule.
    This action cannot be undone.
    """
    service = RuleService(db)
    success = service.delete_rule(rule_id, hard_delete=hard_delete)
    
    if not success:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with ID '{rule_id}' not found"
        )
    
    return None


@router.post(
    "/{rule_id}/activate",
    response_model=RuleResponse,
    summary="Activate rule",
    description="Activate a rule (set status to ACTIVE)"
)
async def activate_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Activate a rule.
    """
    service = RuleService(db)
    rule = service.activate_rule(rule_id)
    
    if not rule:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with ID '{rule_id}' not found"
        )
    
    return RuleResponse.model_validate(rule)


@router.post(
    "/{rule_id}/deactivate",
    response_model=RuleResponse,
    summary="Deactivate rule",
    description="Deactivate a rule (set status to INACTIVE)"
)
async def deactivate_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Deactivate a rule.
    """
    service = RuleService(db)
    rule = service.deactivate_rule(rule_id)
    
    if not rule:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule with ID '{rule_id}' not found"
        )
    
    return RuleResponse.model_validate(rule)


@router.post(
    "/{rule_id}/clone",
    response_model=RuleResponse,
    summary="Clone rule",
    description="Clone an existing rule with a new code"
)
async def clone_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    new_rule_code: str = Query(..., description="Code for the cloned rule"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Clone an existing rule.
    
    Creates a copy of the rule with a new rule code.
    """
    service = RuleService(db)
    
    try:
        cloned_rule = service.clone_rule(rule_id, new_rule_code)
        
        if not cloned_rule:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule with ID '{rule_id}' not found"
            )
        
        return RuleResponse.model_validate(cloned_rule)
        
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post(
    "/bulk-import",
    response_model=BulkImportResult,
    summary="Bulk import rules",
    description="Import multiple rules at once"
)
async def bulk_import_rules(
    import_request: BulkImportRequest,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Bulk import multiple rules.
    
    - Validates all rules before importing
    - Returns success/failure counts and details
    - Supports skip_duplicates option
    """
    service = RuleService(db)
    
    result = service.bulk_import_rules(
        import_request.rules,
        imported_by=current_user,
        skip_duplicates=import_request.skip_duplicates
    )
    
    return result


@router.post(
    "/bulk-delete",
    summary="Bulk delete rules",
    description="Delete multiple rules at once"
)
async def bulk_delete_rules(
    rule_ids: list[str] = Query(..., description="List of rule IDs to delete"),
    hard_delete: bool = Query(False, description="Permanently delete vs soft delete"),
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Bulk delete multiple rules.
    
    Returns count of deleted rules.
    """
    service = RuleService(db)
    
    count = service.bulk_delete_rules(rule_ids, hard_delete=hard_delete)
    
    return {
        "deleted_count": count,
        "rule_ids": rule_ids
    }


@router.get(
    "/category/{category_id}/rules",
    response_model=list[RuleResponse],
    summary="Get rules by category",
    description="Get all rules in a specific category"
)
async def get_rules_by_category(
    category_id: str = Path(..., description="Category ID (UUID)"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """
    Get all rules in a specific category.
    """
    service = RuleService(db)
    rules = service.get_rules_by_category(category_id, status=status_filter)
    
    return [RuleResponse.model_validate(rule) for rule in rules]


@router.get(
    "/scope/{scope_id}/rules",
    response_model=list[RuleResponse],
    summary="Get rules by scope",
    description="Get all rules in a specific scope"
)
async def get_rules_by_scope(
    scope_id: str = Path(..., description="Scope ID (UUID)"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """
    Get all rules in a specific scope.
    """
    service = RuleService(db)
    rules = service.get_rules_by_scope(scope_id, status=status_filter)
    
    return [RuleResponse.model_validate(rule) for rule in rules]


def _infer_module(rule_code: str) -> str:
    """Infer module from rule code prefix."""
    code = rule_code.upper()
    if code.startswith("CUST"):
        return "CUSTOMER"
    elif code.startswith("SUPP"):
        return "SUPPLIER"
    elif code.startswith("EMP"):
        return "EMPLOYEE"
    elif code.startswith("CONT"):
        return "CONTACT"
    elif code.startswith("ADDR") or code.startswith("SITE"):
        return "ADDRESS"
    elif code.startswith("DC_"):
        return "DATA_CLEANING"
    elif code.startswith("ITEM"):
        return "ITEM"
    elif code.startswith("OPP"):
        return "OPPORTUNITY"
    elif code.startswith("PROJ"):
        return "PROJECT"
    elif code.startswith("AR"):
        return "AR_INVOICE"
    elif code.startswith("ASSET"):
        return "ASSET"
    elif code.startswith("SO"):
        return "SALES_ORDER"
    elif code.startswith("PO"):
        return "PURCHASE_ORDER"
    elif code.startswith("AP"):
        return "AP_INVOICE"
    elif code.startswith("INV"):
        return "INVENTORY"
    elif code.startswith("CASH"):
        return "CASH_BANK"
    elif code.startswith("GL"):
        return "GL_COA"
    else:
        return "OTHER"
