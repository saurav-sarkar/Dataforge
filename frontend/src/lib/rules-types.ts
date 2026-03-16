// ============================================================================
// DataForge AI — Rules Engine Type Definitions
// Global Rules Catalog, Categories, Scopes
// ============================================================================

// ─── Enums ──────────────────────────────────────────────────────────────────

export type RuleStatus = 'DRAFT' | 'ACTIVE' | 'PAUSED' | 'INACTIVE' | 'REVIEW' | 'DEPRECATED';
export type RuleType = 'REGEX' | 'FUNCTION' | 'VALIDATION' | 'TRANSFORMATION' | 'LOOKUP' | 'API' | 'SQL' | 'PYTHON' | 'COMPOSITE';
export type ScopeType = 'GLOBAL' | 'COUNTRY' | 'REGION' | 'OPCO';

export const RULE_STATUS_CONFIG: Record<RuleStatus, { label: string; color: string }> = {
  DRAFT:      { label: 'Draft',      color: '#9e9e9e' },
  ACTIVE:     { label: 'Active',     color: '#4caf50' },
  PAUSED:     { label: 'Paused',     color: '#ff9800' },
  INACTIVE:   { label: 'Inactive',   color: '#607d8b' },
  REVIEW:     { label: 'Review',     color: '#2196f3' },
  DEPRECATED: { label: 'Deprecated', color: '#795548' },
};

export const RULE_TYPE_CONFIG: Record<RuleType, { label: string; color: string }> = {
  REGEX:          { label: 'Regex',          color: '#e91e63' },
  FUNCTION:       { label: 'Function',       color: '#9c27b0' },
  VALIDATION:     { label: 'Validation',     color: '#2196f3' },
  TRANSFORMATION: { label: 'Transform',      color: '#ff9800' },
  LOOKUP:         { label: 'Lookup',         color: '#00bcd4' },
  API:            { label: 'API',            color: '#4caf50' },
  SQL:            { label: 'SQL',            color: '#795548' },
  PYTHON:         { label: 'Python',         color: '#3f51b5' },
  COMPOSITE:      { label: 'Composite',      color: '#607d8b' },
};

export const SCOPE_TYPE_CONFIG: Record<ScopeType, { label: string; color: string }> = {
  GLOBAL:  { label: 'Global',  color: '#4caf50' },
  COUNTRY: { label: 'Country', color: '#2196f3' },
  REGION:  { label: 'Region',  color: '#ff9800' },
  OPCO:    { label: 'OpCo',    color: '#9c27b0' },
};

// ─── Rule Category ──────────────────────────────────────────────────────────

export interface RuleCategoryResponse {
  id: string;
  category_code: string;
  category_name: string;
  module: string | null;
  description: string | null;
  display_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
  rule_count?: number | null;
}

export interface RuleCategoryCreate {
  category_code: string;
  category_name: string;
  module?: string | null;
  description?: string | null;
  display_order?: number;
  is_active?: boolean;
}

export interface RuleCategoryUpdate {
  category_name?: string;
  module?: string | null;
  description?: string | null;
  display_order?: number;
  is_active?: boolean;
}

// ─── Rule Scope ─────────────────────────────────────────────────────────────

export interface RuleScopeResponse {
  id: string;
  scope_code: string;
  scope_name: string;
  scope_type: ScopeType;
  country_code: string | null;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  rule_count?: number | null;
}

export interface RuleScopeCreate {
  scope_code: string;
  scope_name: string;
  scope_type: ScopeType;
  country_code?: string | null;
  description?: string | null;
  is_active?: boolean;
}

export interface RuleScopeUpdate {
  scope_name?: string;
  scope_type?: ScopeType;
  country_code?: string | null;
  description?: string | null;
  is_active?: boolean;
}

// ─── Rule ───────────────────────────────────────────────────────────────────

