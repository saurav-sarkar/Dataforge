"""
Transformation Celery Task — execute rules on transformation tables.

Entry point: source_table_id (NOT file_id).
Creates a new transformation iteration (trn_*_vN), then runs the Rules Engine
in TRANSFORMATION write mode against the physical trn_* table.

Flow:
  1. Create transformation table iteration via TransformationTableService
     (copies source table or previous iteration)
  2. Execute rules via SourceTableRuleExecutor in TRANSFORMATION mode
     (writes back modified values to trn_* table)
  3. Calculate real quality scores from rule pass/fail ratios
  4. Update transformation_table_definitions with final status + metrics
  5. Update transformation_results with run details

No MinIO I/O — operates on physical DB tables in Client Data DB.

Concurrency: follows same pattern as rule_execution_tasks.py
  - Duplicate guard: same source table can't transform twice simultaneously
  - Global concurrency limit from system settings

Location: src/workers/tasks/transformation/transformation_tasks.py
"""
import time
import logging
from typing import Optional, List, Dict, Any
from uuid import UUID

from celery import Task
from celery.utils.log import get_task_logger

from src.workers.celery_app import celery_app

logger = get_task_logger(__name__)

# Retry settings for concurrency queue
CONCURRENCY_RETRY_COUNTDOWN = 30
MAX_CONCURRENCY_RETRIES = 60


class TransformationTask(Task):
    """Base task with lifecycle callbacks."""

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Transformation task {task_id} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Transformation task {task_id} failed: {exc}")


class TransformationConcurrencyExceeded(Exception):
    pass


class TransformationDuplicateError(Exception):
    pass


