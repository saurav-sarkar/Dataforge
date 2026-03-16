"""
Qualification & Profiling API Endpoints.

NO prefix here — router.py adds /qualification to avoid double-prefix bug.

Endpoints:
  POST   /qualify                         Trigger profiling+scoring
  POST   /qualify-batch                   Trigger for multiple files
  GET    /status/{task_id}                Poll Celery task status
  GET    /profile/{file_id}               Get profiling EDA results
  GET    /score/{file_id}                 Get qualification score
  GET    /scores                          List scores with filters
  GET    /rules                           List qualification rules
  GET    /rules/{rule_id}                 Get single rule
  POST   /rules                           Create rule
  PUT    /rules/{rule_id}                 Update rule
  DELETE /rules/{rule_id}                 Soft-delete (deactivate)
  POST   /rules/clone                     Clone rules between entities
  GET    /rules/validate-weights          Validate weights sum
  GET    /summary/{project_id}            Dashboard aggregates
"""
from uuid import UUID

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_client_data_session
from api.dependencies.auth import get_current_user
from schemas.qualification_schemas import (
    QualificationRuleCreate,
    QualificationRuleUpdate,
    QualificationRuleResponse,
    QualificationProfileResponse,
    QualificationScoreResponse,
    QualifyFileRequest,
    QualifyFileResponse,
    QualifyBatchRequest,
    QualifyBatchResponse,
    TaskStatusResponse,
    CloneRulesRequest,
    WeightValidationResponse,
    QualificationSummaryResponse,
    ScoreListResponse,
    SourceSchemaResponse,
    DecisionOverrideRequest,
)
from services.qualification_rule_service import QualificationRuleService
from src.models.qualification_models import QualificationProfile, QualificationScore
from src.models.file_model import FileCatalog

router = APIRouter(tags=["Qualification & Profiling"])


# ============================================================================
# Qualify (trigger profiling + scoring)
# ============================================================================

@router.post(
    "/qualify",
    response_model=QualifyFileResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger qualification for a single file",
)
async def qualify_file(
    req: QualifyFileRequest,
    db: Session = Depends(get_db),
):
    """Queue profiling + scoring for a file. Returns Celery task ID for polling."""
    # Verify file exists
    file_rec = db.query(FileCatalog).filter(
        FileCatalog.file_id == req.file_id
    ).first()
    if not file_rec:
        raise HTTPException(status_code=404, detail=f"File {req.file_id} not found")

    # Concurrency guard
    if file_rec.qualification_status == 'running':
        raise HTTPException(
            status_code=409,
            detail="Qualification already running for this file"
        )

    # Update status
    file_rec.qualification_status = 'running'
    db.commit()

    from src.workers.tasks.profiling.qualification_tasks import qualify_file_task
    task = qualify_file_task.delay(
        file_id=str(req.file_id),
        entity_type_id=str(req.entity_type_id) if req.entity_type_id else None,
        project_id=str(req.project_id) if req.project_id else None,
        load_method=req.load_method,
    )

    return QualifyFileResponse(
        task_id=task.id,
        file_id=req.file_id,
        status="QUEUED",
    )


@router.post(
    "/qualify-batch",
    response_model=QualifyBatchResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger qualification for multiple files",
)
async def qualify_batch(
    req: QualifyBatchRequest,
    db: Session = Depends(get_db),
):
    """Queue profiling + scoring for multiple files."""
    from src.workers.tasks.profiling.qualification_tasks import qualify_batch_task
    result = qualify_batch_task.delay(
        file_ids=[str(f) for f in req.file_ids],
        entity_type_id=str(req.entity_type_id) if req.entity_type_id else None,
        project_id=str(req.project_id) if req.project_id else None,
        load_method=req.load_method,
    )

    # Since batch task returns immediately with queued info, we return the batch task ID
    return QualifyBatchResponse(
        total=len(req.file_ids),
        queued=len(req.file_ids),
        failed=0,
        tasks=[{"batch_task_id": result.id, "status": "QUEUED"}],
    )


