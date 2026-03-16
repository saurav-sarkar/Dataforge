// ============================================================================
// DataForge AI — Rule Field Selection API Client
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

export interface RuleRequiredField {
  field_key: string;
  field_label: string;
  current_value: string | string[] | null;
  is_multi: boolean;
}

export interface RuleRequiredFieldsResponse {
  rule_id: string;
  rule_code: string;
  rule_name: string;
  required_fields: RuleRequiredField[];
}

export interface FieldSuggestion {
  field_key: string;
  suggested_column: string | null;
  all_candidates: string[];
  confidence: 'high' | 'medium' | 'low';
}

export interface FieldSuggestionsResponse {
  rule_id: string;
  source_table_id: string;
  suggestions: FieldSuggestion[];
}

export interface RuleFieldSelection {
  id: string;
  project_id: string;
  rule_id: string;
  source_table_id: string;
  field_mappings: Record<string, unknown>;
  is_confirmed: boolean;
  auto_suggestions?: Record<string, unknown> | null;
  created_by?: string | null;
  created_at: string;
  updated_at?: string | null;
}

export interface RuleFieldSelectionCreate {
  project_id: string;
  rule_id: string;
  source_table_id: string;
  field_mappings: Record<string, unknown>;
  is_confirmed: boolean;
}

export interface SourceColumnInfo {
  name: string;
  position?: number | null;
  data_type?: string | null;
}

// ─── API Functions ──────────────────────────────────────────────────────────

export function getRequiredFields(ruleId: string) {
  return request<RuleRequiredFieldsResponse>(
    `/api/v1/rule-field-selections/required-fields/${ruleId}`
  );
}

export function getSuggestions(ruleId: string, sourceTableId: string) {
  return request<FieldSuggestionsResponse>(
    `/api/v1/rule-field-selections/suggestions?rule_id=${ruleId}&source_table_id=${sourceTableId}`
  );
}

export function listSelections(projectId: string, sourceTableId: string) {
  return request<RuleFieldSelection[]>(
    `/api/v1/rule-field-selections/${projectId}/${sourceTableId}`
  );
}

export function upsertSelection(body: RuleFieldSelectionCreate) {
  return request<RuleFieldSelection>(
    `/api/v1/rule-field-selections/`,
    { method: 'PUT', body: JSON.stringify(body) }
  );
}

export function getSourceColumns(sourceTableId: string) {
  return request<SourceColumnInfo[]>(
    `/api/v1/rule-field-selections/source-columns/${sourceTableId}`
  );
}