@celery_app.task(
    bind=True,
    base=TransformationTask,
    name='tasks.transformation.apply_rules_engine',
    max_retries=MAX_CONCURRENCY_RETRIES,
    default_retry_delay=CONCURRENCY_RETRY_COUNTDOWN,
)
def apply_rules_engine_task(
    self: Task,
    source_table_id: str,
    project_id: str,
    entity_type: str = 'CUSTOMER',
    rule_codes: Optional[List[str]] = None,
    executed_by: Optional[str] = None,
    entity_type_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Create a transformation iteration and execute rules in WRITE mode.

    Args:
        source_table_id: Source table UUID — the immutable data source
        project_id: Project UUID
        entity_type: Entity type code for rule lookup (e.g. 'SUPPLIER')
        rule_codes: Optional specific rule codes to execute (None = all active)
        executed_by: User ID who triggered this transformation
        entity_type_id: Entity type UUID for registration

    Returns:
        dict with iteration_id, quality scores, records modified, etc.
    """
    from src.core.database import db_config
    from services.transformation_table_service import TransformationTableService
    from services.source_table_rule_executor import SourceTableRuleExecutor

    logger.info(
        f"Starting transformation task for source_table={source_table_id}, "
        f"entity_type={entity_type}, project={project_id}"
    )

    start_time = time.time()

    platform_db = next(db_config.get_platform_session())
    clientdata_db = next(db_config.get_client_data_session())

    iteration_id = None

    try:
        # ── Concurrency gate ───────────────────────────────────────
        _check_transformation_concurrency(
            platform_db, clientdata_db, source_table_id, self
        )

        self.update_state(
            state='PROGRESS',
            meta=_build_meta(step='Creating transformation table'),
        )

        # ════════════════════════════════════════════════════════════
        #  Step 1: Create transformation iteration
        # ════════════════════════════════════════════════════════════
        trn_service = TransformationTableService(platform_db, clientdata_db)

        try:
            trn_def = trn_service.create_iteration(
                source_table_id=source_table_id,
                project_id=project_id,
                created_by=executed_by,
                entity_type_id=entity_type_id,
            )
        except ValueError as e:
            logger.error(f"Failed to create transformation iteration: {e}")
            return {
                'success': False,
                'error_message': str(e),
                'source_table_id': source_table_id,
            }

        iteration_id = str(trn_def.id)
        trn_table_name = trn_def.table_name
        iteration_number = trn_def.iteration_number

        logger.info(
            f"Transformation table created: {trn_table_name} "
            f"(iteration {iteration_number}, {trn_def.row_count} rows)"
        )

        self.update_state(
            state='PROGRESS',
            meta=_build_meta(
                step=f'Executing rules on {trn_table_name}',
                progress=10,
            ),
        )

        # ════════════════════════════════════════════════════════════
        #  Step 2: Execute rules in TRANSFORMATION (write) mode
        # ════════════════════════════════════════════════════════════
        trn_service.update_iteration_status(iteration_id, status='transforming')

        def on_progress(info: Dict[str, Any]):
            """Forward rule executor progress to Celery state."""
            # Scale progress: 10-90% is rule execution
            executor_progress = info.get('progress', 0)
            scaled = 10 + int(executor_progress * 0.8)
            self.update_state(
                state='PROGRESS',
                meta=_build_meta(
                    step=info.get('step', 'Executing rules'),
                    progress=scaled,
                    records_processed=info.get('records_processed', 0),
                    total_rows=info.get('total_rows', 0),
                    elapsed_secs=info.get('elapsed_secs', 0),
                    estimated_remaining_secs=info.get('estimated_remaining_secs', 0),
                    rows_per_sec=info.get('rows_per_sec', 0),
                    current_group=info.get('current_group'),
                    current_group_name=info.get('current_group_name'),
                    groups_completed=info.get('groups_completed', 0),
                    total_groups=info.get('total_groups', 0),
                    total_rules=info.get('total_rules', 0),
                    rules_in_current_group=info.get('rules_in_current_group', 0),
                ),
            )

        executor = SourceTableRuleExecutor(platform_db, clientdata_db)
        result = executor.execute_rules_on_source_table(
            source_table_id=UUID(source_table_id),
            project_id=UUID(project_id),
            entity_type=entity_type,
            rule_codes=rule_codes,
            executed_by=executed_by,
            celery_task_id=self.request.id,
            progress_callback=on_progress,
            execution_mode='TRANSFORMATION',
            target_table_name=trn_table_name,
        )

        if not result.get('success'):
            error_msg = result.get('error_message', 'Rule execution failed')
            trn_service.update_iteration_status(
                iteration_id,
                status='failed',
                error_message=error_msg,
            )
            return {
                'success': False,
                'error_message': error_msg,
                'source_table_id': source_table_id,
                'iteration_id': iteration_id,
            }

        # ════════════════════════════════════════════════════════════
        #  Step 3: Calculate quality scores from rule results
        # ════════════════════════════════════════════════════════════
        self.update_state(
            state='PROGRESS',
            meta=_build_meta(step='Calculating quality scores', progress=92),
        )

        total_passed = 0
        total_processed = 0
        total_modified = 0
        total_rules_executed = 0

        for ex_summary in result.get('executions', []):
            total_passed += ex_summary.get('records_passed', 0)
            total_processed += ex_summary.get('records_processed', 0)
            total_modified += ex_summary.get('records_modified', 0)
            total_rules_executed += 1

        # Quality score = total_passed / total_processed * 100
        quality_score_after = (
            round((total_passed / total_processed) * 100, 2)
            if total_processed > 0
            else 0.0
        )

        # Quality "before" is calculated from the first pass:
        # For iter 1, we don't have a "before" — use the score itself
        # For iter N, the "before" is the previous iteration's quality_score_after
        quality_score_before = None
        if iteration_number > 1 and trn_def.previous_iteration_id:
            prev = trn_service.get_iteration(str(trn_def.previous_iteration_id))
            if prev and prev.quality_score_after is not None:
                quality_score_before = prev.quality_score_after

        logger.info(
            f"Quality scores: before={quality_score_before}, after={quality_score_after}, "
            f"records_modified={total_modified}, rules={total_rules_executed}"
        )

        # ════════════════════════════════════════════════════════════
        #  Step 4: Update transformation_table_definitions
        # ════════════════════════════════════════════════════════════
        self.update_state(
            state='PROGRESS',
            meta=_build_meta(step='Finalizing', progress=96),
        )

        duration_seconds = time.time() - start_time
        run_id = result.get('run_id')

        trn_service.update_iteration_status(
            iteration_id,
            status='completed',
            quality_score_before=quality_score_before,
            quality_score_after=quality_score_after,
            records_modified=total_modified,
            rules_applied=total_rules_executed,
            rule_execution_run_id=run_id,
            duration_seconds=duration_seconds,
        )

        # ════════════════════════════════════════════════════════════
        #  Step 5: Update transformation_results (Platform DB)
        # ════════════════════════════════════════════════════════════
        try:
            from services.transformation_service import TransformationService
            trn_result_service = TransformationService(platform_db)
            trn_result_service.create_from_rule_run(
                run_id=run_id,
                transformation_table_id=iteration_id,
                source_table_id=source_table_id,
                project_id=project_id,
                quality_score_before=quality_score_before,
                quality_score_after=quality_score_after,
                records_processed=total_processed,
                records_modified=total_modified,
                rules_applied=total_rules_executed,
                duration_seconds=duration_seconds,
                executed_by=executed_by,
                celery_task_id=self.request.id,
            )
        except Exception as tr_err:
            # Non-fatal: transformation table is already updated
            logger.warning(f"Failed to update transformation_results: {tr_err}")

        # ════════════════════════════════════════════════════════════
        #  Step 6: Notification
        # ════════════════════════════════════════════════════════════
        try:
            from services.notification_helpers import notify_task_completed
            quality_str = f"{quality_score_after:.1f}%"
            if quality_score_before is not None:
                quality_str = f"{quality_score_before:.1f}% -> {quality_score_after:.1f}%"
            notify_task_completed(
                platform_db,
                task_type='transformation',
                task_id=self.request.id,
                result_summary=(
                    f"Transformation v{iteration_number} on '{trn_table_name}': "
                    f"{total_modified} records modified, "
                    f"{total_rules_executed} rules applied, "
                    f"quality {quality_str}"
                ),
                user_id=executed_by or 'CELERY_WORKER',
                project_id=project_id,
            )
        except Exception as notify_err:
            logger.warning(f"Notification failed: {notify_err}")

        logger.info(
            f"Transformation completed: {trn_table_name} "
            f"({total_modified} modified, quality {quality_score_after:.1f}%, "
            f"{duration_seconds:.2f}s)"
        )

        return {
            'success': True,
            'iteration_id': iteration_id,
            'table_name': trn_table_name,
            'iteration_number': iteration_number,
            'source_table_id': source_table_id,
            'run_id': run_id,
            'records_processed': result.get('rows_processed', 0),
            'records_modified': total_modified,
            'rules_applied': total_rules_executed,
            'quality_score_before': quality_score_before,
            'quality_score_after': quality_score_after,
            'duration_seconds': round(duration_seconds, 2),
        }

    except TransformationConcurrencyExceeded:
        logger.info(
            f"Concurrency limit reached - re-queuing transformation task "
            f"(attempt {self.request.retries + 1}/{MAX_CONCURRENCY_RETRIES})"
        )
        self.update_state(
            state='PROGRESS',
            meta=_build_meta(step='Queued - waiting for available slot'),
        )
        raise self.retry(
            countdown=CONCURRENCY_RETRY_COUNTDOWN,
            max_retries=MAX_CONCURRENCY_RETRIES,
        )

    except TransformationDuplicateError as dup:
        logger.warning(f"Duplicate transformation blocked: {dup}")
        return {
            'success': False,
            'error_message': str(dup),
            'source_table_id': source_table_id,
        }

    except Exception as e:
        logger.error(f"Transformation task failed: {e}", exc_info=True)

        # Try to mark iteration as failed
        try:
            if iteration_id is not None:
                trn_service.update_iteration_status(
                    iteration_id,
                    status='failed',
                    error_message=str(e)[:2000],
                )
        except Exception:
            pass

        # Notify failure
        try:
            from services.notification_helpers import notify_task_failed
            notify_task_failed(
                platform_db,
                task_type='transformation',
                task_id=self.request.id,
                error_message=str(e),
                user_id=executed_by or 'CELERY_WORKER',
                project_id=project_id,
            )
        except Exception:
            pass

        # Retry transient errors only
        is_transient = not isinstance(e, (ValueError, TypeError, KeyError))
        if is_transient and self.request.retries < 2:
            logger.info(f"Retrying transformation task (attempt {self.request.retries + 1})")
            raise self.retry(exc=e, countdown=120, max_retries=2)

        raise

    finally:
        clientdata_db.close()
        platform_db.close()


# ============================================================================
# Concurrency gate
# ============================================================================

def _check_transformation_concurrency(
    platform_db, clientdata_db, source_table_id: str, task_self
):
    """
    Prevent duplicate transformation on the same source table
    and enforce global concurrency limit.
    """
    from sqlalchemy import text

    # 1. Check if this source table has an active transformation iteration
    dup_check = clientdata_db.execute(
        text("""
            SELECT COUNT(*) FROM transformation_table_definitions
            WHERE source_table_id = :src_id
              AND status IN ('copying', 'transforming')
              AND is_active = true
        """),
        {'src_id': source_table_id},
    ).scalar()

    if dup_check and dup_check > 0:
        raise TransformationDuplicateError(
            f"Source table {source_table_id} already has a transformation in progress. "
            f"Wait for it to complete."
        )

    # 2. Global concurrency limit
    from services.system_settings_service import get_setting_value

    max_concurrent_str = get_setting_value(
        platform_db, 'workers', 'MAX_CONCURRENT_RULE_EXECUTIONS', default='2'
    )
    max_concurrent = int(max_concurrent_str) if max_concurrent_str.isdigit() else 2

    active_count = platform_db.execute(
        text("SELECT COUNT(*) FROM rule_execution_runs WHERE status = 'RUNNING'")
    ).scalar() or 0

    logger.info(f"Transformation concurrency check: {active_count}/{max_concurrent} slots used")

    if active_count >= max_concurrent:
        raise TransformationConcurrencyExceeded(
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
    """Normalize progress dict for Celery result backend."""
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


__all__ = ['apply_rules_engine_task']
