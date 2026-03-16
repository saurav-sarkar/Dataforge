"""
Source Table Rule Executor
==========================

Cross-DB service for running data cleaning rules against source table data.

Fault-tolerant design:
  - Each completed group is committed immediately (checkpoint)
  - On failure: remaining records are marked FAILED, run is marked FAILED/PARTIAL
  - On retry: completed groups are skipped, partial details are cleaned up,
    execution resumes from the first incomplete group
  - No data loss: completed group results survive crashes

Performance (100k+ rows):
  - Reads in 1 000-row chunks (configurable)
  - Only writes detail records for failed/modified rows (not every pass)
  - Uses raw SQL bulk INSERT for details (avoids ORM overhead)
  - Time-based progress reporting (~every 2 s, not per-row)
  - Caches handler instances per rule type

Rules are executed in logical groups (by RuleCategory.display_order).
Within each group, rules run in execution_order.

Location: services/source_table_rule_executor.py
"""
import time
import logging
import uuid as uuid_mod
from collections import OrderedDict
from typing import Dict, List, Any, Optional, Callable, Tuple
from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rules_engine_models import RuleExecution, RuleExecutionRun, RuleExecutionDetail, RuleFieldSelection
from services.rule_engine_service import RuleEngineService
from services.column_alias_service import ColumnAliasService
from services.rule_handlers import get_handler_for_rule_type, HANDLER_REGISTRY, RuleExecutionResult

logger = logging.getLogger(__name__)


