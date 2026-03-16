// ═══════════════════════════════════════════════════════════
// Mapping Execution Types
// Mirrors: schemas/mapping_execution_schemas.py
// ═══════════════════════════════════════════════════════════

export type MappingExecutionStatus =
  | 'pending' | 'queued' | 'running' | 'paused'
  | 'completed' | 'completed_with_errors' | 'failed' | 'cancelled'

export type RecordExecutionStatus =
  | 'pending' | 'transforming' | 'validating' | 'transformed' | 'skipped' | 'failed'

export type ExecutionMode = 'full' | 'incremental' | 'retry_failed' | 'preview'

export type ErrorSeverity = 'warning' | 'error' | 'critical'

export type ErrorCategory =
  | 'transform_error' | 'lookup_error' | 'validation_error'
  | 'data_type_error' | 'required_field_missing' | 'reference_not_found'
  | 'constraint_violation' | 'system_error'

// ─── Requests ────────────────────────────────────────────

export interface ExecuteMappingRequest {
  mapping_id: string
  mapping_version_id?: string
  execution_name?: string
  execution_mode?: ExecutionMode
  source_filter?: Record<string, unknown>
  source_record_ids?: string[]
  batch_size?: number
  max_errors_before_abort?: number
  validate_only?: boolean
  skip_lookups?: boolean
  dry_run?: boolean
}

export interface PreviewMappingRequest {
  mapping_id: string
  mapping_version_id?: string
  sample_size?: number
  source_record_ids?: string[]
  include_lookup_results?: boolean
}

export interface ValidateMappingRequest {
  mapping_id: string
  mapping_version_id?: string
  validation_level?: string
  sample_size?: number
}

export interface CancelExecutionRequest {
  reason?: string
}

export interface ResolveErrorRequest {
  resolution_action: string
  resolution_notes?: string
}

// ─── Responses ───────────────────────────────────────────

export interface StartExecutionResponse {
  success: boolean
  execution_id: string
  celery_task_id?: string
  status: MappingExecutionStatus
  message: string
  source_table: string
  load_table: string
  estimated_records?: number
}

export interface MappingExecutionResponse {
  id: string
  mapping_id: string
  mapping_version_id?: string
  project_id: string
  source_table_id: string
  load_table_id: string
  execution_name?: string
  execution_code?: string
  batch_id?: string
  celery_task_id?: string
  status: MappingExecutionStatus
  status_message?: string
  execution_mode: string
  /** Physical table name data was read from (may be trn_* table if transformation exists) */
  effective_source_table?: string
  total_source_records?: number
  records_processed: number
  records_transformed: number
  records_skipped: number
  records_failed: number
  progress_percent: number
  current_batch: number
  total_batches?: number
  queued_at?: string
  started_at?: string
  completed_at?: string
  duration_seconds?: number
  estimated_completion?: string
  records_per_second?: number
  avg_transform_time_ms?: number
  avg_lookup_time_ms?: number
  error_summary?: Record<string, unknown>
  last_error?: string
  error_categories?: Record<string, number>
  output_load_table?: string
  output_row_count?: number
  initiated_by?: string
  initiated_by_email?: string
  cancelled_by?: string
  cancelled_at?: string
  cancellation_reason?: string
  created_at: string
  updated_at: string
}

export interface ExecutionProgressResponse {
  execution_id: string
  status: MappingExecutionStatus
  status_message?: string
  /** Physical table name data is being read from (trn_* or src_*) */
  effective_source_table?: string
  total_source_records?: number
  records_processed: number
  records_transformed: number
  records_skipped: number
  records_failed: number
  progress_percent: number
  current_batch: number
  total_batches?: number
  started_at?: string
  estimated_completion?: string
  duration_seconds?: number
  records_per_second?: number
}

