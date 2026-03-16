// ============================================================================
// DataForge AI — Rules Engine API Service
// Full CRUD for Rules Catalog, Categories, Scopes
// ============================================================================

import type {
  RuleResponse, RuleCreate, RuleUpdate, RuleListParams,
  RuleCategoryResponse, RuleCategoryCreate, RuleCategoryUpdate, RuleCategoryListParams,
  RuleScopeResponse, RuleScopeCreate, RuleScopeUpdate, RuleScopeListParams,
  PaginatedRulesResponse, CategoryStatistics, HandlerCoverageResponse,
  ProjectRulesSummary, ProjectRuleListParams,
} from './rules-types';
import type { ProjectRuleResponse, ProjectRuleCreate, BulkProjectRuleCreate } from './project-types';

// ─── Base API Helper ────────────────────────────────────────────────────────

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
    const errorBody = await res.json().catch(() => null);
    const message = errorBody?.detail ?? errorBody?.message ?? `API Error ${res.status}`;
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
  }
  if (res.status === 204) return null as T;
  return res.json();
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function qs(params: Record<string, any>): string {
  const entries = Object.entries(params).filter(([, v]) => v != null && v !== '');
  if (!entries.length) return '';
  return '?' + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString();
}

// ═══════════════════════════════════════════════════════════════════════════
// RULES CATALOG (Global rules)
// ═══════════════════════════════════════════════════════════════════════════

export const rulesCatalogApi = {
  /** GET /api/v1/rules/ */
  list: (params: RuleListParams = {}) =>
    request<PaginatedRulesResponse<RuleResponse>>(`/api/v1/rules/${qs(params)}`),

  /** GET /api/v1/rules/{id} */
  get: (id: string) =>
    request<RuleResponse>(`/api/v1/rules/${id}`),

  /** POST /api/v1/rules/ */
  create: (data: RuleCreate) =>
    request<RuleResponse>('/api/v1/rules/', { method: 'POST', body: JSON.stringify(data) }),

  /** PUT /api/v1/rules/{id} */
  update: (id: string, data: RuleUpdate) =>
    request<RuleResponse>(`/api/v1/rules/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/rules/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/rules/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/rules/{id}/clone */
  clone: (id: string) =>
    request<RuleResponse>(`/api/v1/rules/${id}/clone`, { method: 'POST' }),

  /** POST /api/v1/rules/{id}/activate */
  activate: (id: string) =>
    request<RuleResponse>(`/api/v1/rules/${id}/activate`, { method: 'POST' }),

  /** POST /api/v1/rules/{id}/deactivate */
  deactivate: (id: string) =>
    request<RuleResponse>(`/api/v1/rules/${id}/deactivate`, { method: 'POST' }),

  /** GET /api/v1/rules/statistics */
  statistics: () =>
    request<Record<string, unknown>>('/api/v1/rules/statistics'),

  /** GET /api/v1/rules/handler-coverage */
  handlerCoverage: () =>
    request<HandlerCoverageResponse>('/api/v1/rules/handler-coverage'),
};

// ═══════════════════════════════════════════════════════════════════════════
// RULE CATEGORIES
// ═══════════════════════════════════════════════════════════════════════════

export const ruleCategoriesApi = {
  /** GET /api/v1/rule-categories/ */
  list: (params: RuleCategoryListParams = {}) =>
    request<RuleCategoryResponse[]>(`/api/v1/rule-categories/${qs(params)}`),

  /** GET /api/v1/rule-categories/{id} */
  get: (id: string) =>
    request<RuleCategoryResponse>(`/api/v1/rule-categories/${id}`),

  /** POST /api/v1/rule-categories/ */
  create: (data: RuleCategoryCreate) =>
    request<RuleCategoryResponse>('/api/v1/rule-categories/', { method: 'POST', body: JSON.stringify(data) }),

  /** PUT /api/v1/rule-categories/{id} */
  update: (id: string, data: RuleCategoryUpdate) =>
    request<RuleCategoryResponse>(`/api/v1/rule-categories/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/rule-categories/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/rule-categories/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/rule-categories/{id}/activate */
  activate: (id: string) =>
    request<RuleCategoryResponse>(`/api/v1/rule-categories/${id}/activate`, { method: 'POST' }),

  /** POST /api/v1/rule-categories/{id}/deactivate */
  deactivate: (id: string) =>
    request<RuleCategoryResponse>(`/api/v1/rule-categories/${id}/deactivate`, { method: 'POST' }),

  /** GET /api/v1/rule-categories/statistics */
  statistics: () =>
    request<CategoryStatistics[]>('/api/v1/rule-categories/statistics'),
};

// ═══════════════════════════════════════════════════════════════════════════
// RULE SCOPES
// ═══════════════════════════════════════════════════════════════════════════

export const ruleScopesApi = {
  /** GET /api/v1/rule-scopes/ */
  list: (params: RuleScopeListParams = {}) =>
    request<RuleScopeResponse[]>(`/api/v1/rule-scopes/${qs(params)}`),

  /** GET /api/v1/rule-scopes/{id} */
  get: (id: string) =>
    request<RuleScopeResponse>(`/api/v1/rule-scopes/${id}`),

  /** POST /api/v1/rule-scopes/ */
  create: (data: RuleScopeCreate) =>
    request<RuleScopeResponse>('/api/v1/rule-scopes/', { method: 'POST', body: JSON.stringify(data) }),

  /** PUT /api/v1/rule-scopes/{id} */
  update: (id: string, data: RuleScopeUpdate) =>
    request<RuleScopeResponse>(`/api/v1/rule-scopes/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/rule-scopes/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/rule-scopes/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/rule-scopes/{id}/activate */
  activate: (id: string) =>
    request<RuleScopeResponse>(`/api/v1/rule-scopes/${id}/activate`, { method: 'POST' }),

  /** POST /api/v1/rule-scopes/{id}/deactivate */
  deactivate: (id: string) =>
    request<RuleScopeResponse>(`/api/v1/rule-scopes/${id}/deactivate`, { method: 'POST' }),
};

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT RULES (extended — uses double-prefix paths)
// ═══════════════════════════════════════════════════════════════════════════

export const projectRulesExtApi = {
  /** GET /api/v1/project-rules/project-rules/project/{projectId} */
  listByProject: (projectId: string, params: ProjectRuleListParams = {}) =>
    request<PaginatedRulesResponse<ProjectRuleResponse>>(
      `/api/v1/project-rules/project-rules/project/${projectId}${qs(params)}`
    ),

  /** POST /api/v1/project-rules/project-rules/ */
  create: (data: ProjectRuleCreate) =>
    request<ProjectRuleResponse>('/api/v1/project-rules/project-rules/', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** POST /api/v1/project-rules/project-rules/bulk */
  bulkCreate: (data: BulkProjectRuleCreate) =>
    request<Record<string, unknown>>('/api/v1/project-rules/project-rules/bulk', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** PUT /api/v1/project-rules/project-rules/{id} */
  update: (id: string, data: Partial<ProjectRuleCreate>) =>
    request<ProjectRuleResponse>(`/api/v1/project-rules/project-rules/${id}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/project-rules/project-rules/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/project-rules/project-rules/${id}`, { method: 'DELETE' }),

  /** GET /api/v1/project-rules/project-rules/project/{projectId}/summary */
  summary: (projectId: string) =>
    request<ProjectRulesSummary>(`/api/v1/project-rules/project-rules/project/${projectId}/summary`),
};
