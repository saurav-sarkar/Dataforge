// ═══════════════════════════════════════════════════════════
// Load Orchestration Types — Phase 6
// Entity-wise sequenced loading with dependency resolution
// ═══════════════════════════════════════════════════════════

export interface LoadSequenceEntity {
  endpoint_id: string
  endpoint_code?: string
  endpoint_name: string
  entity_name: string
  load_table_id: string | null
  load_table_name: string | null
  load_sequence: number
  depends_on_endpoint_id: string | null
  dependency_type: string | null
  rest_parent_endpoint_id?: string | null
  rest_parent_id_field?: string | null
  mapping_id?: string | null
  mapping_approved?: boolean
  sign_off_status?: string
  pending_records: number
  total_records: number
  is_parent?: boolean
}

export interface LoadOrchestrationRequest {
  project_id: string
  entity_ids?: string[]
  execution_mode: 'serial' | 'parallel'
  batch_size?: number
  dry_run?: boolean
  skip_approval_check?: boolean
}

export type OrchestrationStatus =
  | 'pending' | 'queued' | 'running' | 'completed' | 'completed_with_errors' | 'failed' | 'cancelled'

export interface EntityExecutionStatus {
  endpoint_id: string
  endpoint_name: string
  status: string
  execution_id?: string
  records_processed?: number
  records_succeeded?: number
  records_failed?: number
  total_records?: number
  level?: number
  error?: string
  error_message?: string
  started_at?: string
  completed_at?: string
}

export interface LevelSummary {
  level: number
  endpoints: string[]
  total_records: number
}

export interface LoadOrchestrationResponse {
  orchestration_id: string
  project_id: string
  total_entities: number
  total_levels?: number
  sequence: LoadSequenceEntity[]
  levels_summary?: LevelSummary[]
  status: OrchestrationStatus
  celery_task_id?: string
  dry_run?: boolean
}

export interface OrchestrationStatusResponse {
  orchestration_id: string
  project_id?: string | null
  status: string
  total_entities?: number
  total_levels?: number
  current_level?: number
  completed_entities?: number
  failed_entities?: number
  entity_statuses?: EntityExecutionStatus[]
  started_at?: string | null
  completed_at?: string | null
  error?: string | null
  message?: string | null
}

export interface LoadSequenceResponse {
  project_id: string
  entities: LoadSequenceEntity[]
  total: number
}