export interface ExecutionSummaryResponse {
  execution_id: string
  mapping_id: string
  mapping_name: string
  status: MappingExecutionStatus
  total_source_records: number
  records_transformed: number
  records_skipped: number
  records_failed: number
  success_rate: number
  started_at?: string
  completed_at?: string
  duration_seconds?: number
  records_per_second?: number
  avg_transform_time_ms?: number
  error_count: number
  error_categories?: Record<string, number>
  output_load_table?: string
  output_row_count?: number
}

export interface MappingExecutionRecordResponse {
  id: string
  execution_id: string
  source_table_name: string
  source_record_id?: string
  source_row_number?: number
  status: RecordExecutionStatus
  status_message?: string
  batch_number?: number
  processing_order?: number
  source_data?: Record<string, unknown>
  transformed_data?: Record<string, unknown>
  lookup_results?: Record<string, unknown>
  load_table_name?: string
  load_record_id?: string
  validation_passed?: boolean
  validation_warnings?: Record<string, unknown>
  validation_errors?: Record<string, unknown>
  transform_duration_ms?: number
  lookup_duration_ms?: number
  error_count: number
  has_errors: boolean
  created_at: string
}

export interface MappingExecutionErrorResponse {
  id: string
  execution_id: string
  record_id?: string
  error_category: string
  error_code?: string
  error_severity: string
  error_message: string
  error_detail?: string
  error_hint?: string
  source_field?: string
  target_field?: string
  source_value?: string
  source_row_number?: number
  batch_number?: number
  transform_rule_name?: string
  lookup_table?: string
  lookup_key?: string
  is_resolved: boolean
  resolved_by?: string
  resolved_at?: string
  resolution_notes?: string
  resolution_action?: string
  occurred_at: string
}

export interface ExecutionErrorSummary {
  execution_id: string
  total_errors: number
  unresolved_errors: number
  resolved_errors: number
  by_category: Record<string, number>
  by_severity: Record<string, number>
  by_field: Record<string, number>
  most_common_errors: Record<string, unknown>[]
}

export interface PreviewTransformResult {
  source_row_number: number
  source_record_id?: string
  source_data: Record<string, unknown>
  transformed_data: Record<string, unknown>
  lookup_results?: Record<string, unknown>
  applied_transforms?: Record<string, unknown>[]
  applied_defaults?: Record<string, unknown>
  validation_passed: boolean
  validation_warnings?: string[]
  validation_errors?: string[]
  transform_duration_ms?: number
}

export interface PreviewMappingResponse {
  mapping_id: string
  mapping_name: string
  source_table_name: string
  load_table_name: string
  sample_count: number
  successful_transforms: number
  failed_transforms: number
  results: PreviewTransformResult[]
  field_coverage: Record<string, number>
  unmapped_source_fields: string[]
  unmapped_required_targets: string[]
  warnings?: string[]
}

export interface ValidationResult {
  check_name: string
  check_type: string
  passed: boolean
  severity: string
  message: string
  details?: Record<string, unknown>
  affected_records?: number
  sample_values?: unknown[]
}

export interface ValidateMappingResponse {
  mapping_id: string
  mapping_name: string
  is_valid: boolean
  validation_level: string
  checks_performed: number
  checks_passed: number
  checks_failed: number
  results: ValidationResult[]
  schema_validation: Record<string, unknown>
  data_validation: Record<string, unknown>
  reference_validation: Record<string, unknown>
  recommendations?: string[]
}

// ─── Paginated Responses ─────────────────────────────────

export interface ExecutionListResponse {
  items: MappingExecutionResponse[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface ExecutionRecordListResponse {
  items: MappingExecutionRecordResponse[]
  total: number
  page: number
  page_size: number
  pages: number
  by_status: Record<string, number>
}

export interface ExecutionErrorListResponse {
  items: MappingExecutionErrorResponse[]
  total: number
  page: number
  page_size: number
  pages: number
  by_category: Record<string, number>
  by_severity: Record<string, number>
  unresolved_count: number
}
