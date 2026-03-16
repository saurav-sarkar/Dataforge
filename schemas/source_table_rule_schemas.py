"""
Source Table Rule Execution Schemas

Pydantic request/response models for triggering and monitoring
rule execution against source tables.

Rules execute in logical groups (by category display_order).
Within each group, rules run in execution_order.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID


class SourceTableRuleExecutionRequest(BaseModel):
    """Request to execute rules on a source table (user-triggered)."""
    source_table_id: UUID = Field(..., description="UUID of source_table_definitions record")
    project_id: UUID = Field(..., description="Project for rule overrides")
    entity_type: str = Field(
        default="CUSTOMER",
        description="Entity type filter (CUSTOMER, SUPPLIER, EMPLOYEE, CONTACT, ADDRESS)"
    )
    rule_codes: Optional[List[str]] = Field(
        None,
        description="Specific rule codes to execute. If None, executes all applicable rules (Play All)."
    )
    execution_mode: str = Field(
        default="QUALIFICATION",
        description=(
            "QUALIFICATION = read-only analysis (detect issues, no data changes). "
            "TRANSFORMATION = write-back mode (apply rule fixes to the target transformation table)."
        ),
    )
    target_table_name: Optional[str] = Field(
        None,
        description="Physical trn_* table name. Required when execution_mode=TRANSFORMATION.",
    )
    pipeline_stage: Optional[str] = Field(
        None,
        description=(
            "CLEANSING = rules for CleansingPage (formatting, cleanup). "
            "TRANSFORMATION = rules for TransformationsPage (lookups, calculations, concat). "
            "If None, defaults to CLEANSING for backwards compatibility."
        ),
    )
    executed_by: Optional[str] = Field(None, max_length=255)


class SourceTableRuleExecutionResponse(BaseModel):
    """Response after queuing rule execution task."""
    task_id: str = Field(..., description="Celery task ID for polling progress")
    run_id: Optional[str] = Field(None, description="Execution run ID (use for retry if execution fails)")
    status: str = Field(default="QUEUED", description="ACCEPTED | QUEUED | RETRYING")
    source_table_id: str
    project_id: str
    entity_type: str
    rule_codes: Optional[List[str]] = None
    # Queue feedback
    active_executions: int = Field(0, description="Currently running execution tasks")
    max_concurrent: int = Field(2, description="Max concurrent executions (system setting)")
    queue_position: int = Field(0, description="Position in queue (0 = starting immediately)")


class SourceTableRuleExecutionStatus(BaseModel):
    """
    Rich progress response for polling.

    Frontend should poll GET /status/{task_id} every 1-2 seconds.
    Fields give the frontend everything needed for a live progress bar:
      - progress (0-100)
      - records_processed / total_rows  (e.g. "2,450 / 10,000")
      - elapsed_secs / estimated_remaining_secs
      - rows_per_sec (throughput)
      - current_group / current_group_name / groups_completed / total_groups
    """
    task_id: str
    state: str = Field(..., description="PENDING | PROGRESS | SUCCESS | FAILURE")

    # ── Core counters ──────────────────────────────────────────────────
    progress: int = Field(0, ge=0, le=100, description="Overall % complete")
    records_processed: int = Field(0, description="Rows processed so far")
    total_rows: int = Field(0, description="Total rows in source table")

    # ── Timing ─────────────────────────────────────────────────────────
    elapsed_secs: int = Field(0, description="Wall-clock seconds since start")
    estimated_remaining_secs: int = Field(
        0, description="Estimated seconds until completion"
    )
    rows_per_sec: float = Field(
        0.0, description="Current throughput (rows/sec)"
    )

    # ── Group info ─────────────────────────────────────────────────────
    current_group: Optional[str] = Field(
        None, description="Category code of the group currently executing"
    )
    current_group_name: Optional[str] = Field(
        None, description="Display name of the group currently executing"
    )
    groups_completed: int = Field(0, description="Number of groups finished")
    total_groups: int = Field(0, description="Total number of groups")
    total_rules: int = Field(0, description="Total number of rules being executed")
    rules_in_current_group: int = Field(
        0, description="Number of rules in the group currently executing"
    )

    # ── Step label ─────────────────────────────────────────────────────
    step: Optional[str] = Field(
        None,
        description=(
            "Human-readable step label: 'initializing', 'counting_rows', "
            "'Running Entity Name rules (Group 1/5)', 'completed'"
        )
    )

    # ── Terminal states ────────────────────────────────────────────────
    result: Optional[Dict[str, Any]] = Field(
        None, description="Full result dict when state=SUCCESS"
    )
    error: Optional[str] = Field(
        None, description="Error message when state=FAILURE"
    )


# ============================================================================
# Execution Summary — per rule
# ============================================================================

class ExecutionSummaryItem(BaseModel):
    """Summary for a single rule's execution."""
    execution_id: str
    rule_id: str
    rule_code: str
    rule_name: str
    records_processed: int = 0
    records_passed: int = 0
    records_failed: int = 0
    records_modified: int = 0


