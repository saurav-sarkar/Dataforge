// ============================================================================
// DataForge AI — Source Table Rule Execution API Client
// ============================================================================

const API_BASE = import.meta.env.VITE_API_URL ?? '';
const TOKEN_KEY = 'df_access_token';

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(TOKEN_KEY) ?? '';
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...options,
    headers: { ...getAuthHeaders(), ...((options.headers as Record<string, string>) ?? {}) },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ─── Types ──────────────────────────────────────────────────────────────────

export interface RuleExecutionRequest {
  source_table_id: string;
  project_id: string;
  entity_type: string;
  rule_codes?: string[] | null;
  executed_by?: string | null;
  execution_mode?: 'QUALIFICATION' | 'TRANSFORMATION';
  target_table_name?: string | null;
  pipeline_stage?: 'CLEANSING' | 'TRANSFORMATION' | null;
}

export interface RuleExecutionResponse {
  task_id: string;
  run_id?: string | null;
  status: string;
  source_table_id: string;
  project_id: string;
  entity_type: string;
  rule_codes?: string[] | null;
  active_executions: number;
  max_concurrent: number;
  queue_position: number;
}

export interface RuleExecutionStatus {
  task_id: string;
  state: string;
  progress: number;
  records_processed: number;
  total_rows: number;
  elapsed_secs: number;
  estimated_remaining_secs: number;
  rows_per_sec: number;
  current_group?: string | null;
  current_group_name?: string | null;
  groups_completed: number;
  total_groups: number;
  total_rules: number;
  rules_in_current_group: number;
  step?: string | null;
  result?: Record<string, unknown> | null;
  error?: string | null;
}

export interface QueueStatus {
  active_executions: number;
  max_concurrent: number;
  available_slots: number;
}

export interface ExecutionRun {
  id: string;
  source_table_id: string;
  project_id: string;
  entity_type: string;
  rule_codes?: string[] | null;
  executed_by?: string | null;
  status: string;
  error_message?: string | null;
  total_groups: number;
  groups_completed: number;
  total_rules: number;
  total_rows: number;
  duration_ms?: number | null;
  celery_task_id?: string | null;
  retry_count: number;
  retry_of_run_id?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at?: string | null;
}

export interface RunListResponse {
  source_table_id: string;
  runs: ExecutionRun[];
  total: number;
}

export interface RunDetailResponse {
  run: ExecutionRun;
  executions: RunExecution[];
}

export interface RunExecution {
  id: string;
  run_id?: string | null;
  rule_id: string;
  rule_code?: string;
  rule_name?: string;
  group_code?: string | null;
  records_processed: number;
  records_passed: number;
  records_failed: number;
  records_modified: number;
  execution_status?: string | null;
  execution_duration_ms?: number | null;
}

// ─── Column Summary Types ───────────────────────────────────────────────────

export interface ColumnRuleSummary {
  field_name: string;
  total_records: number;
  failed_count: number;
  passed_count: number;
  pass_rate: number;
  rules_applied: number;
  rules_with_failures: number;
}

export interface ColumnSummaryResponse {
  run_id: string;
  columns: ColumnRuleSummary[];
  total_columns_with_rules: number;
}

// ─── Column Rule Detail Types ───────────────────────────────────────────────

export interface ColumnRuleItem {
  execution_id: string;
  rule_code: string;
  rule_name: string;
  rule_description: string;
  category_name: string;
  records_processed: number;
  records_passed: number;
  records_failed: number;
  records_modified: number;
  execution_status: string;
  failure_details: {
    record_id?: string;
    value_before?: string | null;
    value_after?: string | null;
    validation_message?: string | null;
  }[];
}

export interface ColumnRuleDetailResponse {
  run_id: string;
  field_name: string;
  rules: ColumnRuleItem[];
  total_rules: number;
}

// ─── Execution Detail Types (per-row before/after) ──────────────────────────

export interface ExecutionDetailRecord {
  id: string;
  execution_id: string;
  record_id: string | null;
  field_name: string | null;
  value_before: string | null;
  value_after: string | null;
  passed: boolean | null;
  validation_message: string | null;
  confidence_score: number | null;
  created_at: string | null;
}

export interface ExecutionDetailResponse {
  execution_id: string;
  details: ExecutionDetailRecord[];
  total: number;
}

// ─── Auto-Issue Creation Types ──────────────────────────────────────────────

export interface CreateIssuesFromRunResponse {
  issues_created: number;
  issue_ids: string[];
  skipped_healthy: number;
  skipped_duplicate: number;
}

// ─── API Client ─────────────────────────────────────────────────────────────

export const sourceTableRulesApi = {
  execute: (req: RuleExecutionRequest) =>
    request<RuleExecutionResponse>('/api/v1/source-table-rules/execute', {
      method: 'POST',
      body: JSON.stringify(req),
    }),

  retry: (runId: string) =>
    request<RuleExecutionResponse>(`/api/v1/source-table-rules/retry/${runId}`, {
      method: 'POST',
    }),

  getStatus: (taskId: string) =>
    request<RuleExecutionStatus>(`/api/v1/source-table-rules/status/${taskId}`),

  getQueueStatus: () =>
    request<QueueStatus>('/api/v1/source-table-rules/queue-status'),

  getRuns: (sourceTableId: string, skip = 0, limit = 20) => {
    const qs = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    return request<RunListResponse>(`/api/v1/source-table-rules/runs/${sourceTableId}?${qs}`);
  },

  getRunDetail: (runId: string) =>
    request<RunDetailResponse>(`/api/v1/source-table-rules/runs/${runId}/detail`),

  getColumnSummary: (runId: string) =>
    request<ColumnSummaryResponse>(`/api/v1/source-table-rules/runs/${runId}/column-summary`),

  getColumnRules: (runId: string, fieldName: string) =>
    request<ColumnRuleDetailResponse>(
      `/api/v1/source-table-rules/runs/${runId}/column/${encodeURIComponent(fieldName)}/rules`
    ),

  getExecutionDetails: (executionId: string, passed?: boolean, skip = 0, limit = 500) => {
    const qs = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (passed !== undefined) qs.set('passed', String(passed));
    return request<ExecutionDetailResponse>(
      `/api/v1/source-table-rules/executions/${executionId}/details?${qs}`
    );
  },

  createIssuesFromRun: (runId: string, createdBy: string) => {
    const qs = new URLSearchParams({ created_by: createdBy });
    return request<CreateIssuesFromRunResponse>(
      `/api/v1/source-table-rules/runs/${runId}/create-issues?${qs}`,
      { method: 'POST' },
    );
  },
};
