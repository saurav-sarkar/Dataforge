// ═══════════════════════════════════════════════════════════
// AI Mapping Types — TypeScript interfaces matching backend Pydantic schemas
// schemas/ai_mapping_schemas.py + suggestion_lifecycle_schemas.py + mapping_quality_schemas.py
// ═══════════════════════════════════════════════════════════

// ─── Suggestion ─────────────────────────────────────────────

export interface MappingAISuggestion {
  id: string
  mapping_id: string
  batch_id: string
  target_field_name: string
  target_field_type: string | null
  is_required: boolean
  suggested_source_field: string | null
  suggested_source_fields: Record<string, unknown> | null
  mapping_type: string
  transformation_rule: Record<string, unknown> | null
  lookup_config: Record<string, unknown> | null
  constant_value: string | null
  confidence: number
  reasoning: string
  suggestion_source: string // 'thesaurus' | 'ai'
  ai_model_used: string | null
  status: string // 'pending' | 'accepted' | 'rejected' | 'modified'
  accepted_by: string | null
  accepted_at: string | null
  rejected_by: string | null
  rejected_at: string | null
  rejection_reason: string | null
  created_at: string | null
  updated_at: string | null
}

// ─── Suggest (generate) ─────────────────────────────────────

export interface AISuggestRequest {
  target_fields?: string[]
  model?: string
  include_low_confidence?: boolean
}

export interface AISuggestResponse {
  batch_id: string
  mapping_id: string
  total_suggestions: number
  suggestions: Record<string, unknown>[]
  unmapped_source_fields: string[]
  unmapped_target_fields: string[]
  message?: string
}

// ─── List suggestions ───────────────────────────────────────

export interface AISuggestionListResponse {
  mapping_id: string
  total: number
  suggestions: MappingAISuggestion[]
}

// ─── Accept ─────────────────────────────────────────────────

export interface SuggestionAcceptResponse {
  suggestion_id: string
  status: string
  field_mapping_id: string
  rule_id: string
  rule_code: string
  mapping_completeness: Record<string, unknown>
}

// ─── Reject ─────────────────────────────────────────────────

export interface SuggestionRejectResponse {
  suggestion_id: string
  status: string
  rejected_at: string
}

// ─── Modify ─────────────────────────────────────────────────

export interface SuggestionModifyRequest {
  source_field_name?: string
  mapping_type?: string
  transformation_rule?: Record<string, unknown>
  lookup_config?: Record<string, unknown>
  constant_value?: string
}

export interface SuggestionModifyResponse {
  suggestion_id: string
  status: string
  field_mapping_id: string
  rule_id: string
  rule_code: string
  modifications_applied: string[]
  mapping_completeness: Record<string, unknown>
}

// ─── Bulk Accept ────────────────────────────────────────────

export interface BulkAcceptRequest {
  suggestion_ids?: string[]
  batch_id?: string
  min_confidence?: number
}

export interface BulkAcceptResultItem {
  suggestion_id: string
  status: string
  field_mapping_id: string | null
  rule_id: string | null
  rule_code: string | null
  error: string | null
}

export interface BulkAcceptResponse {
  mapping_id: string
  total_processed: number
  accepted: number
  failed: number
  results: BulkAcceptResultItem[]
  mapping_completeness: Record<string, unknown>
}

// ─── Bulk Suggest (Celery async) ────────────────────────────

export interface BulkSuggestRequest {
  model?: string
  include_low_confidence?: boolean
  batch_size?: number
}

export interface BulkSuggestTaskResponse {
  task_id: string
  mapping_id: string
  total_target_fields: number
  status: string
}

export interface BulkSuggestStatusResponse {
  task_id: string
  state: string
  current: number
  total: number
  percent: number
  result?: Record<string, unknown>
  error?: string
}

// ─── Transform Generation ───────────────────────────────────

export interface TransformGenerateRequest {
  source_field: string
  target_field: string
  source_type?: string
  target_type?: string
  sample_data: string[]
}

export interface TransformGenerateResponse {
  transformation_rule: Record<string, unknown>
  transform_type: string
  confidence: number
  reasoning: string
  validated: boolean
  sample_results?: Record<string, unknown>[]
  used_ai: boolean
}

// ─── Reference Resolution ───────────────────────────────────

export interface ReferenceResolveRequest {
  target_field_name: string
  target_field_type?: string
  mapping_id: string
}

export interface ReferenceResolveResponse {
  lookup_config: Record<string, unknown> | null
  reference_table_name: string | null
  confidence: number
  reasoning: string
  used_ai: boolean
  candidates_evaluated: number
}

// ─── Quality Score ──────────────────────────────────────────

export interface QualityDimension {
  code: string
  name: string
  score: number
  weight: number
  weighted_contribution: number
  detail: string
  numerator: number
  denominator: number
}

export interface MappingQualityScoreResponse {
  mapping_id: string
  mapping_name: string
  mapping_status: string
  overall_score: number
  grade: string
  ready_for_approval: boolean
  dimensions: Record<string, QualityDimension>
  total_fields: number
  mapped_fields: number
  required_fields: number
  computed_at: string
}
