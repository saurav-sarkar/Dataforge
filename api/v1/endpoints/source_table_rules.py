"""
Source Table Rule Execution API Endpoints.

NO prefix here — router.py adds /source-table-rules.

Endpoints:
  POST   /execute                                Trigger rule execution (returns task_id + run_id)
  POST   /retry/{run_id}                         Retry a failed/partial execution run
  GET    /status/{task_id}                       Poll Celery task progress
  GET    /runs/{source_table_id}                 Get execution runs for a source table
  GET    /runs/{run_id}/detail                   Get full run detail with per-rule breakdowns
  GET    /runs/{run_id}/column-summary           Column-level pass/fail aggregation
  GET    /runs/{run_id}/column/{field}/rules     Per-rule breakdown for one column
  GET    /executions/{source_table_id}           Get execution history for a source table
  GET    /executions/{execution_id}/details      Paginated detail records for one execution
  GET    /queue-status                           Current queue status (active/max/queued)
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.dependencies import get_db
from schemas.source_table_rule_schemas import (
    SourceTableRuleExecutionRequest,
    SourceTableRuleExecutionResponse,
    SourceTableRuleExecutionStatus,
    SourceTableExecutionHistoryResponse,
    ExecutionDetailResponse,
    QueueStatusResponse,
    RunListResponse,
    RunDetailResponse,
    ColumnSummaryResponse,
    ColumnRuleSummary,
    ColumnRuleDetailResponse,
    ColumnRuleItem,
)

router = APIRouter(tags=["Source Table Rule Execution"])


# ============================================================================
# Trigger Execution (user-initiated)
# ============================================================================

@router.post(
    "/execute",
    response_model=SourceTableRuleExecutionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Execute rules on a source table (async via Celery)",
)
async def execute_rules_on_source_table(
    req: SourceTableRuleExecutionRequest,
    db: Session = Depends(get_db),
):
    """
    User-triggered rule execution. Queues a Celery task to run
    applicable data cleaning rules against source table rows.

    Returns task_id + run_id. The run_id can be used for retry if execution fails.

    - If rule_codes is provided, only those specific rules are executed.
    - If rule_codes is None, all applicable ACTIVE rules for the entity type
      are executed in logical groups (Play All).
    """
    from src.models.rules_engine_models import RuleExecutionRun
    from services.system_settings_service import get_setting_value
    from src.workers.tasks.rule_execution.rule_execution_tasks import (
        execute_rules_on_source_table_task,
    )

    # Check if same source table already has a RUNNING run
    already_running = db.execute(
        text("""
            SELECT COUNT(*) FROM rule_execution_runs
            WHERE source_table_id = :st_id
              AND status = 'RUNNING'
        """),
        {'st_id': str(req.source_table_id)},
    ).scalar() or 0

    if already_running > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Source table {req.source_table_id} already has rules executing. "
                f"Wait for the current execution to complete before starting another."
            ),
        )

    # Queue info for response
    max_str = get_setting_value(db, 'workers', 'MAX_CONCURRENT_RULE_EXECUTIONS', default='2')
    max_concurrent = int(max_str) if max_str.isdigit() else 2
    active_count = db.execute(
        text("SELECT COUNT(*) FROM rule_execution_runs WHERE status = 'RUNNING'")
    ).scalar() or 0

    task = execute_rules_on_source_table_task.delay(
        source_table_id=str(req.source_table_id),
        project_id=str(req.project_id),
        entity_type=req.entity_type,
        rule_codes=req.rule_codes,
        executed_by=req.executed_by or 'admin',
        execution_mode=req.execution_mode or 'QUALIFICATION',
        target_table_name=req.target_table_name,
        pipeline_stage=req.pipeline_stage,
    )

    is_queued = active_count >= max_concurrent

    return SourceTableRuleExecutionResponse(
        task_id=task.id,
        status="QUEUED" if is_queued else "ACCEPTED",
        source_table_id=str(req.source_table_id),
        project_id=str(req.project_id),
        entity_type=req.entity_type,
        rule_codes=req.rule_codes,
        active_executions=active_count,
        max_concurrent=max_concurrent,
        queue_position=max(active_count - max_concurrent + 1, 0) if is_queued else 0,
    )


# ============================================================================
# Retry Failed/Partial Execution
# ============================================================================

@router.post(
    "/retry/{run_id}",
    response_model=SourceTableRuleExecutionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry a failed or partial execution run",
)
async def retry_execution_run(
    run_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Retry a FAILED or PARTIAL execution run.

    Resumes from the first incomplete group — completed groups are skipped,
    partial detail records are cleaned up automatically.
    The original run parameters (source_table_id, project_id, entity_type,
    rule_codes) are re-used from the run record.
    """
    from src.models.rules_engine_models import RuleExecutionRun
    from services.system_settings_service import get_setting_value
    from src.workers.tasks.rule_execution.rule_execution_tasks import (
        execute_rules_on_source_table_task,
    )

    run = db.query(RuleExecutionRun).filter(RuleExecutionRun.id == run_id).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution run {run_id} not found",
        )

    if run.status not in ('FAILED', 'PARTIAL'):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Run {run_id} has status '{run.status}'. "
                f"Only FAILED or PARTIAL runs can be retried."
            ),
        )

    # Check same source table not already running again
    other_running = db.execute(
        text("""
            SELECT COUNT(*) FROM rule_execution_runs
            WHERE source_table_id = :st_id
              AND status = 'RUNNING'
              AND id != :run_id
        """),
        {'st_id': str(run.source_table_id), 'run_id': str(run_id)},
    ).scalar() or 0

    if other_running > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Source table {run.source_table_id} already has another execution running. "
                f"Wait for it to complete before retrying."
            ),
        )

    # Queue info
    max_str = get_setting_value(db, 'workers', 'MAX_CONCURRENT_RULE_EXECUTIONS', default='2')
    max_concurrent = int(max_str) if max_str.isdigit() else 2
    active_count = db.execute(
        text("SELECT COUNT(*) FROM rule_execution_runs WHERE status = 'RUNNING'")
    ).scalar() or 0

    # Queue with the SAME run_id so the executor resumes
    task = execute_rules_on_source_table_task.delay(
        source_table_id=str(run.source_table_id),
        project_id=str(run.project_id),
        entity_type=run.entity_type,
        rule_codes=run.rule_codes,
        executed_by=run.executed_by or 'admin',
        run_id=str(run_id),
    )

    is_queued = active_count >= max_concurrent

    return SourceTableRuleExecutionResponse(
        task_id=task.id,
        run_id=str(run_id),
        status="QUEUED" if is_queued else "RETRYING",
        source_table_id=str(run.source_table_id),
        project_id=str(run.project_id),
        entity_type=run.entity_type,
        rule_codes=run.rule_codes,
        active_executions=active_count,
        max_concurrent=max_concurrent,
        queue_position=max(active_count - max_concurrent + 1, 0) if is_queued else 0,
    )