export interface RuleResponse {
  id: string;
  rule_code: string;
  rule_name: string;
  category_id: string;
  scope_id: string;
  description: string;
  example_before: string | null;
  example_after: string | null;
  reason: string | null;
  rule_type: RuleType;
  rule_definition: Record<string, unknown>;
  pipeline_stage: 'CLEANSING' | 'TRANSFORMATION';
  priority: number;
  execution_order: number;
  is_blocking: boolean;
  status: RuleStatus;
  version: string;
  effective_from: string | null;
  effective_to: string | null;
  applicable_erp_systems: string[] | null;
  applicable_entity_types: string[] | null;
  tags: string[] | null;
  business_owner: string | null;
  technical_owner: string | null;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
  // Expanded relations
  category?: RuleCategoryResponse | null;
  scope?: RuleScopeResponse | null;
  execution_count?: number | null;
  success_rate?: number | null;
}

export interface RuleCreate {
  rule_code: string;
  rule_name: string;
  category_id: string;
  scope_id: string;
  description: string;
  example_before?: string | null;
  example_after?: string | null;
  reason?: string | null;
  rule_type: RuleType;
  rule_definition?: Record<string, unknown>;
  priority?: number;
  execution_order?: number;
  is_blocking?: boolean;
  status?: RuleStatus;
  version?: string;
  effective_from?: string | null;
  effective_to?: string | null;
  applicable_erp_systems?: string[] | null;
  applicable_entity_types?: string[] | null;
  tags?: string[] | null;
  business_owner?: string | null;
  technical_owner?: string | null;
}

export interface RuleUpdate {
  rule_name?: string;
  description?: string;
  example_before?: string | null;
  example_after?: string | null;
  reason?: string | null;
  rule_type?: RuleType;
  rule_definition?: Record<string, unknown>;
  priority?: number;
  execution_order?: number;
  is_blocking?: boolean;
  status?: RuleStatus;
  version?: string;
  effective_from?: string | null;
  effective_to?: string | null;
  applicable_erp_systems?: string[] | null;
  applicable_entity_types?: string[] | null;
  tags?: string[] | null;
  business_owner?: string | null;
  technical_owner?: string | null;
}

// ─── Paginated Response ─────────────────────────────────────────────────────

export interface PaginatedRulesResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

// ─── Filter Params ──────────────────────────────────────────────────────────

export interface RuleListParams {
  status?: RuleStatus;
  rule_type?: RuleType;
  category_id?: string;
  scope_id?: string;
  entity_type?: string;
  search?: string;
  skip?: number;
  limit?: number;
  is_blocking?: boolean;
  pipeline_stage?: 'CLEANSING' | 'TRANSFORMATION';
  project_id?: string;
}

export interface RuleCategoryListParams {
  is_active?: boolean;
  module?: string;
}

export interface RuleScopeListParams {
  is_active?: boolean;
  scope_type?: ScopeType;
  country_code?: string;
}

export interface ProjectRuleListParams {
  is_enabled?: boolean;
  category_id?: string;
  skip?: number;
  limit?: number;
}

// ─── Handler Coverage ──────────────────────────────────────────────────────

export interface HandlerCoverageResponse {
  total_rules: number;
  implemented_count: number;
  pending_count: number;
  coverage_pct: number;
  registered_handler_types: string[];
  handler_type_count: number;
  by_module: Record<string, { implemented: number; pending: number; total: number }>;
  unhandled_types: Record<string, string[]>;
  implemented_rules: string[];
  pending_rules: string[];
}

// ─── Summary / Statistics ───────────────────────────────────────────────────

export interface ProjectRulesSummary {
  project_id: string;
  project_name: string;
  total_rules: number;
  active_rules: number;
  inactive_rules: number;
  mandatory_rules: number;
  optional_rules: number;
  categories: Record<string, number>;
}

export interface CategoryStatistics {
  category_id: string;
  category_code: string;
  category_name: string;
  total_rules: number;
  active_rules: number;
  draft_rules: number;
}
