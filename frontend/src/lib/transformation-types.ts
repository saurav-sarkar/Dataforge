// ═══════════════════════════════════════════════════════════════════════════
// DataForge AI — Transformation TypeScript Types
// Derived from backend: schemas/transformation_schemas.py
// Used by: transformation-api.ts, useTransformations.ts, TransformationsPage
// ═══════════════════════════════════════════════════════════════════════════

// ─── Legacy File-Based Request (backward compat) ─────────────────────────

export interface ApplyTransformationRequest {
  file_id: string;
  entity_types?: string[] | null;
  use_project_ruleset?: boolean;
  ruleset_version?: string | null;
  source_file_stage?: 'raw' | 'cleaned';
  skip_quality_calculation?: boolean;
  priority?: number | null;
}

// ─── Legacy File-Based Responses (backward compat) ───────────────────────

export interface TransformationTaskResponse {
  task_id: string;
  file_id: string;
  status: string;
  message: string;
  estimated_duration_seconds: number | null;
}

export interface TransformationStatusResponse {
  task_id: string;
  file_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  progress_percent: number | null;
  current_phase: string | null;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  records_processed: number | null;
  records_modified: number | null;
  rules_applied: number | null;
  quality_improvement: number | null;
  slowest_rule: Record<string, unknown> | null;
  error_message: string | null;
  error_details: Record<string, unknown> | null;
  transformed_file_path: string | null;
}

export interface TransformationDownloadResponse {
  file_id: string;
  original_filename: string;
  transformed_filename: string;
  download_url: string;
  file_size_bytes: number | null;
  transformation_summary: Record<string, unknown> | null;
  expires_at: string;
}

export interface TransformationResultItem {
  execution_id: string;
  execution_timestamp: string;
  status: string;
  records_processed: number | null;
  records_modified: number | null;
  rules_applied: number | null;
  duration_ms: number | null;
  quality_improvement: number | null;
  slowest_rule: Record<string, unknown> | null;
}

export interface TransformationResultsListResponse {
  file_id: string;
  total_executions: number;
  results: TransformationResultItem[];
}

// ═══════════════════════════════════════════════════════════════════════════
// Iteration-Based Types (Source Table → Transformation Table)
// ═══════════════════════════════════════════════════════════════════════════

// ─── Request ─────────────────────────────────────────────────────────────

export interface ApplySourceTableTransformationRequest {
  source_table_id: string;
  project_id: string;
  entity_type?: string;
  entity_type_id?: string | null;
  rule_codes?: string[] | null;
}

// ─── Responses ───────────────────────────────────────────────────────────

export interface TransformationIterationResponse {
  id: string;
  source_table_id: string;
  table_name: string;
  display_name: string | null;
  iteration_number: number;
  previous_iteration_id: string | null;
  row_count: number | null;
  records_modified: number | null;
  rules_applied: number | null;
  quality_score_before: number | null;
  quality_score_after: number | null;
  status: string;
  error_message: string | null;
  is_latest: boolean;
  duration_seconds: number | null;
  created_by: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface TransformationIterationListResponse {
  source_table_id: string;
  iterations: TransformationIterationResponse[];
  total: number;
}

export interface TransformationDataPreviewResponse {
  iteration_id: string;
  table_name: string;
  columns: string[];
  rows: Record<string, unknown>[];
  total_rows: number;
  skip: number;
  limit: number;
}

export interface TransformationIterationTaskResponse {
  task_id: string;
  source_table_id: string;
  status: string;
  message: string;
}

// ─── Ensure Staging ──────────────────────────────────────────────────────

export interface EnsureStagingResponse extends TransformationIterationResponse {}

// ─── Data Modification ──────────────────────────────────────────────────

export interface TransformationUpdateRowsRequest {
  updates: { row_id: string; column: string; value: unknown }[];
}

export interface TransformationUpdateRowsResponse {
  updated: number;
}

export interface TransformationFormatColumnRequest {
  column: string;
  operation: string;
}

export interface TransformationFormatColumnResponse {
  affected: number;
}

// ─── Task Status (Celery polling) ────────────────────────────────────────

export interface TransformationTaskStatus {
  task_id: string;
  status: string;
  progress?: number;
  step?: string;
  records_processed?: number;
  total_rows?: number;
  elapsed_secs?: number;
  estimated_remaining_secs?: number;
  rows_per_sec?: number;
  current_group?: string | null;
  current_group_name?: string | null;
  groups_completed?: number;
  total_groups?: number;
  total_rules?: number;
  rules_in_current_group?: number;
  result?: Record<string, unknown> | null;
  error?: string | null;
}