class SourceTableRuleExecutor:
    """
    Executes data cleaning rules against source table rows in the Client Data DB.

    Source tables are read-only. Execution records are written to Platform DB.
    Execution is always user-triggered — individual rules or bulk "Play All".

    Checkpoint/resume:
      - After each group finishes, its RuleExecution records are committed as COMPLETED.
      - If the process crashes, a retry with the same run_id will skip completed groups
        and resume from the first incomplete group.
      - Partial detail records from an interrupted group are cleaned up before re-running.
    """

    DEFAULT_CHUNK_SIZE = 1000
    DETAIL_FLUSH_SIZE = 500
    PROGRESS_INTERVAL_SECS = 2.0

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self.rule_engine = RuleEngineService(platform_db)
        self._handler_cache: Dict[str, Any] = {}

    def _get_handler(self, rule_type: str):
        """Get or create a cached handler instance for a rule type."""
        if rule_type not in self._handler_cache:
            self._handler_cache[rule_type] = get_handler_for_rule_type(rule_type)
        return self._handler_cache[rule_type]

    # ========================================================================
    # Main entry point
    # ========================================================================

    def execute_rules_on_source_table(
        self,
        source_table_id: UUID,
        project_id: UUID,
        run_id: Optional[UUID] = None,
        entity_type: str = "CUSTOMER",
        rule_codes: Optional[List[str]] = None,
        executed_by: Optional[str] = None,
        celery_task_id: Optional[str] = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        execution_mode: str = "QUALIFICATION",
        target_table_name: Optional[str] = None,
        pipeline_stage: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute applicable rules against all rows in a source table.

        execution_mode:
          - 'QUALIFICATION' (default): Read-only analysis. No data changes.
          - 'TRANSFORMATION': Write-back mode. When a rule modifies a value
            (value_before != value_after), UPDATEs the row in target_table_name.
            Also updates _trn_modified, _trn_rules_applied, _trn_updated_at.

        target_table_name:
          Required when execution_mode='TRANSFORMATION'. The physical trn_*
          table where UPDATEs will be applied. Reads also come from this table.

        If run_id is provided and a previous run exists with that ID,
        resumes from the first incomplete group (checkpoint/resume).
        """
        overall_start = time.time()
        run_id = run_id or uuid_mod.uuid4()

        # ── 1. Source table info ───────────────────────────────────────
        table_info = self._get_source_table_info(source_table_id)
        if not table_info:
            return {
                'success': False,
                'run_id': str(run_id),
                'error_message': f'Source table {source_table_id} not found or inactive',
            }

        table_name = table_info['table_name']

        # TRANSFORMATION mode: read from and write to the trn_* table
        is_transformation = execution_mode == "TRANSFORMATION"
        if is_transformation:
            if not target_table_name:
                return {
                    'success': False,
                    'run_id': str(run_id),
                    'error_message': 'target_table_name is required for TRANSFORMATION mode',
                }
            import re
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$', target_table_name):
                return {
                    'success': False,
                    'run_id': str(run_id),
                    'error_message': f'Invalid target_table_name: {target_table_name}',
                }
            # Override: rules read from and write to the transformation table
            table_name = target_table_name

        logger.info(
            f"Starting rule execution on '{table_name}' "
            f"(run_id={run_id}, entity_type={entity_type}, project={project_id}, "
            f"mode={execution_mode})"
        )

        self._emit(progress_callback, overall_start, step='initializing')

        # ── 2. Applicable rules ────────────────────────────────────────
        all_rules = self.rule_engine.get_rules_for_cleaning(
            entity_type=entity_type,
            project_id=project_id,
            pipeline_stage=pipeline_stage,
        )

        # Pre-load reference tables for lookup rules (TRANSFORMATION stage)
        if pipeline_stage == "TRANSFORMATION":
            self._preload_reference_tables(all_rules)
        if rule_codes:
            all_rules = [r for r in all_rules if r.rule_code in rule_codes]

        if not all_rules:
            return {
                'success': True,
                'run_id': str(run_id),
                'source_table_id': str(source_table_id),
                'table_name': table_name,
                'total_rows': 0,
                'rows_processed': 0,
                'rules_executed': 0,
                'groups_executed': 0,
                'groups': [],
                'executions': [],
                'duration_ms': 0,
                'message': 'No applicable rules found',
            }

        total_rules = len(all_rules)
        logger.info(f"Found {total_rules} applicable rules")

        # ── 3. Group by category ───────────────────────────────────────
        rule_groups = self._group_rules_by_category(all_rules)
        total_groups = len(rule_groups)

        # ── 4. Count rows ─────────────────────────────────────────────
        total_rows = self._count_rows(table_name)
        logger.info(f"'{table_name}' has {total_rows} rows, {total_groups} groups")

        # ── 5. Get or create the run record ───────────────────────────
        run = self._get_or_create_run(
            run_id=run_id,
            source_table_id=source_table_id,
            project_id=project_id,
            entity_type=entity_type,
            rule_codes=rule_codes,
            executed_by=executed_by,
            celery_task_id=celery_task_id,
            total_groups=total_groups,
            total_rules=total_rules,
            total_rows=total_rows,
        )
        run_id = run.id  # in case it was loaded from DB

        self._emit(
            progress_callback, overall_start,
            step='counting_rows', progress=2,
            total_rows=total_rows, total_groups=total_groups,
            total_rules=total_rules,
        )

        # ── 6. Resolve existing execution records (for resume) ─────────
        existing_exec_map = self._load_existing_executions(run_id)
        execution_map: Dict[UUID, RuleExecution] = {}
        stats_map: Dict[UUID, Dict[str, int]] = {}

        for rule in all_rules:
            group_code = self._get_group_code_for_rule(rule, rule_groups)

            if rule.id in existing_exec_map:
                ex = existing_exec_map[rule.id]
                if ex.execution_status == 'COMPLETED':
                    # Already done — keep results
                    execution_map[rule.id] = ex
                    stats_map[rule.id] = {
                        'processed': ex.records_processed or 0,
                        'passed': ex.records_passed or 0,
                        'failed': ex.records_failed or 0,
                        'modified': ex.records_modified or 0,
                    }
                else:
                    # RUNNING or FAILED — reset for re-execution
                    self._cleanup_partial_execution(ex)
                    ex.execution_status = 'RUNNING'
                    ex.error_message = None
                    ex.group_code = group_code
                    execution_map[rule.id] = ex
                    stats_map[rule.id] = {
                        'processed': 0, 'passed': 0, 'failed': 0, 'modified': 0,
                    }
            else:
                # New execution record
                execution = RuleExecution(
                    run_id=run_id,
                    rule_id=rule.id,
                    source_table_id=source_table_id,
                    group_code=group_code,
                    execution_timestamp=datetime.now(timezone.utc),
                    execution_mode='BATCH',
                    executed_by=executed_by,
                    execution_status='RUNNING',
                )
                self.platform_db.add(execution)
                self.platform_db.flush()
                execution_map[rule.id] = execution
                stats_map[rule.id] = {
                    'processed': 0, 'passed': 0, 'failed': 0, 'modified': 0,
                }

        self.platform_db.commit()

        # ── 6b. Detect rules with missing fields ─────────────────────
        source_columns = self._get_source_columns(table_name)
        field_resolver = self._build_field_resolver(source_columns) if source_columns else {}
        missing_field_map = self._detect_missing_fields(all_rules, source_columns, field_resolver)

        if missing_field_map:
            logger.info(
                f"Missing-field rules detected: {len(missing_field_map)} rules "
                f"reference fields not in source table"
            )
            for rule in all_rules:
                if rule.id in missing_field_map:
                    missing = missing_field_map[rule.id]
                    ex = execution_map[rule.id]
                    s = stats_map[rule.id]
                    # Record total_rows as processed/failed with a clear message
                    s['processed'] = total_rows
                    s['failed'] = total_rows
                    ex.records_processed = total_rows
                    ex.records_failed = total_rows
                    ex.execution_status = 'COMPLETED'
                    ex.error_message = (
                        f"Rule requires fields [{', '.join(missing)}] "
                        f"not present in source table (even after thesaurus resolution)"
                    )
                    # Single summary detail record (not per-row)
                    detail = RuleExecutionDetail(
                        execution_id=ex.id,
                        record_id='*',
                        field_name='missing_field',
                        passed=False,
                        validation_message=(
                            f"Rule {rule.rule_code} requires fields "
                            f"[{', '.join(missing)}] not present in source table"
                        ),
                        confidence_score=0,
                    )
                    self.platform_db.add(detail)
            self.platform_db.commit()

        # ── 6c. Load user field selections ────────────────────────
        user_field_selections = self._load_field_selections(project_id, source_table_id)
        if user_field_selections:
            confirmed_count = sum(1 for s in user_field_selections.values() if s.is_confirmed)
            logger.info(
                f"Loaded {len(user_field_selections)} field selections "
                f"({confirmed_count} confirmed)"
            )

        # ── 7. Execute group-by-group with checkpointing ──────────────
        group_summaries = []
        groups_completed = run.groups_completed or 0
        groups_skipped = 0

        try:
            for group_info in rule_groups:
                group_code = group_info['category_code']
                group_name = group_info['category_name']
                group_rules = group_info['rules']
                group_start = time.time()

                # Check if this group is fully completed (resume scenario)
                if self._is_group_completed(group_rules, execution_map):
                    groups_skipped += 1
                    groups_completed = groups_skipped
                    logger.info(f"Skipping completed group '{group_name}' ({group_code})")

                    # Rebuild group summary from saved stats
                    group_summaries.append(
                        self._build_group_summary_from_stats(
                            group_info, group_rules, stats_map
                        )
                    )
                    continue

                logger.info(
                    f"Executing group '{group_name}' ({group_code}): "
                    f"{len(group_rules)} rules"
                )

                self._emit(
                    progress_callback, overall_start,
                    records_processed=0, total_rows=total_rows,
                    current_group=group_code, current_group_name=group_name,
                    groups_completed=groups_completed, total_groups=total_groups,
                    total_rules=total_rules,
                    rules_in_current_group=len(group_rules),
                    step=f'Running {group_name} (Group {groups_completed + 1}/{total_groups})',
                    _group_index=groups_completed,
                    _within_group_frac=0.0,
                )

                group_rows = self._execute_group_on_table(
                    table_name=table_name,
                    rules=group_rules,
                    execution_map=execution_map,
                    stats_map=stats_map,
                    total_rows=total_rows,
                    chunk_size=chunk_size,
                    progress_callback=progress_callback,
                    overall_start=overall_start,
                    group_code=group_code,
                    group_name=group_name,
                    group_index=groups_completed,
                    total_groups=total_groups,
                    total_rules=total_rules,
                    is_transformation=is_transformation,
                    field_selections=user_field_selections,
                )

                group_duration_ms = int((time.time() - group_start) * 1000)

                # ── CHECKPOINT: mark group's executions as COMPLETED ──
                for rule in group_rules:
                    ex = execution_map[rule.id]
                    s = stats_map[rule.id]
                    ex.records_processed = s['processed']
                    ex.records_passed = s['passed']
                    ex.records_failed = s['failed']
                    ex.records_modified = s['modified']
                    ex.execution_duration_ms = group_duration_ms
                    ex.execution_status = 'COMPLETED'

                groups_completed += 1
                run.groups_completed = groups_completed
                self.platform_db.commit()  # CHECKPOINT — survives crash

                logger.info(
                    f"Group '{group_name}' done: {group_rows} rows, "
                    f"{group_duration_ms}ms [checkpoint {groups_completed}/{total_groups}]"
                )

                group_summaries.append(
                    self._build_group_summary(
                        group_info, group_rules, stats_map,
                        group_rows, group_duration_ms,
                    )
                )

        except Exception as e:
            # ── FAILURE HANDLING ───────────────────────────────────
            logger.error(f"Rule execution failed at group {groups_completed + 1}: {e}")
            self._mark_run_failed(run, execution_map, str(e), groups_completed)
            raise

        # ── 8. Finalize ───────────────────────────────────────────────
        overall_duration_ms = int((time.time() - overall_start) * 1000)

        execution_summaries = []
        for rule in all_rules:
            ex = execution_map[rule.id]
            s = stats_map[rule.id]
            execution_summaries.append({
                'execution_id': str(ex.id),
                'rule_id': str(rule.id),
                'rule_code': rule.rule_code,
                'rule_name': rule.rule_name,
                'records_processed': s['processed'],
                'records_passed': s['passed'],
                'records_failed': s['failed'],
                'records_modified': s['modified'],
            })

        run.status = 'COMPLETED'
        run.groups_completed = total_groups
        run.duration_ms = overall_duration_ms
        run.completed_at = datetime.now(timezone.utc)
        self.platform_db.commit()

        self._emit(
            progress_callback, overall_start,
            step='completed', progress=100,
            records_processed=total_rows, total_rows=total_rows,
            groups_completed=total_groups, total_groups=total_groups,
            total_rules=total_rules,
        )

        logger.info(
            f"Rule execution completed on '{table_name}': "
            f"{total_rows} rows, {total_rules} rules in {total_groups} groups, "
            f"{overall_duration_ms}ms (skipped {groups_skipped} already-completed groups)"
        )

        return {
            'success': True,
            'run_id': str(run_id),
            'source_table_id': str(source_table_id),
            'table_name': table_name,
            'total_rows': total_rows,
            'rows_processed': total_rows,
            'rules_executed': total_rules,
            'groups_executed': total_groups,
            'groups_skipped': groups_skipped,
            'groups': group_summaries,
            'executions': execution_summaries,
            'duration_ms': overall_duration_ms,
        }

    # ========================================================================
    # Run management (create / load / fail)
    # ========================================================================

    def _get_or_create_run(
        self,
        run_id: UUID,
        source_table_id: UUID,
        project_id: UUID,
        entity_type: str,
        rule_codes: Optional[List[str]],
        executed_by: Optional[str],
        celery_task_id: Optional[str],
        total_groups: int,
        total_rules: int,
        total_rows: int,
    ) -> RuleExecutionRun:
        """Load existing run (for resume) or create a new one."""
        existing = (
            self.platform_db.query(RuleExecutionRun)
            .filter(RuleExecutionRun.id == run_id)
            .first()
        )

        if existing:
            logger.info(
                f"Resuming run {run_id} — "
                f"{existing.groups_completed}/{existing.total_groups} groups completed, "
                f"status={existing.status}"
            )
            existing.status = 'RUNNING'
            existing.error_message = None
            existing.celery_task_id = celery_task_id
            existing.retry_count = (existing.retry_count or 0) + 1
            self.platform_db.commit()
            return existing

        run = RuleExecutionRun(
            id=run_id,
            source_table_id=source_table_id,
            project_id=project_id,
            entity_type=entity_type,
            rule_codes=rule_codes,
            executed_by=executed_by,
            celery_task_id=celery_task_id,
            status='RUNNING',
            total_groups=total_groups,
            total_rules=total_rules,
            total_rows=total_rows,
        )
        self.platform_db.add(run)
        self.platform_db.commit()
        logger.info(f"Created new run {run_id}")
        return run

    def _load_existing_executions(self, run_id: UUID) -> Dict[UUID, RuleExecution]:
        """Load all RuleExecution records for a run (for resume)."""
        executions = (
            self.platform_db.query(RuleExecution)
            .filter(RuleExecution.run_id == run_id)
            .all()
        )
        return {ex.rule_id: ex for ex in executions}

    def _cleanup_partial_execution(self, execution: RuleExecution) -> None:
        """Delete detail records from a partial/failed execution before re-running."""
        count = (
            self.platform_db.query(RuleExecutionDetail)
            .filter(RuleExecutionDetail.execution_id == execution.id)
            .delete()
        )
        execution.records_processed = 0
        execution.records_passed = 0
        execution.records_failed = 0
        execution.records_modified = 0
        execution.execution_duration_ms = None
        if count > 0:
            logger.info(
                f"Cleaned up {count} partial detail records for "
                f"execution {execution.id}"
            )

    def _mark_run_failed(
        self,
        run: RuleExecutionRun,
        execution_map: Dict[UUID, RuleExecution],
        error_message: str,
        groups_completed: int,
    ) -> None:
        """Mark remaining RUNNING executions as FAILED and update run status."""
        try:
            for ex in execution_map.values():
                if ex.execution_status == 'RUNNING':
                    ex.execution_status = 'FAILED'
                    ex.error_message = error_message

            run.status = 'PARTIAL' if groups_completed > 0 else 'FAILED'
            run.error_message = error_message
            run.groups_completed = groups_completed
            self.platform_db.commit()
            logger.info(
                f"Run {run.id} marked as {run.status} — "
                f"{groups_completed}/{run.total_groups} groups completed"
            )
        except Exception as cleanup_err:
            logger.error(f"Failed to mark run as failed: {cleanup_err}")
            try:
                self.platform_db.rollback()
            except Exception:
                pass

    # ========================================================================
    # Group helpers
    # ========================================================================

    def _is_group_completed(
        self, group_rules: List[Rule], execution_map: Dict[UUID, RuleExecution]
    ) -> bool:
        """Check if ALL rules in a group have COMPLETED status."""
        return all(
            rule.id in execution_map
            and execution_map[rule.id].execution_status == 'COMPLETED'
            for rule in group_rules
        )

    def _get_group_code_for_rule(
        self, rule: Rule, rule_groups: List[Dict[str, Any]]
    ) -> Optional[str]:
        """Find the group_code for a given rule."""
        for group in rule_groups:
            if any(r.id == rule.id for r in group['rules']):
                return group['category_code']
        return None

    @staticmethod
    def _build_group_summary(
        group_info: Dict, group_rules: List[Rule],
        stats_map: Dict, group_rows: int, duration_ms: int,
    ) -> Dict[str, Any]:
        """Build group summary from fresh execution stats."""
        return {
            'group_code': group_info['category_code'],
            'group_name': group_info['category_name'],
            'display_order': group_info['display_order'],
            'rules_count': len(group_rules),
            'rows_processed': group_rows,
            'duration_ms': duration_ms,
            'executions': [
                {
                    'rule_code': rule.rule_code,
                    'rule_name': rule.rule_name,
                    'records_processed': stats_map[rule.id]['processed'],
                    'records_passed': stats_map[rule.id]['passed'],
                    'records_failed': stats_map[rule.id]['failed'],
                    'records_modified': stats_map[rule.id]['modified'],
                }
                for rule in group_rules
            ],
        }

    @staticmethod
    def _build_group_summary_from_stats(
        group_info: Dict, group_rules: List[Rule], stats_map: Dict,
    ) -> Dict[str, Any]:
        """Build group summary from previously saved stats (resume scenario)."""
        return {
            'group_code': group_info['category_code'],
            'group_name': group_info['category_name'],
            'display_order': group_info['display_order'],
            'rules_count': len(group_rules),
            'rows_processed': max(
                (stats_map.get(r.id, {}).get('processed', 0) for r in group_rules),
                default=0,
            ),
            'duration_ms': 0,  # not tracked for previously completed groups
            'executions': [
                {
                    'rule_code': rule.rule_code,
                    'rule_name': rule.rule_name,
                    'records_processed': stats_map.get(rule.id, {}).get('processed', 0),
                    'records_passed': stats_map.get(rule.id, {}).get('passed', 0),
                    'records_failed': stats_map.get(rule.id, {}).get('failed', 0),
                    'records_modified': stats_map.get(rule.id, {}).get('modified', 0),
                }
                for rule in group_rules
            ],
        }

    # ========================================================================
    # Progress helper
    # ========================================================================

    @staticmethod
    def _emit(
        callback: Optional[Callable],
        overall_start: float,
        *,
        step: str = '',
        progress: Optional[int] = None,
        records_processed: int = 0,
        total_rows: int = 0,
        current_group: Optional[str] = None,
        current_group_name: Optional[str] = None,
        groups_completed: int = 0,
        total_groups: int = 0,
        total_rules: int = 0,
        rules_in_current_group: int = 0,
        _group_index: Optional[int] = None,
        _within_group_frac: Optional[float] = None,
    ):
        """Build a rich progress dict and fire the callback."""
        if callback is None:
            return

        elapsed = time.time() - overall_start
        rows_per_sec = records_processed / elapsed if elapsed > 0 else 0.0
        remaining_rows = max(total_rows - records_processed, 0)
        estimated_remaining = (
            int(remaining_rows / rows_per_sec) if rows_per_sec > 0 else 0
        )

        if progress is None and total_groups > 0 and _group_index is not None:
            frac = _within_group_frac if _within_group_frac is not None else 0.0
            group_span = 90.0 / total_groups
            progress = int(5 + _group_index * group_span + frac * group_span)
            progress = min(progress, 95)

        callback({
            'step': step,
            'progress': progress or 0,
            'records_processed': records_processed,
            'total_rows': total_rows,
            'elapsed_secs': int(elapsed),
            'estimated_remaining_secs': estimated_remaining,
            'rows_per_sec': round(rows_per_sec, 1),
            'current_group': current_group,
            'current_group_name': current_group_name,
            'groups_completed': groups_completed,
            'total_groups': total_groups,
            'total_rules': total_rules,
            'rules_in_current_group': rules_in_current_group,
        })

    # ========================================================================
    # User field selections
    # ========================================================================

    def _load_field_selections(
        self, project_id: UUID, source_table_id: UUID
    ) -> Dict[UUID, RuleFieldSelection]:
        """Load all user field selections for this project + source table."""
        selections = (
            self.platform_db.query(RuleFieldSelection)
            .filter(
                RuleFieldSelection.project_id == project_id,
                RuleFieldSelection.source_table_id == source_table_id,
            )
            .all()
        )
        return {s.rule_id: s for s in selections}

    @staticmethod
    def _apply_user_field_selection(
        config: Dict[str, Any],
        selection: RuleFieldSelection,
    ) -> Dict[str, Any]:
        """
        Override rule config fields with user-selected column mappings.

        The user's field_mappings dict uses the same keys as the rule config
        (e.g. source_field, target_field, apply_to_fields), so we merge
        them into the config.
        """
        if not selection or not selection.field_mappings:
            return config
        merged = dict(config)
        merged.update(selection.field_mappings)
        return merged

    # ========================================================================
    # Field thesaurus resolution
    # ========================================================================

    def _build_field_resolver(self, source_columns: List[str]) -> Dict[str, str]:
        """
        Build a resolver dict that maps handler-expected field names to actual
        source column names using the column alias thesaurus.

        Returns:
            { handler_field_name -> source_column_name }
            e.g. { 'address1_original': 'address1', 'address1_clean': 'address1' }
        """
        alias_lookup = ColumnAliasService(self.platform_db).build_alias_lookup()
        source_set = {col.lower() for col in source_columns}
        # Reverse map: lowercase source col → original-cased name
        source_by_lower = {col.lower(): col for col in source_columns}

        resolver: Dict[str, str] = {}
        for src_col in source_columns:
            src_lower = src_col.lower()
            # Find all aliases for this source column
            siblings = alias_lookup.get(src_lower, set())
            for alias in siblings:
                if alias not in source_set:
                    # This alias is NOT a real column — map it to the source column
                    resolver[alias] = src_col
                # Also add _clean and _original suffixed variants
                for suffix in ('_clean', '_original'):
                    suffixed = alias + suffix
                    if suffixed not in source_set and suffixed not in resolver:
                        resolver[suffixed] = src_col

            # Direct _clean/_original suffix resolution for the source column itself
            for suffix in ('_clean', '_original'):
                suffixed = src_lower + suffix
                if suffixed not in source_set and suffixed not in resolver:
                    resolver[suffixed] = src_col

        # Second pass: resolve handler fields like "entity_name_clean" where
        # "entity_name" is an alias (not a source column) that maps to a source column
        # via the thesaurus. Strip suffix, look up base in thesaurus.
        handler_suffixes = ('_clean', '_original')
        all_alias_keys = set(alias_lookup.keys())
        for alias_key in all_alias_keys:
            for suffix in handler_suffixes:
                suffixed = alias_key + suffix
                if suffixed in resolver:
                    continue
                # Find which source column this alias maps to
                alias_siblings = alias_lookup.get(alias_key, set())
                for sibling in alias_siblings:
                    if sibling in source_by_lower:
                        resolver[suffixed] = source_by_lower[sibling]
                        # Also map the base alias if not already mapped
                        if alias_key not in resolver and alias_key not in source_set:
                            resolver[alias_key] = source_by_lower[sibling]
                        break

        return resolver

    @staticmethod
    def _resolve_record(
        record: Dict[str, Any], resolver: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Return an enriched copy of the record where handler-expected keys
        are resolved to values from actual source columns via the thesaurus.

        Original keys are preserved; virtual keys are added.
        """
        if not resolver:
            return record
        resolved = dict(record)
        for alias, src_col in resolver.items():
            if alias not in resolved:
                resolved[alias] = record.get(src_col)
        return resolved

    def _detect_missing_fields(
        self,
        rules: List[Rule],
        source_columns: List[str],
        resolver: Dict[str, str],
    ) -> Dict[UUID, List[str]]:
        """
        For each rule, check if its config references fields that don't exist
        in the source table even after thesaurus resolution.

        Returns:
            { rule.id: [missing_field_1, ...] } — only for rules with ALL
            primary fields missing.
        """
        available = {col.lower() for col in source_columns}
        available.update(resolver.keys())

        missing_map: Dict[UUID, List[str]] = {}
        for rule in rules:
            rule_def = (
                getattr(rule, '_merged_definition', None)
                or rule.rule_definition
                or {}
            )
            config = rule_def.get('config', {})

            # Collect field references from config
            referenced: List[str] = []
            for key in ('source_field', 'target_field', 'flag_field'):
                val = config.get(key)
                if val:
                    referenced.append(val)
            for val in config.get('apply_to_fields', []):
                referenced.append(val)
            for val in config.get('required_fields', []):
                referenced.append(val)

            if not referenced:
                continue

            missing = [f for f in referenced if f.lower() not in available]
            if missing and len(missing) == len(referenced):
                # ALL referenced fields are missing — flag the rule
                missing_map[rule.id] = missing

        return missing_map

    # ========================================================================
    # Group execution
    # ========================================================================

    def _group_rules_by_category(self, rules: List[Rule]) -> List[Dict[str, Any]]:
        """Group rules by category, ordered by display_order."""
        category_ids = list({r.category_id for r in rules})

        categories = (
            self.platform_db.query(RuleCategory)
            .filter(RuleCategory.id.in_(category_ids))
            .order_by(RuleCategory.display_order, RuleCategory.category_code)
            .all()
        )

        cat_map = OrderedDict()
        for cat in categories:
            cat_map[cat.id] = {
                'category_code': cat.category_code,
                'category_name': cat.category_name,
                'display_order': cat.display_order,
                'rules': [],
            }

        for rule in rules:
            if rule.category_id in cat_map:
                cat_map[rule.category_id]['rules'].append(rule)

        for group in cat_map.values():
            group['rules'].sort(
                key=lambda r: (
                    getattr(r, '_override_priority', r.priority),
                    r.execution_order,
                )
            )

        return list(cat_map.values())

    def _execute_group_on_table(
        self,
        table_name: str,
        rules: List[Rule],
        execution_map: Dict[UUID, RuleExecution],
        stats_map: Dict[UUID, Dict[str, int]],
        total_rows: int,
        chunk_size: int,
        progress_callback: Optional[Callable],
        overall_start: float,
        group_code: str,
        group_name: str,
        group_index: int,
        total_groups: int,
        total_rules: int,
        is_transformation: bool = False,
        field_selections: Optional[Dict[UUID, 'RuleFieldSelection']] = None,
    ) -> int:
        """
        Execute one group's rules across all source table rows.

        Performance notes (100k rows):
        - Only failed/modified rows get detail records (not passes)
        - Details are bulk-inserted via raw SQL (no ORM overhead)
        - Progress fires time-based (~every 2s), not per-row

        TRANSFORMATION mode:
        - When is_transformation=True and a rule produces a modified value
          (value_before != value_after), the change is queued for batch UPDATE
          on the trn_* table.
        - Updates are flushed per chunk for performance.
        """
        offset = 0
        rows_processed = 0
        pending_details: List[Tuple] = []
        # TRANSFORMATION mode: buffer of (row_id, field_name, new_value) for batch UPDATEs
        pending_updates: List[Tuple[str, str, Any]] = []
        last_progress_time = time.time()

        # Pre-resolve rule definitions and handlers
        rule_infos = []
        batch_rule_infos = []  # Rules needing batch execution
        field_selections = field_selections or {}
        for rule in rules:
            # Skip rules already marked COMPLETED (e.g. missing-field detection)
            ex = execution_map.get(rule.id)
            if ex and ex.execution_status == 'COMPLETED':
                continue

            # TRANSFORMATION gating: block if user field selections not confirmed
            user_sel = field_selections.get(rule.id)
            if is_transformation and user_sel and not user_sel.is_confirmed:
                ex = execution_map.get(rule.id)
                if ex:
                    stats = stats_map[rule.id]
                    stats['processed'] = total_rows
                    stats['failed'] = total_rows
                    ex.records_processed = total_rows
                    ex.records_failed = total_rows
                    ex.execution_status = 'COMPLETED'
                    ex.error_message = (
                        "Field selections must be confirmed before applying changes. "
                        "Configure fields and click 'Save & Confirm' first."
                    )
                continue

            rule_def = (
                getattr(rule, '_merged_definition', None)
                or rule.rule_definition
                or {}
            )
            rule_type = rule_def.get('type')
            config = rule_def.get('config', {})

            # Inject user field selections into config (overrides thesaurus auto-mapping)
            if user_sel and user_sel.is_confirmed and user_sel.field_mappings:
                config = self._apply_user_field_selection(config, user_sel)

            handler = None
            if rule_type and rule_type in HANDLER_REGISTRY:
                handler = self._get_handler(rule_type)

            info = (rule, rule_type, config, handler)
            if handler and getattr(handler, 'supports_batch', False):
                batch_rule_infos.append(info)
            else:
                rule_infos.append(info)

        # Build field resolver from thesaurus (once per group)
        field_resolver: Dict[str, str] = {}
        resolver_built = False

        while offset < total_rows:
            rows = self._read_chunk(table_name, chunk_size, offset)
            if not rows:
                break

            # Build resolver on first chunk (need column names)
            if not resolver_built and rows:
                # Exclude internal columns (_src_* for source tables, _trn_* for transformation tables)
                source_columns = [
                    k for k in rows[0].keys()
                    if not k.startswith('_src_') and not k.startswith('_trn_')
                ]
                field_resolver = self._build_field_resolver(source_columns)
                if field_resolver:
                    logger.info(
                        f"Field resolver built: {len(field_resolver)} aliases "
                        f"(e.g. {list(field_resolver.items())[:3]})"
                    )
                resolver_built = True

            # ── Batch handlers: run once on entire chunk ──
            if batch_rule_infos:
                chunk_records = [self._resolve_record(dict(row), field_resolver) for row in rows]
                for rule, rule_type, config, handler in batch_rule_infos:
                    stats = stats_map[rule.id]
                    try:
                        batch_results = handler.execute_batch(chunk_records, config)
                        for i, result in enumerate(batch_results):
                            stats['processed'] += 1
                            record_id = str(
                                rows[i].get('_src_row_num') or rows[i].get('_src_id')
                                or rows[i].get('_trn_src_id') or rows[i].get('_trn_id') or ''
                            ) if i < len(rows) else str(i)
                            is_modified = (
                                result.value_before != result.value_after
                                and result.value_after is not None
                            )
                            if result.success:
                                stats['passed'] += 1
                            else:
                                stats['failed'] += 1
                            if is_modified:
                                stats['modified'] += 1
                            # TRANSFORMATION mode: queue UPDATE for batch results
                            if is_transformation and is_modified and result.field_name and i < len(rows):
                                trn_row_id = str(rows[i].get('_trn_id', record_id))
                                pending_updates.append((
                                    trn_row_id,
                                    result.field_name,
                                    result.value_after,
                                ))
                            if not result.success or is_modified:
                                execution = execution_map[rule.id]
                                pending_details.append((
                                    str(uuid_mod.uuid4()),
                                    str(execution.id),
                                    record_id,
                                    result.field_name,
                                    result.value_before,
                                    result.value_after,
                                    result.success,
                                    result.message,
                                    int(result.confidence),
                                ))
                    except Exception as e:
                        for i in range(len(rows)):
                            stats['processed'] += 1
                            stats['failed'] += 1
                        logger.warning(f"Batch rule {rule.rule_code} error: {e}")

            # ── Per-row handlers ──
            for row in rows:
                # Prefer row_num for human-readable display in preview table
                record_id = str(
                    row.get('_src_row_num')
                    or row.get('_src_id')
                    or row.get('_trn_src_id')
                    or row.get('_trn_id')
                    or ''
                )
                resolved_record = self._resolve_record(dict(row), field_resolver)

                for rule, rule_type, config, handler in rule_infos:
                    stats = stats_map[rule.id]
                    stats['processed'] += 1

                    if handler is None:
                        # Observability: record skipped reason instead of silent pass
                        stats['passed'] += 1
                        if rule_type:
                            execution = execution_map[rule.id]
                            if not execution.error_details:
                                execution.error_details = {
                                    "skipped_reason": "no_handler_registered",
                                    "rule_type": rule_type,
                                }
                        continue

                    try:
                        # Snapshot record before handler may modify it in-place
                        record_snapshot = dict(resolved_record)

                        result: RuleExecutionResult = handler.execute(
                            resolved_record, config
                        )
                        is_modified = (
                            result.value_before != result.value_after
                            and result.value_after is not None
                        )
                        if result.success:
                            stats['passed'] += 1
                        else:
                            stats['failed'] += 1
                        if is_modified:
                            stats['modified'] += 1

                        # Multi-field handlers store changed field names in metadata
                        changed_fields = result.metadata.get('fields_changed', [])
                        if changed_fields and (not result.success or is_modified):
                            # Per-field detail records & transformation updates
                            execution = execution_map[rule.id]
                            for field_key in changed_fields:
                                old_val = record_snapshot.get(field_key)
                                new_val = resolved_record.get(field_key)
                                # Reverse-resolve alias to actual DB column name
                                # e.g. address1_clean → address1
                                actual_col = field_resolver.get(field_key, field_key)
                                if old_val != new_val:
                                    if is_transformation:
                                        trn_row_id = str(row.get('_trn_id', record_id))
                                        pending_updates.append((
                                            trn_row_id,
                                            actual_col,
                                            str(new_val) if new_val is not None else None,
                                        ))
                                    pending_details.append((
                                        str(uuid_mod.uuid4()),
                                        str(execution.id),
                                        record_id,
                                        actual_col,
                                        str(old_val) if old_val is not None else None,
                                        str(new_val) if new_val is not None else None,
                                        result.success,
                                        result.message,
                                        int(result.confidence),
                                    ))
                        else:
                            # Single-field handler: existing behavior
                            if is_transformation and is_modified and result.field_name:
                                trn_row_id = str(row.get('_trn_id', record_id))
                                pending_updates.append((
                                    trn_row_id,
                                    result.field_name,
                                    result.value_after,
                                ))

                            if not result.success or is_modified:
                                execution = execution_map[rule.id]
                                pending_details.append((
                                    str(uuid_mod.uuid4()),
                                    str(execution.id),
                                    record_id,
                                    result.field_name,
                                    result.value_before,
                                    result.value_after,
                                    result.success,
                                    result.message,
                                    int(result.confidence),
                                ))

                    except Exception as e:
                        stats['failed'] += 1
                        logger.warning(
                            f"Rule {rule.rule_code} error on row {record_id}: {e}"
                        )
                        execution = execution_map[rule.id]
                        pending_details.append((
                            str(uuid_mod.uuid4()),
                            str(execution.id),
                            record_id,
                            'error',
                            None,
                            None,
                            False,
                            f"Error: {str(e)}",
                            0,
                        ))

                rows_processed += 1

                # Flush detail buffer
                if len(pending_details) >= self.DETAIL_FLUSH_SIZE:
                    self._bulk_insert_details(pending_details)
                    pending_details = []

            # Flush transformation updates per chunk (batch UPDATEs)
            if is_transformation and pending_updates:
                self._flush_transformation_updates(table_name, pending_updates)
                pending_updates = []

            offset += chunk_size

            # Time-based progress reporting
            now = time.time()
            if now - last_progress_time >= self.PROGRESS_INTERVAL_SECS and total_rows > 0:
                last_progress_time = now
                within_frac = rows_processed / total_rows
                self._emit(
                    progress_callback, overall_start,
                    step=f'Running {group_name} (Group {group_index + 1}/{total_groups})',
                    records_processed=rows_processed,
                    total_rows=total_rows,
                    current_group=group_code,
                    current_group_name=group_name,
                    groups_completed=group_index,
                    total_groups=total_groups,
                    total_rules=total_rules,
                    rules_in_current_group=len(rules),
                    _group_index=group_index,
                    _within_group_frac=within_frac,
                )

        # Flush remaining details
        if pending_details:
            self._bulk_insert_details(pending_details)

        # Flush remaining transformation updates
        if is_transformation and pending_updates:
            self._flush_transformation_updates(table_name, pending_updates)

        return rows_processed

    # ========================================================================
    # Bulk detail insert — raw SQL, no ORM (handles 100k+ rows)
    # ========================================================================

    def _bulk_insert_details(self, rows: List[Tuple]) -> None:
        """
        Bulk-insert detail records via raw SQL VALUES.

        Each row tuple:
          (id, execution_id, record_id, field_name,
           value_before, value_after, passed, validation_message,
           confidence_score)
        """
        if not rows:
            return

        values_parts = []
        params: Dict[str, Any] = {}
        for i, row in enumerate(rows):
            pk = f'id_{i}'
            ex = f'ex_{i}'
            rid = f'rid_{i}'
            fn = f'fn_{i}'
            vb = f'vb_{i}'
            va = f'va_{i}'
            ps = f'ps_{i}'
            vm = f'vm_{i}'
            cs = f'cs_{i}'
            values_parts.append(
                f'(:{pk}, :{ex}, :{rid}, :{fn}, :{vb}, :{va}, :{ps}, :{vm}, :{cs})'
            )
            params[pk] = row[0]
            params[ex] = row[1]
            params[rid] = row[2]
            params[fn] = row[3]
            params[vb] = row[4]
            params[va] = row[5]
            params[ps] = row[6]
            params[vm] = row[7]
            params[cs] = row[8]

        sql = text(
            'INSERT INTO rule_execution_details '
            '(id, execution_id, record_id, field_name, '
            'value_before, value_after, passed, validation_message, '
            'confidence_score) VALUES '
            + ', '.join(values_parts)
        )

        try:
            self.platform_db.execute(sql, params)
            self.platform_db.commit()
        except Exception as e:
            logger.error(f"Bulk detail insert failed: {e}")
            self.platform_db.rollback()

    # ========================================================================
    # Transformation table updates (write-back to trn_* tables)
    # ========================================================================

    def _ensure_columns_exist(self, table_name: str, field_names: set) -> None:
        """
        Auto-create any target columns that don't exist yet on the trn_* table.

        Rule handlers may produce output fields (e.g. entity_name_clean) that
        weren't in the original source data. We add them as TEXT NULL columns
        dynamically so the UPDATE succeeds.
        """
        if not field_names:
            return

        # Fetch existing column names for this table
        result = self.clientdata_db.execute(
            text("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = :tbl
            """),
            {"tbl": table_name},
        )
        existing = {row[0] for row in result}

        missing = field_names - existing
        if not missing:
            return

        for col in missing:
            logger.info(
                f"Auto-adding column \"{col}\" (TEXT) to {table_name} "
                f"for rule transformation output"
            )
            self.clientdata_db.execute(
                text(f'ALTER TABLE "{table_name}" ADD COLUMN "{col}" TEXT NULL')
            )
        self.clientdata_db.commit()

    def _flush_transformation_updates(
        self, table_name: str, updates: List[Tuple[str, str, Any]]
    ) -> None:
        """
        Batch-UPDATE rows in a trn_* table with rule-modified values.

        Each entry in `updates` is (trn_row_id, field_name, new_value).

        Groups updates by row_id so each row gets a single UPDATE with all
        its field SET clauses. Also sets _trn_modified = TRUE, increments
        _trn_rules_applied, and refreshes _trn_updated_at on each affected row.
        """
        if not updates:
            return

        import re
        ident_re = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}$")

        # Group by row_id → { field_name: new_value }
        row_groups: Dict[str, Dict[str, Any]] = {}
        all_fields: set = set()
        for row_id, field_name, new_value in updates:
            if not ident_re.match(field_name):
                logger.warning(
                    f"Skipping transformation update for unsafe field name: {field_name}"
                )
                continue
            row_groups.setdefault(row_id, {})[field_name] = new_value
            all_fields.add(field_name)

        # Auto-create any missing target columns before writing
        self._ensure_columns_exist(table_name, all_fields)

        try:
            for row_id, fields in row_groups.items():
                # Build SET clauses for all fields on this row
                set_clauses = []
                params: Dict[str, Any] = {"row_id": row_id}
                for idx, (field_name, new_value) in enumerate(fields.items()):
                    param_key = f"v{idx}"
                    set_clauses.append(f'"{field_name}" = :{param_key}')
                    params[param_key] = str(new_value) if new_value is not None else None

                set_sql = ", ".join(set_clauses)
                update_sql = text(f"""
                    UPDATE "{table_name}"
                    SET {set_sql},
                        "_trn_modified" = TRUE,
                        "_trn_rules_applied" = "_trn_rules_applied" + 1,
                        "_trn_updated_at" = CURRENT_TIMESTAMP
                    WHERE "_trn_id" = CAST(:row_id AS uuid)
                """)
                self.clientdata_db.execute(update_sql, params)

            self.clientdata_db.commit()
            logger.debug(
                f"Flushed {len(updates)} field updates to {table_name} "
                f"across {len(row_groups)} rows"
            )
        except Exception as e:
            logger.error(f"Transformation update flush failed on {table_name}: {e}")
            self.clientdata_db.rollback()
            raise

    # ========================================================================
    # Client Data DB helpers (read-only)
    # ========================================================================

    def _preload_reference_tables(self, rules: List[Rule]) -> None:
        """
        Pre-load reference tables for lookup-type rules (TRANSFORMATION stage).

        Scans rules for ref_table_lookup / cross_table_lookup types, queries
        the referenced table from Client Data DB once, and injects the data
        into each rule's config as '_preloaded_ref_data' (list of row dicts).

        This avoids N+1 queries during per-row execution.
        """
        ref_tables_cache: Dict[str, List[Dict[str, Any]]] = {}

        for rule in rules:
            rule_def = getattr(rule, '_merged_definition', None) or rule.rule_definition
            if not rule_def or not isinstance(rule_def, dict):
                continue
            rule_type = rule_def.get("type", "")
            if rule_type not in ("ref_table_lookup", "cross_table_lookup"):
                continue

            config = rule_def.get("config", {})
            ref_table_name = config.get("reference_table_name")
            if not ref_table_name:
                continue

            # Load from cache or DB
            if ref_table_name not in ref_tables_cache:
                try:
                    import re as _re
                    if not _re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,62}$', ref_table_name):
                        logger.warning(f"Invalid reference table name: {ref_table_name}")
                        continue
                    result = self.clientdata_db.execute(
                        text(f'SELECT * FROM "{ref_table_name}"')
                    )
                    rows = [dict(r) for r in result.mappings().all()]
                    ref_tables_cache[ref_table_name] = rows
                    logger.info(
                        f"Pre-loaded reference table '{ref_table_name}': {len(rows)} rows"
                    )
                except Exception as e:
                    logger.error(f"Failed to pre-load reference table '{ref_table_name}': {e}")
                    ref_tables_cache[ref_table_name] = []

            # Inject pre-loaded data into the rule's config
            config["_preloaded_ref_data"] = ref_tables_cache[ref_table_name]

    def _get_source_table_info(self, source_table_id: UUID) -> Optional[Dict[str, Any]]:
        """Get source table definition from Client Data DB."""
        try:
            query = text("""
                SELECT id, project_id, table_name, column_definitions,
                       total_columns, row_count, is_active
                FROM source_table_definitions
                WHERE id = :id AND is_active = true
            """)
            result = self.clientdata_db.execute(query, {'id': str(source_table_id)})
            row = result.mappings().first()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting source table info: {e}")
            return None

    def _get_source_columns(self, table_name: str) -> List[str]:
        """Get column names from source table (Client Data DB), excluding internal _src_ columns."""
        try:
            query = text(
                f'SELECT * FROM "{table_name}" LIMIT 1'
            )
            result = self.clientdata_db.execute(query)
            row = result.mappings().first()
            if row:
                return [k for k in row.keys() if not k.startswith('_src_')]
            return []
        except Exception as e:
            logger.error(f"Error getting source columns from {table_name}: {e}")
            return []

    def _count_rows(self, table_name: str) -> int:
        """Count rows in source table (Client Data DB)."""
        try:
            result = self.clientdata_db.execute(
                text(f'SELECT COUNT(*) FROM "{table_name}"')
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"Error counting rows in {table_name}: {e}")
            return 0

    def _read_chunk(
        self, table_name: str, chunk_size: int, offset: int
    ) -> List[Dict[str, Any]]:
        """Read a chunk of rows from source or transformation table (Client Data DB)."""
        try:
            # Determine ordering column: _src_row_num for source, _trn_id for transformation
            if table_name.startswith("trn_"):
                order_col = '"_trn_id"'
            else:
                order_col = '"_src_row_num"'
            query = text(
                f'SELECT * FROM "{table_name}" '
                f'ORDER BY {order_col} '
                f'LIMIT :limit OFFSET :offset'
            )
            result = self.clientdata_db.execute(
                query, {'limit': chunk_size, 'offset': offset}
            )
            return [dict(row) for row in result.mappings().all()]
        except Exception as e:
            logger.error(f"Error reading chunk from {table_name}: {e}")
            return []
