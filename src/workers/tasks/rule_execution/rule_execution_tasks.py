"""
Rule Execution Celery Task — execute data cleaning rules on source tables asynchronously.

User-triggered: execution is only started when the user explicitly requests it
(individual rule or bulk). This task runs the SourceTableRuleExecutor against
the specified source table.

Fault tolerance:
  - Each group is checkpointed (committed) after completion
  - On failure: remaining RUNNING records are marked FAILED, run is PARTIAL/FAILED
  - On retry: pass the same run_id — completed groups are skipped, partial cleanup
    is automatic, execution resumes from the first incomplete group

Concurrency control:
  - MAX_CONCURRENT_RULE_EXECUTIONS system setting (default 2) limits parallel tasks
  - Same source table cannot be executed twice simultaneously (duplicate guard)
  - If at capacity, task self-retries with countdown (queued, not rejected)

Progress updates contain rich metadata that the frontend can poll:
  records_processed / total_rows, elapsed_secs / estimated_remaining_secs,
  rows_per_sec, current_group, groups_completed / total_groups, step label.
"""
import logging
from typing import Optional, List, Dict, Any

from celery import Task
from celery.utils.log import get_task_logger

from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)

# Retry settings for concurrency queue
CONCURRENCY_RETRY_COUNTDOWN = 30   # seconds between queue re-checks
MAX_CONCURRENCY_RETRIES = 60       # ~30 min of waiting in queue


class RuleExecutionTask(Task):
    """Base task with callback support for rule execution."""

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Rule execution task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Rule execution task {task_id} failed: {exc}")


class ConcurrencyLimitExceeded(Exception):
    """Raised when too many rule execution tasks are already running."""
    pass


class DuplicateExecutionError(Exception):
    """Raised when the same source table is already being executed."""
    pass


@celery_app.task(
    bind=True,
    base=RuleExecutionTask,
    name='rule_execution.execute_rules_on_source_table',
    max_retries=MAX_CONCURRENCY_RETRIES,
    default_retry_delay=CONCURRENCY_RETRY_COUNTDOWN,
)
def execute_rules_on_source_table_task(
    self,
    source_table_id: str,
    project_id: str,
    entity_type: str = 'CUSTOMER',
    rule_codes: Optional[List[str]] = None,
    executed_by: str = 'admin',
    run_id: Optional[str] = None,
    execution_mode: str = 'QUALIFICATION',
    target_table_name: Optional[str] = None,
    pipeline_stage: Optional[str] = None,
):
    """
    Async rule execution — called when user triggers execution or retry.

    Before starting, checks:
      1. Source table not already running (duplicate guard)
      2. Active execution count < MAX_CONCURRENT_RULE_EXECUTIONS

    If run_id is provided (retry scenario), the executor will resume
    from the first incomplete group, skipping already-completed groups.

    If at capacity, the task re-queues itself with a 30s countdown
    and reports QUEUED state so the frontend shows queue position.
    """
    logger.info(
        f"Starting rule execution task for source_table={source_table_id}, "
        f"entity_type={entity_type}, project={project_id}, run_id={run_id}"
    )

    try:
        from uuid import UUID
        from src.core.database import db_config
        from services.source_table_rule_executor import SourceTableRuleExecutor

        platform_db = next(db_config.get_platform_session())
        clientdata_db = next(db_config.get_client_data_session())

        try:
            # ── Concurrency gate ─────────────────────────────────
            # Skip duplicate check on retry (we're resuming, not starting new)
            _check_concurrency(platform_db, source_table_id, self, is_retry=bool(run_id))

            # Initial progress
            self.update_state(
                state='PROGRESS',
                meta=_build_meta(step='initializing'),
            )

            def on_progress(info: Dict[str, Any]):
                """Forward rich progress dict to Celery state."""
                self.update_state(state='PROGRESS', meta=_build_meta(**info))

            executor = SourceTableRuleExecutor(platform_db, clientdata_db)
            result = executor.execute_rules_on_source_table(
                source_table_id=UUID(source_table_id),
                project_id=UUID(project_id),
                run_id=UUID(run_id) if run_id else None,
                entity_type=entity_type,
                rule_codes=rule_codes,
                executed_by=executed_by,
                celery_task_id=self.request.id,
                progress_callback=on_progress,
                execution_mode=execution_mode,
                target_table_name=target_table_name,
                pipeline_stage=pipeline_stage,
            )

            # Notification on success
            if result.get('success'):
                try:
                    from services.notification_helpers import notify_task_completed
                    skipped = result.get('groups_skipped', 0)
                    suffix = f" ({skipped} groups resumed from checkpoint)" if skipped else ""
                    notify_task_completed(
                        platform_db,
                        task_type='rule_execution',
                        task_id=self.request.id,
                        result_summary=(
                            f"Rules executed on '{result.get('table_name', '')}': "
                            f"{result.get('rows_processed', 0)} rows, "
                            f"{result.get('rules_executed', 0)} rules in "
                            f"{result.get('groups_executed', 0)} groups{suffix}"
                        ),
                        user_id=executed_by,
                        project_id=project_id,
                    )
                except Exception as notify_err:
                    logger.warning(f"Notification failed: {notify_err}")

            logger.info(f"Rule execution task completed: {result.get('duration_ms', 0)}ms")
            return result

        finally:
            clientdata_db.close()
            platform_db.close()

    except ConcurrencyLimitExceeded:
        logger.info(
            f"Concurrency limit reached — re-queuing rule execution task "
            f"(attempt {self.request.retries + 1}/{MAX_CONCURRENCY_RETRIES})"
        )
        self.update_state(
            state='PROGRESS',
            meta=_build_meta(step='queued — waiting for available slot'),
        )
        raise self.retry(
            countdown=CONCURRENCY_RETRY_COUNTDOWN,
            max_retries=MAX_CONCURRENCY_RETRIES,
        )

    except DuplicateExecutionError as dup:
        logger.warning(f"Duplicate execution blocked: {dup}")
        return {
            'success': False,
            'error_message': str(dup),
            'source_table_id': source_table_id,
        }

    except Exception as e:
        logger.error(f"Error in rule execution task: {e}", exc_info=True)

        # Retry on transient errors only (not logic/type errors)
        is_transient = not isinstance(e, (ValueError, TypeError, KeyError))
        if is_transient and self.request.retries < 2:
            logger.info(f"Retrying rule execution task (attempt {self.request.retries + 1})")
            raise self.retry(exc=e, countdown=120, max_retries=2)

        raise


