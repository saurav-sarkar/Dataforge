"""
Project-Rule Association API Endpoints
FastAPI router for managing project-rule relationships
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rule_scope_model import RuleScope
from services.project_rule_service import ProjectRuleService
from services.project_service import ProjectService
from services.rule_service import RuleService
from schemas.project_rule_schemas import (
    ProjectRuleCreate,
    ProjectRuleUpdate,
    ProjectRuleResponse,
    ProjectRuleListResponse,
    BulkProjectRuleCreate,
    BulkProjectRuleResponse,
    ProjectRulesSummary,
    RuleProjectsSummary,
)


router = APIRouter(prefix="/project-rules", tags=["Project Rules"])


def _enrich_response(pr, db) -> ProjectRuleResponse:
    """Build ProjectRuleResponse with rule details from the joined relationship."""
    rule = getattr(pr, 'rule', None) or db.query(Rule).filter(Rule.id == pr.rule_id).first()
    category_name = None
    scope_name = None
    if rule:
        if rule.category_id:
            cat = db.query(RuleCategory).filter(RuleCategory.id == rule.category_id).first()
            category_name = cat.category_name if cat else None
        if rule.scope_id:
            scope = db.query(RuleScope).filter(RuleScope.id == rule.scope_id).first()
            scope_name = scope.scope_name if scope else None
    resp = ProjectRuleResponse.model_validate(pr)
    if rule:
        resp.rule_name = rule.rule_name
        resp.rule_description = rule.description
        resp.rule_category = category_name
        resp.rule_code = rule.rule_code
        resp.rule_scope = scope_name
    return resp


# ============================================================================
# POST /api/v1/project-rules - Associate Rule to Project
# ============================================================================

@router.post(
    "",
    response_model=ProjectRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Associate a rule to a project",
    description="Create an association between a project and a rule"
)
async def create_project_rule(
    association_data: ProjectRuleCreate,
    db: Session = Depends(get_db)
) -> ProjectRuleResponse:
    """
    Associate a rule to a project with specific configuration.
    
    **Process:**
    1. Validates project exists and is active
    2. Validates rule exists and is active
    3. Checks for duplicate associations
    4. Creates association with configuration
    5. Sets execution order
    
    **Configuration Options:**
    - execution_order: Order in which rule executes
    - is_mandatory: Whether rule must pass
    - configuration: Project-specific rule parameters
    """
    try:
        # Initialize services
        rule_service = RuleService(db)
        project_rule_service = ProjectRuleService(db)

        # Validate project exists and is active
        project = ProjectService.get_project(db, association_data.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {association_data.project_id} not found"
            )
        
        if project.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Project '{project.project_name}' is not active"
            )
        
        # Validate rule exists and is active
        rule = rule_service.get_rule(association_data.rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule {association_data.rule_id} not found"
            )
        
        if not rule.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rule '{rule.rule_name}' is not active"
            )
        
        # Check for existing association
        existing = project_rule_service.get_association(
            project_id=association_data.project_id,
            rule_id=association_data.rule_id
        )
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Rule '{rule.rule_name}' is already associated with project '{project.project_name}'"
            )
        
        # Create association
        association = project_rule_service.create_association(
            project_id=association_data.project_id,
            rule_id=association_data.rule_id,
            execution_order=association_data.execution_order,
            is_mandatory=association_data.is_mandatory,
            configuration=association_data.configuration
        )
        
        return ProjectRuleResponse.model_validate(association)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create association: {str(e)}"
        )


# ============================================================================
# GET /api/v1/project-rules/project/{project_id} - Get Project Rules
# ============================================================================

@router.get(
    "/project/{project_id}",
    response_model=ProjectRuleListResponse,
    summary="Get rules for a project",
    description="Get all rule associations for a specific project"
)
async def get_project_rules(
    project_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    is_mandatory: Optional[bool] = Query(None, description="Filter by mandatory flag"),
    category: Optional[str] = Query(None, description="Filter by rule category"),
    db: Session = Depends(get_db)
) -> ProjectRuleListResponse:
    """
    Get all rules associated with a project.
    
    **Returns:**
    - Rule associations ordered by execution_order
    - Rule metadata and configuration
    - Association status and settings
    
    **Use Cases:**
    - Display project rules in UI
    - Generate execution plan
    - Validate project readiness
    - Audit rule coverage
    """
    try:
        # Verify project exists
        project = ProjectService.get_project(db, project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        project_rule_service = ProjectRuleService(db)

        # Get all associations for project (service returns full list)
        all_associations = project_rule_service.get_project_rules(
            project_id=project_id,
            is_enabled=is_active,
        )

        # Apply pagination
        total = len(all_associations)
        associations = all_associations[skip:skip + limit]
        pages = (total + limit - 1) // limit if limit > 0 else 0
        page = (skip // limit) + 1 if limit > 0 else 1

        return ProjectRuleListResponse(
            items=[_enrich_response(a, db) for a in associations],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get project rules: {str(e)}"
        )


# ============================================================================
# GET /api/v1/project-rules/rule/{rule_id} - Get Rule's Projects
# ============================================================================

@router.get(
    "/rule/{rule_id}",
    response_model=ProjectRuleListResponse,
    summary="Get projects for a rule",
    description="Get all project associations for a specific rule"
)
async def get_rule_projects(
    rule_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db)
) -> ProjectRuleListResponse:
    """
    Get all projects that use this rule.
    
    **Returns:**
    - Project associations using this rule
    - Project-specific configurations
    - Usage statistics
    
    **Use Cases:**
    - Assess rule impact
    - Plan rule changes
    - Identify rule dependencies
    - Track rule adoption
    """
    try:
        # Verify rule exists
        rule_service = RuleService(db)
        rule = rule_service.get_rule(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule {rule_id} not found"
            )
        
        project_rule_service = ProjectRuleService(db)
        
        # Build filters
        filters = {}
        if is_active is not None:
            filters['is_active'] = is_active
        
        # Get associations
        associations = project_rule_service.get_rule_projects(
            rule_id=rule_id,
            skip=skip,
            limit=limit,
            filters=filters
        )
        
        # Get total count
        total = project_rule_service.count_rule_projects(
            rule_id=rule_id,
            filters=filters
        )
        
        pages = (total + limit - 1) // limit
        page = (skip // limit) + 1
        
        return ProjectRuleListResponse(
            items=[ProjectRuleResponse.model_validate(a) for a in associations],
            total=total,
            page=page,
            page_size=limit,
            pages=pages
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rule projects: {str(e)}"
        )


# ============================================================================
# PUT /api/v1/project-rules/{id} - Update Association
# ============================================================================

@router.put(
    "/{association_id}",
    response_model=ProjectRuleResponse,
    summary="Update project-rule association",
    description="Update an existing project-rule association"
)
async def update_project_rule(
    association_id: UUID,
    update_data: ProjectRuleUpdate,
    db: Session = Depends(get_db)
) -> ProjectRuleResponse:
    """
    Update a project-rule association.
    
    **Updatable Fields:**
    - execution_order: Change rule execution sequence
    - is_mandatory: Change mandatory requirement
    - is_active: Activate/deactivate association
    - configuration: Update project-specific settings
    
    **Use Cases:**
    - Reorder rule execution
    - Change rule criticality
    - Update rule parameters
    - Temporarily disable rules
    """
    try:
        project_rule_service = ProjectRuleService(db)
        
        # Verify association exists
        association = project_rule_service.get_association_by_id(association_id)
        if not association:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Association {association_id} not found"
            )
        
        # Update association
        updated = project_rule_service.update_association(
            association_id=association_id,
            execution_order=update_data.execution_order,
            is_mandatory=update_data.is_mandatory,
            is_active=update_data.is_active,
            configuration=update_data.configuration
        )
        
        return ProjectRuleResponse.model_validate(updated)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update association: {str(e)}"
        )


# ============================================================================
# DELETE /api/v1/project-rules/{id} - Remove Association
# ============================================================================

@router.delete(
    "/{association_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove project-rule association",
    description="Remove a rule association from a project"
)
async def delete_project_rule(
    association_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """
    Remove a project-rule association.
    
    **Important:**
    - Does not delete the rule itself
    - Only removes the association
    - Cannot be undone (soft delete)
    - May affect project validation workflows
    
    **Use Cases:**
    - Remove obsolete rules
    - Clean up rule configurations
    - Restructure rule execution
    """
    try:
        project_rule_service = ProjectRuleService(db)
        
        # Verify association exists
        association = project_rule_service.get_association_by_id(association_id)
        if not association:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Association {association_id} not found"
            )
        
        # Delete association
        success = project_rule_service.delete_association(association_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete association"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete association: {str(e)}"
        )


# ============================================================================
# POST /api/v1/project-rules/bulk - Bulk Associate Rules
# ============================================================================

@router.post(
    "/bulk",
    response_model=BulkProjectRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Bulk associate rules to project",
    description="Associate multiple rules to a project in one operation"
)
async def bulk_create_project_rules(
    bulk_data: BulkProjectRuleCreate,
    db: Session = Depends(get_db)
) -> BulkProjectRuleResponse:
    """
    Associate multiple rules to a project at once.
    
    **Features:**
    - Sequential execution order assignment
    - Automatic order numbering
    - Skip existing associations
    - Validate all rules before creation
    - Atomic operation (all or nothing)
    
    **Use Cases:**
    - Initialize project with standard ruleset
    - Add rule category to project
    - Bulk import rule configuration
    - Clone rule setup from template
    """
    try:
        # Validate project
        project = ProjectService.get_project(db, bulk_data.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {bulk_data.project_id} not found"
            )
        
        if project.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Project '{project.project_name}' is not active"
            )
        
        # Validate all rules
        rule_service = RuleService(db)
        invalid_rules = []
        
        for rule_id in bulk_data.rule_ids:
            rule = rule_service.get_rule(rule_id)
            if not rule:
                invalid_rules.append({
                    'rule_id': str(rule_id),
                    'reason': 'Rule not found'
                })
            elif not rule.is_active:
                invalid_rules.append({
                    'rule_id': str(rule_id),
                    'reason': f"Rule '{rule.rule_name}' is not active"
                })
        
        if invalid_rules:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid rules found: {invalid_rules}"
            )
        
        # Create bulk associations
        project_rule_service = ProjectRuleService(db)

        created = project_rule_service.bulk_add_rules_to_project(
            project_id=bulk_data.project_id,
            rule_ids=bulk_data.rule_ids,
            is_enabled=True,
            created_by=bulk_data.added_by
        )

        created_rule_ids = {c.rule_id for c in created}

        return BulkProjectRuleResponse(
            project_id=bulk_data.project_id,
            total_rules=len(bulk_data.rule_ids),
            associations_created=len(created),
            associations=[ProjectRuleResponse.model_validate(a) for a in created],
            skipped=[{'rule_id': str(r), 'reason': 'Already associated'}
                     for r in bulk_data.rule_ids
                     if r not in created_rule_ids]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create bulk associations: {str(e)}"
        )


# ============================================================================
# GET /api/v1/project-rules/project/{project_id}/summary - Get Project Summary
# ============================================================================

@router.get(
    "/project/{project_id}/summary",
    response_model=ProjectRulesSummary,
    summary="Get project rules summary",
    description="Get statistical summary of project rule associations"
)
async def get_project_rules_summary(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectRulesSummary:
    """
    Get summary statistics for project rules.
    
    **Metrics:**
    - Total rules count
    - Active vs inactive
    - Mandatory vs optional
    - Rules by category
    - Execution order coverage
    
    **Use Cases:**
    - Dashboard displays
    - Project health checks
    - Rule coverage analysis
    - Compliance reporting
    """
    try:
        # Verify project exists
        project = ProjectService.get_project(db, project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        project_rule_service = ProjectRuleService(db)
        
        summary = project_rule_service.get_project_summary(project_id)
        
        return ProjectRulesSummary(
            project_id=project_id,
            project_name=project.project_name,
            **summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get project summary: {str(e)}"
        )


# ============================================================================
# GET /api/v1/project-rules/rule/{rule_id}/summary - Get Rule Summary
# ============================================================================

@router.get(
    "/rule/{rule_id}/summary",
    response_model=RuleProjectsSummary,
    summary="Get rule projects summary",
    description="Get statistical summary of rule's project associations"
)
async def get_rule_projects_summary(
    rule_id: UUID,
    db: Session = Depends(get_db)
) -> RuleProjectsSummary:
    """
    Get summary statistics for a rule's project usage.
    
    **Metrics:**
    - Total projects using rule
    - Active associations
    - Mandatory requirements
    - Project names list
    
    **Use Cases:**
    - Rule impact analysis
    - Change planning
    - Adoption tracking
    - Dependency mapping
    """
    try:
        # Verify rule exists
        rule_service = RuleService(db)
        rule = rule_service.get_rule(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule {rule_id} not found"
            )
        
        project_rule_service = ProjectRuleService(db)
        
        summary = project_rule_service.get_rule_summary(rule_id)
        
        return RuleProjectsSummary(
            rule_id=rule_id,
            rule_name=rule.rule_name,
            **summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get rule summary: {str(e)}"
        )
