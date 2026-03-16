/**
 * TypeScript types for Qualification & Profiling system.
 */

export type QualificationDecision =
  | 'BLOCKED'
  | 'READY_FOR_LOAD'
  | 'READY_WITH_FIXES'
  | 'REVIEW'
  | 'EXCEPTION_APPROVED';

export const LOAD_METHODS = [
  { value: 'REST_API', label: 'REST API' },
  { value: 'FBDI', label: 'FBDI' },
  { value: 'HDL', label: 'HDL' },
  { value: 'ADFDI', label: 'ADFdi' },
  { value: 'SOAP', label: 'SOAP' },
] as const;

export interface QualificationRule {
  id: string;
  entity_type_id: string;
  load_method: string;
  dimension_code: string;
  dimension_name: string;
  weight: number;
  is_active: boolean;
  is_stub: boolean;
  config: Record<string, any>;
  description: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface QualificationRuleCreate {
  entity_type_id: string;
  load_method?: string;
  dimension_code: string;
  dimension_name: string;
  weight: number;
  is_active?: boolean;
  is_stub?: boolean;
  config?: Record<string, any>;
  description?: string;
  version?: number;
}

export interface QualificationRuleUpdate {
  dimension_name?: string;
  weight?: number;
  is_active?: boolean;
  is_stub?: boolean;
  config?: Record<string, any>;
  description?: string;
}

export interface ColumnProfile {
  col_name: string;
  dtype_inferred: string | null;
  null_count: number;
  null_pct: number;
  distinct_count: number;
  distinct_pct: number;
  min_length: number;
  max_length: number;
  avg_length: number;
  special_char_count: number;
  special_char_pct: number;
  multiline_count: number;
  multiline_pct: number;
  comma_in_cell_count: number;
  comma_in_cell_pct: number;
  top_values: { val: string; count: number }[];
}

export interface QualificationProfile {
  id: string;
  file_id: string;
  entity_type_id: string | null;
  project_id: string;
  profiling_status: string;
  profiling_started_at: string | null;
  profiling_completed_at: string | null;
  profiling_duration_ms: number | null;
  profiling_error: string | null;
  celery_task_id: string | null;
  row_count: number | null;
  column_count: number | null;
  file_encoding: string | null;
  has_header: boolean | null;
  delimiter: string | null;
  column_profiles: ColumnProfile[];
  total_null_pct: number | null;
  total_duplicate_pct: number | null;
  total_duplicate_rows: number | null;
  special_char_pct: number | null;
  multiline_pct: number | null;
  comma_in_cell_pct: number | null;
  empty_column_count: number | null;
  malformed_row_count: number | null;
  row_shift_count: number | null;
  encoding_errors: number | null;
  created_at: string;
  updated_at: string;
}

export interface HardBlock {
  dimension: string;
  rule: string;
  threshold: number;
  actual: number;
  message: string;
}

export interface ConfidencePenalty {
  type: string;
  impact: number;
  reason: string;
}

export interface QualificationScore {
  id: string;
  file_id: string;
  profile_id: string;
  entity_type_id: string;
  project_id: string;
  d1_structural_integrity: number | null;
  d2_mandatory_completeness: number | null;
  d3_domain_validity: number | null;
  d4_reference_validity: number | null;
  d5_uniqueness_duplicates: number | null;
  d6_mapping_coverage: number | null;
  d7_date_effectivity: number | null;
  d8_business_rule_compliance: number | null;
  dimension_details: Record<string, any>;
  readiness_score: number | null;
  confidence_score: number | null;
  decision: QualificationDecision;
  decision_reason: string | null;
  hard_blocks: HardBlock[];
  confidence_penalties: ConfidencePenalty[];
  weights_snapshot: Record<string, number>;
  recommended_actions: string[];
  issues_created_count: number;
  issue_ids: string[];
  scored_at: string | null;
  // Decision Override
  decision_override: string | null;
  decision_override_reason: string | null;
  decision_overridden_by: string | null;
  decision_overridden_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DecisionOverrideRequest {
  decision: string;
  reason: string;
}

export interface QualifyFileRequest {
  file_id: string;
  entity_type_id?: string;
  project_id?: string;
  load_method?: string;
}

export interface QualifyFileResponse {
  task_id: string;
  file_id: string;
  status: string;
}

export interface TaskStatusResponse {
  task_id: string;
  status: string;
  progress: number | null;
  step: string | null;
  result: Record<string, any> | null;
  error: string | null;
}

export interface QualificationSummary {
  project_id: string;
  total_files: number;
  qualified_files: number;
  avg_readiness: number | null;
  blocked_count: number;
  ready_for_load_count: number;
  ready_with_fixes_count: number;
  pending_count: number;
}

export interface ScoreListResponse {
  items: QualificationScore[];
  total: number;
  skip: number;
  limit: number;
}

export interface CloneRulesRequest {
  source_entity_id: string;
  target_entity_id: string;
  target_load_method?: string;
}

export interface WeightValidation {
  entity_type_id: string;
  total_weight: number;
  is_valid: boolean;
  active_dimensions: number;
  stub_dimensions: number;
  dimensions: { dimension_code: string; weight: number; is_stub: boolean }[];
}