# ============================================================================
# Concurrency gate
# ============================================================================

def _check_concurrency(platform_db, source_table_id: str, task_self, is_retry: bool = False):
    """
    Check concurrency limits before starting execution.

    On retry (is_retry=True), skip the duplicate source table check
    since we're resuming an existing run, not starting a new one.
    """
    from sqlalchemy import text

    # 1. Duplicate guard — same source table already running?
    #    Skip on retry since the RUNNING records are from OUR previous attempt
    if not is_retry:
        dup_check = platform_db.execute(
            text("""
                SELECT COUNT(*) FROM rule_execution_runs
                WHERE source_table_id = :st_id
                  AND status = 'RUNNING'
            """),
            {'st_id': source_table_id},
        ).scalar()

        if dup_check and dup_check > 0:
            raise DuplicateExecutionError(
                f"Source table {source_table_id} already has rules executing. "
                f"Wait for the current execution to complete."
            )

    # 2. Global concurrency limit from system settings
    from services.system_settings_service import get_setting_value

    max_concurrent_str = get_setting_value(
        platform_db, 'workers', 'MAX_CONCURRENT_RULE_EXECUTIONS', default='2'
    )
    max_concurrent = int(max_concurrent_str) if max_concurrent_str.isdigit() else 2

    active_count = platform_db.execute(
        text("SELECT COUNT(*) FROM rule_execution_runs WHERE status = 'RUNNING'")
    ).scalar() or 0

    logger.info(f"Concurrency check: {active_count}/{max_concurrent} slots used")

    if active_count >= max_concurrent:
        raise ConcurrencyLimitExceeded(
            f"At capacity: {active_count}/{max_concurrent} rule executions running"
        )


# ============================================================================
# Meta builder
# ============================================================================

def _build_meta(
    *,
    step: str = '',
    progress: int = 0,
    records_processed: int = 0,
    total_rows: int = 0,
    elapsed_secs: int = 0,
    estimated_remaining_secs: int = 0,
    rows_per_sec: float = 0.0,
    current_group: Optional[str] = None,
    current_group_name: Optional[str] = None,
    groups_completed: int = 0,
    total_groups: int = 0,
    total_rules: int = 0,
    rules_in_current_group: int = 0,
    **_extra,
) -> Dict[str, Any]:
    """
    Normalize the progress dict stored in Celery result backend.
    Keys match SourceTableRuleExecutionStatus schema 1:1.
    """
    return {
        'step': step,
        'progress': progress,
        'records_processed': records_processed,
        'total_rows': total_rows,
        'elapsed_secs': elapsed_secs,
        'estimated_remaining_secs': estimated_remaining_secs,
        'rows_per_sec': rows_per_sec,
        'current_group': current_group,
        'current_group_name': current_group_name,
        'groups_completed': groups_completed,
        'total_groups': total_groups,
        'total_rules': total_rules,
        'rules_in_current_group': rules_in_current_group,
    }