# ============================================================================
# Task Status Polling
# ============================================================================

@router.get(
    "/status/{task_id}",
    response_model=TaskStatusResponse,
    summary="Poll Celery task status",
)
async def get_task_status(task_id: str):
    """Check the progress of a qualification task."""
    result = AsyncResult(task_id)

    response = TaskStatusResponse(
        task_id=task_id,
        status=result.status,
    )

    if result.status == 'PROGRESS':
        meta = result.info or {}
        response.progress = meta.get('progress', 0)
        response.step = meta.get('step', '')
    elif result.status == 'SUCCESS':
        response.progress = 100
        response.result = result.result if isinstance(result.result, dict) else None
    elif result.status == 'FAILURE':
        response.error = str(result.result) if result.result else 'Unknown error'

    return response


# ============================================================================
# Profile & Score Retrieval
# ============================================================================

@router.get(
    "/profile/{file_id}",
    response_model=QualificationProfileResponse,
    summary="Get profiling EDA results for a file",
)
async def get_profile(file_id: str, db: Session = Depends(get_db)):
    profile = db.query(QualificationProfile).filter(
        QualificationProfile.file_id == file_id
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"No profile for file {file_id}")
    return QualificationProfileResponse.model_validate(profile)


@router.get(
    "/score/{file_id}",
    response_model=QualificationScoreResponse,
    summary="Get qualification score for a file",
)
async def get_score(file_id: str, db: Session = Depends(get_db)):
    score = db.query(QualificationScore).filter(
        QualificationScore.file_id == file_id
    ).first()
    if not score:
        raise HTTPException(status_code=404, detail=f"No score for file {file_id}")
    return QualificationScoreResponse.model_validate(score)