# ============================================================================
# Poll Task Progress  (frontend polls every 1-2 seconds)
# ============================================================================

@router.get(
    "/status/{task_id}",
    response_model=SourceTableRuleExecutionStatus,
    summary="Get rule execution task progress",
)
async def get_execution_status(task_id: str):
    """
    Poll the Celery task for rich execution progress.

    Response includes:
      - progress (0-100 %)
      - records_processed / total_rows
      - elapsed_secs / estimated_remaining_secs
      - rows_per_sec
      - current_group / current_group_name
      - groups_completed / total_groups
      - step (human-readable label)
    """
    from src.workers.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)

    if result.state == 'PENDING':
        return SourceTableRuleExecutionStatus(
            task_id=task_id,
            state='PENDING',
        )

    if result.state == 'PROGRESS':
        m = result.info or {}
        return SourceTableRuleExecutionStatus(
            task_id=task_id,
            state='PROGRESS',
            progress=m.get('progress', 0),
            records_processed=m.get('records_processed', 0),
            total_rows=m.get('total_rows', 0),
            elapsed_secs=m.get('elapsed_secs', 0),
            estimated_remaining_secs=m.get('estimated_remaining_secs', 0),
            rows_per_sec=m.get('rows_per_sec', 0.0),
            current_group=m.get('current_group'),
            current_group_name=m.get('current_group_name'),
            groups_completed=m.get('groups_completed', 0),
            total_groups=m.get('total_groups', 0),
            total_rules=m.get('total_rules', 0),
            rules_in_current_group=m.get('rules_in_current_group', 0),
            step=m.get('step'),
        )

    if result.state == 'SUCCESS':
        return SourceTableRuleExecutionStatus(
            task_id=task_id,
            state='SUCCESS',
            progress=100,
            result=result.result,
        )

    if result.state == 'FAILURE':
        return SourceTableRuleExecutionStatus(
            task_id=task_id,
            state='FAILURE',
            error=str(result.result) if result.result else 'Unknown error',
        )

    # Any other Celery state
    return SourceTableRuleExecutionStatus(
        task_id=task_id,
        state=result.state,
    )