# ============================================================================
# Execution Summary — per group (category)
# ============================================================================

class GroupExecutionItem(BaseModel):
    """Summary for a single rule within a group."""
    rule_code: str
    rule_name: str
    records_processed: int = 0
    records_passed: int = 0
    records_failed: int = 0
    records_modified: int = 0


class GroupExecutionSummary(BaseModel):
    """Summary for one logical rule group (category)."""
    group_code: str = Field(..., description="Category code, e.g. DC_ENTITY_NAME")
    group_name: str = Field(..., description="Category display name")
    display_order: int = 0
    rules_count: int = 0
    rows_processed: int = 0
    duration_ms: int = 0
    executions: List[GroupExecutionItem] = []


# ============================================================================
# Full execution summary (top-level response)
# ============================================================================

class SourceTableExecutionSummary(BaseModel):
    """Full execution summary for a source table with group breakdown."""
    source_table_id: str
    table_name: str
    total_rows: int
    rows_processed: int
    rules_executed: int
    groups_executed: int = 0
    groups: List[GroupExecutionSummary] = []
    executions: List[ExecutionSummaryItem] = []
    duration_ms: int = 0
    success: bool = True


class SourceTableExecutionHistoryResponse(BaseModel):
    """Execution history for a source table."""
    source_table_id: str
    executions: List[Dict[str, Any]] = []
    total: int = 0


# ============================================================================
# Execution Detail Records (paginated)
# ============================================================================

class ExecutionDetailResponse(BaseModel):
    """Paginated detail records for a single rule execution."""
    execution_id: str
    details: List[Dict[str, Any]] = []
    total: int = 0


# ============================================================================
# Queue Status
# ============================================================================

class QueueStatusResponse(BaseModel):
    """Current rule execution queue status."""
    active_executions: int = Field(0, description="Number of currently running executions")
    max_concurrent: int = Field(2, description="Max concurrent executions (from system settings)")
    available_slots: int = Field(0, description="Available slots for new executions")


# ============================================================================
# Execution Run schemas (run-level history + retry support)
# ============================================================================

class RunListResponse(BaseModel):
    """List of execution runs for a source table."""
    source_table_id: str
    runs: List[Dict[str, Any]] = []
    total: int = 0


class RunDetailResponse(BaseModel):
    """Full detail for one execution run with per-rule breakdowns."""
    run: Dict[str, Any] = Field(..., description="Run record with status, progress, timestamps")
    executions: List[Dict[str, Any]] = Field(
        default=[], description="Per-rule execution records with rule_code/rule_name"
    )


# ============================================================================
# Column-level Summary (aggregated from rule_execution_details)
# ============================================================================

class ColumnRuleSummary(BaseModel):
    """Per-column aggregated pass/fail counts from a completed run."""
    field_name: str
    total_records: int = 0
    failed_count: int = 0
    passed_count: int = 0
    pass_rate: float = Field(0.0, description="0-100 percentage")
    rules_applied: int = 0
    rules_with_failures: int = 0


class ColumnSummaryResponse(BaseModel):
    """Column-level summary for one execution run."""
    run_id: str
    columns: List[ColumnRuleSummary] = []
    total_columns_with_rules: int = 0


# ============================================================================
# Column Rule Detail (per-rule breakdown for one column)
# ============================================================================

class ColumnRuleItem(BaseModel):
    """Per-rule breakdown for one column in a run."""
    execution_id: str
    rule_code: str
    rule_name: str
    rule_description: str = ""
    category_name: str = ""
    records_processed: int = 0
    records_passed: int = 0
    records_failed: int = 0
    records_modified: int = 0
    execution_status: str = ""
    failure_details: List[Dict[str, Any]] = Field(
        default=[], description="Top failure records (record_id, value_before, value_after, message)"
    )


class ColumnRuleDetailResponse(BaseModel):
    """Per-rule detail for one column in a run."""
    run_id: str
    field_name: str
    rules: List[ColumnRuleItem] = []
    total_rules: int = 0