@router.get(
    "/scores",
    response_model=ScoreListResponse,
    summary="List qualification scores with filters",
)
async def list_scores(
    project_id: str = Query(None),
    decision: str = Query(None),
    entity_type_id: str = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(QualificationScore)

    if project_id:
        query = query.filter(QualificationScore.project_id == project_id)
    if decision:
        query = query.filter(QualificationScore.decision == decision)
    if entity_type_id:
        query = query.filter(QualificationScore.entity_type_id == entity_type_id)

    total = query.count()
    items = query.order_by(QualificationScore.scored_at.desc()).offset(skip).limit(limit).all()

    return ScoreListResponse(
        items=[QualificationScoreResponse.model_validate(s) for s in items],
        total=total,
        skip=skip,
        limit=limit,
    )


# ============================================================================
# Decision Override
# ============================================================================

@router.put(
    "/score/{file_id}/decision",
    response_model=QualificationScoreResponse,
    summary="Override qualification decision for a file",
)
async def override_decision(
    file_id: str,
    data: DecisionOverrideRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Apply a manual decision override. Preserves original auto-scored decision."""
    from services.qualification_scoring_service import QualificationScoringService
    svc = QualificationScoringService(db)
    user_id = getattr(current_user, 'id', None) or getattr(current_user, 'username', 'unknown')
    score = svc.override_decision(
        file_id=file_id,
        decision=data.decision,
        reason=data.reason,
        overridden_by=str(user_id),
    )
    return QualificationScoreResponse.model_validate(score)


# ============================================================================
# Rules CRUD
# ============================================================================

@router.get(
    "/rules",
    response_model=list[QualificationRuleResponse],
    summary="List qualification rules",
)
async def list_rules(
    entity_type_id: str = Query(None),
    load_method: str = Query(None),
    is_active: bool = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    svc = QualificationRuleService(db)
    rules = svc.list_rules(
        entity_type_id=entity_type_id,
        load_method=load_method,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    return [QualificationRuleResponse.model_validate(r) for r in rules]


@router.get(
    "/rules/validate-weights",
    response_model=WeightValidationResponse,
    summary="Validate weight sum for an entity's rules",
)
async def validate_weights(
    entity_type_id: str = Query(...),
    load_method: str = Query(None),
    db: Session = Depends(get_db),
):
    svc = QualificationRuleService(db)
    return svc.validate_weights(entity_type_id, load_method=load_method)


@router.get(
    "/rules/{rule_id}",
    response_model=QualificationRuleResponse,
    summary="Get a single qualification rule",
)
async def get_rule(rule_id: str, db: Session = Depends(get_db)):
    svc = QualificationRuleService(db)
    rule = svc.get_rule(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
    return QualificationRuleResponse.model_validate(rule)


@router.post(
    "/rules",
    response_model=QualificationRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a qualification rule",
)
async def create_rule(
    data: QualificationRuleCreate,
    db: Session = Depends(get_db),
):
    svc = QualificationRuleService(db)
    rule = svc.create_rule(data.model_dump())
    return QualificationRuleResponse.model_validate(rule)


@router.put(
    "/rules/{rule_id}",
    response_model=QualificationRuleResponse,
    summary="Update a qualification rule",
)
async def update_rule(
    rule_id: str,
    data: QualificationRuleUpdate,
    db: Session = Depends(get_db),
):
    svc = QualificationRuleService(db)
    rule = svc.update_rule(rule_id, data.model_dump(exclude_unset=True))
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
    return QualificationRuleResponse.model_validate(rule)


@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete (deactivate) a qualification rule",
)
async def delete_rule(rule_id: str, db: Session = Depends(get_db)):
    svc = QualificationRuleService(db)
    if not svc.delete_rule(rule_id):
        raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")


@router.post(
    "/rules/clone",
    response_model=list[QualificationRuleResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Clone rules from one entity to another",
)
async def clone_rules(
    data: CloneRulesRequest,
    db: Session = Depends(get_db),
):
    svc = QualificationRuleService(db)
    cloned = svc.clone_rules(
        data.source_entity_id, data.target_entity_id,
        target_load_method=data.target_load_method,
    )
    return [QualificationRuleResponse.model_validate(r) for r in cloned]


# ============================================================================
# Summary / Dashboard
# ============================================================================

@router.get(
    "/summary/{project_id}",
    response_model=QualificationSummaryResponse,
    summary="Dashboard aggregates for a project",
)
async def get_summary(project_id: str, db: Session = Depends(get_db)):
    # Total data files in project
    total_files = db.query(func.count(FileCatalog.file_id)).filter(
        FileCatalog.project_id == project_id,
        FileCatalog.is_deleted == False,
    ).scalar() or 0

    # Qualified files
    scores = db.query(QualificationScore).filter(
        QualificationScore.project_id == project_id
    ).all()

    qualified = len(scores)
    blocked = sum(1 for s in scores if s.decision == 'BLOCKED')
    ready_load = sum(1 for s in scores if s.decision == 'READY_FOR_LOAD')
    ready_fixes = sum(1 for s in scores if s.decision == 'READY_WITH_FIXES')

    readiness_values = [
        float(s.readiness_score) for s in scores if s.readiness_score is not None
    ]
    avg_readiness = (
        round(sum(readiness_values) / len(readiness_values), 2)
        if readiness_values else None
    )

    pending = total_files - qualified

    return QualificationSummaryResponse(
        project_id=project_id,
        total_files=total_files,
        qualified_files=qualified,
        avg_readiness=avg_readiness,
        blocked_count=blocked,
        ready_for_load_count=ready_load,
        ready_with_fixes_count=ready_fixes,
        pending_count=max(0, pending),
    )


# ============================================================================
# Source Schema (auto-published from profiling)
# ============================================================================

@router.get(
    "/source-schema/{file_id}",
    response_model=SourceSchemaResponse,
    summary="Get auto-discovered source schema for a file",
)
async def get_source_schema(
    file_id: str,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Returns the source table definition auto-created during profiling."""
    from src.models.table_registry_clientdata_models import SourceTableDefinition

    source_def = clientdata_db.query(SourceTableDefinition).filter(
        SourceTableDefinition.file_catalog_id == file_id
    ).first()
    if not source_def:
        raise HTTPException(status_code=404, detail=f"No source schema for file {file_id}")
    return SourceSchemaResponse.model_validate(source_def)