# ============================================================================
# Queue Status
# ============================================================================

@router.get(
    "/queue-status",
    response_model=QueueStatusResponse,
    summary="Get current rule execution queue status",
)
async def get_queue_status(db: Session = Depends(get_db)):
    """
    Returns how many rule execution tasks are currently running,
    the configured max concurrency, and how many are queued.
    """
    from services.system_settings_service import get_setting_value

    max_str = get_setting_value(db, 'workers', 'MAX_CONCURRENT_RULE_EXECUTIONS', default='2')
    max_concurrent = int(max_str) if max_str.isdigit() else 2

    active = db.execute(
        text("SELECT COUNT(*) FROM rule_execution_runs WHERE status = 'RUNNING'")
    ).scalar() or 0

    return QueueStatusResponse(
        active_executions=active,
        max_concurrent=max_concurrent,
        available_slots=max(max_concurrent - active, 0),
    )


# ============================================================================
# Execution Runs (run-level history)
# ============================================================================

@router.get(
    "/runs/{source_table_id}",
    response_model=RunListResponse,
    summary="Get execution runs for a source table",
)
async def get_execution_runs(
    source_table_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    Get all execution run records for a source table.
    Each run represents one user-triggered execution attempt (original or retry).
    """
    from src.models.rules_engine_models import RuleExecutionRun

    base = (
        db.query(RuleExecutionRun)
        .filter(RuleExecutionRun.source_table_id == source_table_id)
        .order_by(RuleExecutionRun.started_at.desc())
    )

    total = base.count()
    runs = base.offset(skip).limit(limit).all()

    return RunListResponse(
        source_table_id=str(source_table_id),
        runs=[r.to_dict() for r in runs],
        total=total,
    )


@router.get(
    "/runs/{run_id}/detail",
    response_model=RunDetailResponse,
    summary="Get full detail for one execution run",
)
async def get_run_detail(
    run_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Get a single execution run with its per-rule execution breakdowns.
    Includes rule_code and rule_name via JOIN.
    """
    from src.models.rules_engine_models import RuleExecutionRun, RuleExecution
    from src.models.rule_model import Rule

    run = db.query(RuleExecutionRun).filter(RuleExecutionRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    rows = (
        db.query(RuleExecution, Rule.rule_code, Rule.rule_name)
        .outerjoin(Rule, RuleExecution.rule_id == Rule.id)
        .filter(RuleExecution.run_id == run_id)
        .order_by(RuleExecution.group_code, RuleExecution.execution_timestamp)
        .all()
    )

    executions = []
    for ex, rule_code, rule_name in rows:
        executions.append({
            **ex.to_dict(),
            'rule_code': rule_code,
            'rule_name': rule_name,
        })

    return RunDetailResponse(
        run=run.to_dict(),
        executions=executions,
    )


# ============================================================================
# Column-level Summary (aggregated from rule_execution_details)
# ============================================================================

@router.get(
    "/runs/{run_id}/column-summary",
    response_model=ColumnSummaryResponse,
    summary="Get column-level pass/fail summary for a completed run",
)
async def get_column_summary(
    run_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Aggregates rule_execution_details grouped by field_name for a run.
    Returns per-column pass/fail counts, pass rate, and rules applied.
    """
    from sqlalchemy import func as sqlfunc

    from src.models.rules_engine_models import RuleExecution, RuleExecutionDetail

    rows = (
        db.query(
            RuleExecutionDetail.field_name,
            sqlfunc.count(RuleExecutionDetail.id).label('total_records'),
            sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, True)).label('failed_count'),
            sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, False)).label('passed_count'),
            sqlfunc.count(sqlfunc.distinct(RuleExecution.id)).label('rules_applied'),
        )
        .join(RuleExecution, RuleExecutionDetail.execution_id == RuleExecution.id)
        .filter(RuleExecution.run_id == run_id)
        .filter(RuleExecutionDetail.field_name.isnot(None))
        .group_by(RuleExecutionDetail.field_name)
        .all()
    )

    columns = []
    for row in rows:
        total = row.total_records or 0
        failed = row.failed_count or 0
        passed = row.passed_count or 0
        rules_applied = row.rules_applied or 0
        pass_rate = (passed / total * 100) if total > 0 else 0.0

        # Count rules that have at least one failure for this column
        rules_with_failures = (
            db.query(sqlfunc.count(sqlfunc.distinct(RuleExecution.id)))
            .join(RuleExecutionDetail, RuleExecutionDetail.execution_id == RuleExecution.id)
            .filter(RuleExecution.run_id == run_id)
            .filter(RuleExecutionDetail.field_name == row.field_name)
            .filter(RuleExecutionDetail.passed == False)
            .scalar()
        ) or 0

        columns.append(ColumnRuleSummary(
            field_name=row.field_name,
            total_records=total,
            failed_count=failed,
            passed_count=passed,
            pass_rate=round(pass_rate, 2),
            rules_applied=rules_applied,
            rules_with_failures=rules_with_failures,
        ))

    return ColumnSummaryResponse(
        run_id=str(run_id),
        columns=columns,
        total_columns_with_rules=len(columns),
    )


# ============================================================================
# Column Rule Detail (per-rule breakdown for one column)
# ============================================================================

@router.get(
    "/runs/{run_id}/column/{field_name}/rules",
    response_model=ColumnRuleDetailResponse,
    summary="Get per-rule breakdown for one column in a run",
)
async def get_column_rules(
    run_id: UUID,
    field_name: str,
    db: Session = Depends(get_db),
):
    """
    Returns per-rule detail for a specific column (field_name) in a run.
    Each rule that produced details for this column is listed with its
    pass/fail/modified counts and top failure records.
    """
    from sqlalchemy import func as sqlfunc

    from src.models.rules_engine_models import RuleExecution, RuleExecutionDetail
    from src.models.rule_model import Rule
    from src.models.rule_category_model import RuleCategory

    # Get all executions for this run that have details for this field
    exec_rows = (
        db.query(
            RuleExecution.id.label('execution_id'),
            Rule.rule_code,
            Rule.rule_name,
            Rule.description.label('rule_description'),
            RuleCategory.category_name,
            RuleExecution.records_processed,
            RuleExecution.records_passed,
            RuleExecution.records_failed,
            RuleExecution.records_modified,
            RuleExecution.execution_status,
            sqlfunc.count(RuleExecutionDetail.id).label('detail_count'),
            sqlfunc.count(sqlfunc.nullif(RuleExecutionDetail.passed, True)).label('field_failed'),
        )
        .join(Rule, RuleExecution.rule_id == Rule.id)
        .outerjoin(RuleCategory, Rule.category_id == RuleCategory.id)
        .join(
            RuleExecutionDetail,
            (RuleExecutionDetail.execution_id == RuleExecution.id)
            & (RuleExecutionDetail.field_name == field_name),
        )
        .filter(RuleExecution.run_id == run_id)
        .group_by(
            RuleExecution.id, Rule.rule_code, Rule.rule_name, Rule.description,
            RuleCategory.category_name, RuleExecution.records_processed,
            RuleExecution.records_passed, RuleExecution.records_failed,
            RuleExecution.records_modified, RuleExecution.execution_status,
        )
        .all()
    )

    rules = []
    for row in exec_rows:
        # Get top 10 failure details for this rule + field
        failures = (
            db.query(RuleExecutionDetail)
            .filter(
                RuleExecutionDetail.execution_id == row.execution_id,
                RuleExecutionDetail.field_name == field_name,
                RuleExecutionDetail.passed == False,
            )
            .order_by(RuleExecutionDetail.record_id)
            .limit(10)
            .all()
        )

        failure_details = [
            {
                'record_id': f.record_id,
                'value_before': f.value_before,
                'value_after': f.value_after,
                'validation_message': f.validation_message,
            }
            for f in failures
        ]

        rules.append(ColumnRuleItem(
            execution_id=str(row.execution_id),
            rule_code=row.rule_code,
            rule_name=row.rule_name,
            rule_description=row.rule_description or '',
            category_name=row.category_name or '',
            records_processed=row.records_processed or 0,
            records_passed=row.records_passed or 0,
            records_failed=row.field_failed or 0,
            records_modified=row.records_modified or 0,
            execution_status=row.execution_status or '',
            failure_details=failure_details,
        ))

    return ColumnRuleDetailResponse(
        run_id=str(run_id),
        field_name=field_name,
        rules=rules,
        total_rules=len(rules),
    )


# ============================================================================
# Execution History (uses JOIN — no N+1)
# ============================================================================

@router.get(
    "/executions/{source_table_id}",
    response_model=SourceTableExecutionHistoryResponse,
    summary="Get execution history for a source table",
)
async def get_execution_history(
    source_table_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Get all rule execution records for a specific source table.
    Uses a single JOIN to avoid N+1 queries at scale.
    """
    from src.models.rules_engine_models import RuleExecution
    from src.models.rule_model import Rule

    base = (
        db.query(RuleExecution, Rule.rule_code, Rule.rule_name)
        .outerjoin(Rule, RuleExecution.rule_id == Rule.id)
        .filter(RuleExecution.source_table_id == source_table_id)
        .order_by(RuleExecution.execution_timestamp.desc())
    )

    total = base.count()
    rows = base.offset(skip).limit(limit).all()

    items = []
    for ex, rule_code, rule_name in rows:
        items.append({
            **ex.to_dict(),
            'rule_code': rule_code,
            'rule_name': rule_name,
        })

    return SourceTableExecutionHistoryResponse(
        source_table_id=str(source_table_id),
        executions=items,
        total=total,
    )


# ============================================================================
# Execution Detail Records (paginated, for browsing failures/modifications)
# ============================================================================

@router.get(
    "/executions/{execution_id}/details",
    response_model=ExecutionDetailResponse,
    summary="Get paginated detail records for a single execution",
)
async def get_execution_details(
    execution_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    passed: bool = Query(None, description="Filter by passed status (true/false)"),
    db: Session = Depends(get_db),
):
    """
    Paginated detail records for one rule execution.
    Typically used to browse failed/modified rows.
    Optional filter: passed=false shows only failures.
    """
    from src.models.rules_engine_models import RuleExecutionDetail

    base = (
        db.query(RuleExecutionDetail)
        .filter(RuleExecutionDetail.execution_id == execution_id)
    )

    if passed is not None:
        base = base.filter(RuleExecutionDetail.passed == passed)

    total = base.count()
    details = base.order_by(RuleExecutionDetail.record_id).offset(skip).limit(limit).all()

    items = []
    for d in details:
        items.append({
            'id': str(d.id),
            'execution_id': str(d.execution_id),
            'record_id': d.record_id,
            'field_name': d.field_name,
            'value_before': d.value_before,
            'value_after': d.value_after,
            'passed': d.passed,
            'validation_message': d.validation_message,
            'confidence_score': d.confidence_score,
            'created_at': d.created_at.isoformat() if d.created_at else None,
        })

    return ExecutionDetailResponse(
        execution_id=str(execution_id),
        details=items,
        total=total,
    )


# ============================================================================
# Auto-Create Issues from Rule Execution Results
# ============================================================================

@router.post(
    "/runs/{run_id}/create-issues",
    summary="Auto-create governance issues from rule execution column failures",
    status_code=status.HTTP_201_CREATED,
)
async def create_issues_from_run(
    run_id: UUID,
    created_by: str = Query("SYSTEM", description="User who triggered issue creation"),
    db: Session = Depends(get_db),
):
    """
    Creates one governance Issue per failing column (pass_rate < 100%)
    from a completed RuleExecutionRun. Skips if issues already exist for this run.
    """
    from services.rule_issue_generation_service import RuleIssueGenerationService

    try:
        svc = RuleIssueGenerationService(db)
        result = svc.create_issues_from_run(run_id=run_id, created_by=created_by)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"create_issues_from_run failed: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
