// ============================================================================
// DataForge AI — Governance API Service
// Covers: Issues (18 endpoints) + Decisions (9 endpoints)
// ============================================================================

import type {
  IssueCreate, IssueUpdate, IssueResponse, IssueListResponse, IssueStatistics,
  CommentCreate, CommentUpdate, CommentResponse, CommentListResponse,
  HistoryListResponse,
  BulkStatusUpdate, BulkAssignment,
  DecisionCreate, DecisionUpdate, DecisionResponse, DecisionListResponse,
  DecisionStatistics, DecisionApproval,
  IssueListParams, DecisionListParams,
  // Governance Tracker v2
  TaskCreate, TaskUpdate, TaskResponse, TaskListResponse, TaskStatistics,
  TaskListParams, TaskBulkStatusUpdate, TaskBulkAssignment,
  TaskCommentCreate, TaskCommentResponse, TaskCommentListResponse,
  TaskDependencyCreate, TaskDependencyResponse,
  LabelCreate, LabelUpdate, LabelResponse, LabelListResponse, ItemLabelAssign,
  LinkCreate, LinkResponse, LinkListResponse,
  SLAConfigCreate, SLAConfigUpdate, SLAConfigResponse, SLAConfigListResponse,
  AgingReport, GovernanceItemType,
  // Dashboard (SESSION 7)
  CombinedStatistics, AgingSummary, AssigneeWorkload, UnifiedSearchResponse,
  // Saved Filters (SESSION 9)
  SavedFilterCreate, SavedFilterUpdate, SavedFilterResponse, SavedFilterListResponse,
} from './governance-types';

// ─── Shared HTTP helpers (reuse token from your existing api.ts) ────────────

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
  return res.json() as Promise<T>;
}

/** Build query string, skipping null/undefined/empty values */
function qs(params: Record<string, string | number | boolean | undefined>): string {
  const entries = Object.entries(params).filter(
    ([, v]) => v != null && v !== '' && v !== undefined
  );
  if (!entries.length) return '';
  return '?' + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString();
}

// ============================================================================
// ISSUES API — 18 endpoints
// ============================================================================

export const issuesApi = {
  // ── CRUD ──────────────────────────────────────────────────────────────────

  /** POST /api/v1/issues/issues */
  create: (data: IssueCreate) =>
    request<IssueResponse>('/api/v1/issues/issues', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/issues/issues?...filters */
  list: (params: IssueListParams = {}) =>
    request<IssueListResponse>(`/api/v1/issues/issues${qs(params)}`),

  /** GET /api/v1/issues/issues/{id} */
  get: (id: string) =>
    request<IssueResponse>(`/api/v1/issues/issues/${id}`),

  /** GET /api/v1/issues/issues/number/{issue_number} */
  getByNumber: (issueNumber: string) =>
    request<IssueResponse>(`/api/v1/issues/issues/number/${issueNumber}`),

  /** PUT /api/v1/issues/issues/{id}?updated_by=... */
  update: (id: string, updatedBy: string, data: IssueUpdate) =>
    request<IssueResponse>(`/api/v1/issues/issues/${id}?updated_by=${encodeURIComponent(updatedBy)}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/issues/issues/{id}?deleted_by=... */
  delete: (id: string, deletedBy: string) =>
    request<void>(`/api/v1/issues/issues/${id}?deleted_by=${encodeURIComponent(deletedBy)}`, {
      method: 'DELETE',
    }),

  // ── Status & Assignment ───────────────────────────────────────────────────

  /** POST /api/v1/issues/issues/{id}/status?new_status=...&changed_by=...&comment=... */
  changeStatus: (id: string, newStatus: string, changedBy: string, comment?: string) => {
    const params = new URLSearchParams({ new_status: newStatus, changed_by: changedBy });
    if (comment) params.append('comment', comment);
    return request<IssueResponse>(`/api/v1/issues/issues/${id}/status?${params.toString()}`, {
      method: 'POST',
    });
  },

  /** POST /api/v1/issues/issues/{id}/assign?assigned_to=...&assigned_by=...&comment=... */
  assign: (id: string, assignedTo: string, assignedBy: string, comment?: string) => {
    const params = new URLSearchParams({ assigned_to: assignedTo, assigned_by: assignedBy });
    if (comment) params.append('comment', comment);
    return request<IssueResponse>(`/api/v1/issues/issues/${id}/assign?${params.toString()}`, {
      method: 'POST',
    });
  },

  /** POST /api/v1/issues/issues/{id}/resolve?resolution=...&resolved_by=... */
  resolve: (id: string, resolution: string, resolvedBy: string) =>
    request<IssueResponse>(
      `/api/v1/issues/issues/${id}/resolve?resolution=${encodeURIComponent(resolution)}&resolved_by=${encodeURIComponent(resolvedBy)}`,
      { method: 'POST' },
    ),

  /** POST /api/v1/issues/issues/{id}/reopen?reason=...&reopened_by=... */
  reopen: (id: string, reason: string, reopenedBy: string) =>
    request<IssueResponse>(
      `/api/v1/issues/issues/${id}/reopen?reason=${encodeURIComponent(reason)}&reopened_by=${encodeURIComponent(reopenedBy)}`,
      { method: 'POST' },
    ),

  // ── Bulk Operations ───────────────────────────────────────────────────────

  /** POST /api/v1/issues/issues/bulk/status */
  bulkStatus: (data: BulkStatusUpdate) =>
    request<unknown>('/api/v1/issues/issues/bulk/status', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** POST /api/v1/issues/issues/bulk/assign */
  bulkAssign: (data: BulkAssignment) =>
    request<unknown>('/api/v1/issues/issues/bulk/assign', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // ── Comments ──────────────────────────────────────────────────────────────

  /** POST /api/v1/issues/issues/{id}/comments?commented_by=... */
  addComment: (issueId: string, commentedBy: string, data: CommentCreate) =>
    request<CommentResponse>(
      `/api/v1/issues/issues/${issueId}/comments?commented_by=${encodeURIComponent(commentedBy)}`,
      { method: 'POST', body: JSON.stringify(data) },
    ),

  /** GET /api/v1/issues/issues/{id}/comments?skip=...&limit=... */
  listComments: (issueId: string, skip = 0, limit = 100) =>
    request<CommentListResponse>(
      `/api/v1/issues/issues/${issueId}/comments?skip=${skip}&limit=${limit}`,
    ),

  /** PUT /api/v1/issues/issues/{issueId}/comments/{commentId} */
  updateComment: (issueId: string, commentId: string, data: CommentUpdate) =>
    request<CommentResponse>(
      `/api/v1/issues/issues/${issueId}/comments/${commentId}`,
      { method: 'PUT', body: JSON.stringify(data) },
    ),

  /** DELETE /api/v1/issues/issues/{issueId}/comments/{commentId} */
  deleteComment: (issueId: string, commentId: string) =>
    request<void>(`/api/v1/issues/issues/${issueId}/comments/${commentId}`, {
      method: 'DELETE',
    }),

  // ── History ───────────────────────────────────────────────────────────────

  /** GET /api/v1/issues/issues/{id}/history?skip=...&limit=... */
  listHistory: (issueId: string, skip = 0, limit = 100) =>
    request<HistoryListResponse>(
      `/api/v1/issues/issues/${issueId}/history?skip=${skip}&limit=${limit}`,
    ),

  // ── Statistics ────────────────────────────────────────────────────────────

  /** GET /api/v1/issues/issues/statistics/summary?project_id=...&wave_id=...&days=... */
  statistics: (params: { project_id?: string; wave_id?: string; days?: number } = {}) =>
    request<IssueStatistics>(
      `/api/v1/issues/issues/statistics/summary${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),
};

// ============================================================================
// DECISIONS API — 9 endpoints
// ============================================================================

export const decisionsApi = {
  // ── CRUD ──────────────────────────────────────────────────────────────────

  /** POST /api/v1/decisions/decisions */
  create: (data: DecisionCreate) =>
    request<DecisionResponse>('/api/v1/decisions/decisions', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/decisions/decisions?...filters */
  list: (params: DecisionListParams = {}) =>
    request<DecisionListResponse>(`/api/v1/decisions/decisions${qs(params)}`),

  /** GET /api/v1/decisions/decisions/{id} */
  get: (id: string) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}`),

  /** PUT /api/v1/decisions/decisions/{id} */
  update: (id: string, data: DecisionUpdate) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/decisions/decisions/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/decisions/decisions/${id}`, { method: 'DELETE' }),

  // ── Workflow ──────────────────────────────────────────────────────────────

  /** POST /api/v1/decisions/decisions/{id}/submit?submitted_by=... */
  submit: (id: string, submittedBy: string) =>
    request<DecisionResponse>(
      `/api/v1/decisions/decisions/${id}/submit?submitted_by=${encodeURIComponent(submittedBy)}`,
      { method: 'POST' },
    ),

  /** POST /api/v1/decisions/decisions/{id}/approve */
  approve: (id: string, data: DecisionApproval) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** POST /api/v1/decisions/decisions/{id}/implement?implemented_by=...&implementation_notes=... */
  implement: (id: string, implementedBy: string, implementationNotes?: string) => {
    const params = new URLSearchParams({ implemented_by: implementedBy });
    if (implementationNotes) params.append('implementation_notes', implementationNotes);
    return request<DecisionResponse>(
      `/api/v1/decisions/decisions/${id}/implement?${params.toString()}`,
      { method: 'POST' },
    );
  },

  // ── Statistics ────────────────────────────────────────────────────────────

  /** GET /api/v1/decisions/decisions/statistics/summary?project_id=...&wave_id=...&days=... */
  statistics: (params: { project_id?: string; wave_id?: string; days?: number } = {}) =>
    request<DecisionStatistics>(
      `/api/v1/decisions/decisions/statistics/summary${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),
};

// ============================================================================
// TASKS API — 20 endpoints (Governance Tracker v2)
// ============================================================================

export const tasksApi = {
  // ── CRUD ──────────────────────────────────────────────────────────────────

  /** POST /api/v1/tasks/tasks */
  create: (data: TaskCreate) =>
    request<TaskResponse>('/api/v1/tasks/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/tasks/tasks?...filters */
  list: (params: TaskListParams = {}) =>
    request<TaskListResponse>(`/api/v1/tasks/tasks${qs(params)}`),

  /** GET /api/v1/tasks/tasks/{id} */
  get: (id: string) =>
    request<TaskResponse>(`/api/v1/tasks/tasks/${id}`),

  /** PUT /api/v1/tasks/tasks/{id}?updated_by=... */
  update: (id: string, updatedBy: string, data: TaskUpdate) =>
    request<TaskResponse>(`/api/v1/tasks/tasks/${id}?updated_by=${encodeURIComponent(updatedBy)}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/tasks/tasks/{id}?deleted_by=... */
  delete: (id: string, deletedBy: string) =>
    request<void>(`/api/v1/tasks/tasks/${id}?deleted_by=${encodeURIComponent(deletedBy)}`, {
      method: 'DELETE',
    }),

  // ── Status, Assignment, Completion ────────────────────────────────────────

  /** POST /api/v1/tasks/tasks/{id}/status?new_status=...&changed_by=...&comment=... */
  changeStatus: (id: string, newStatus: string, changedBy: string, comment?: string) => {
    const params = new URLSearchParams({ new_status: newStatus, changed_by: changedBy });
    if (comment) params.append('comment', comment);
    return request<TaskResponse>(`/api/v1/tasks/tasks/${id}/status?${params.toString()}`, {
      method: 'POST',
    });
  },

  /** POST /api/v1/tasks/tasks/{id}/assign?assigned_to=...&assigned_by=...&comment=... */
  assign: (id: string, assignedTo: string, assignedBy: string, comment?: string) => {
    const params = new URLSearchParams({ assigned_to: assignedTo, assigned_by: assignedBy });
    if (comment) params.append('comment', comment);
    return request<TaskResponse>(`/api/v1/tasks/tasks/${id}/assign?${params.toString()}`, {
      method: 'POST',
    });
  },

  /** POST /api/v1/tasks/tasks/{id}/completion?completion_percentage=...&updated_by=... */
  updateCompletion: (id: string, completionPct: number, updatedBy: string) =>
    request<TaskResponse>(
      `/api/v1/tasks/tasks/${id}/completion?completion_percentage=${completionPct}&updated_by=${encodeURIComponent(updatedBy)}`,
      { method: 'POST' },
    ),

  // ── Dependencies ──────────────────────────────────────────────────────────

  /** POST /api/v1/tasks/tasks/{id}/dependencies */
  addDependency: (taskId: string, data: TaskDependencyCreate) =>
    request<TaskDependencyResponse>(`/api/v1/tasks/tasks/${taskId}/dependencies`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/tasks/tasks/{id}/dependencies */
  listDependencies: (taskId: string) =>
    request<TaskDependencyResponse[]>(`/api/v1/tasks/tasks/${taskId}/dependencies`),

  /** DELETE /api/v1/tasks/tasks/{id}/dependencies/{depId} */
  deleteDependency: (taskId: string, depId: string) =>
    request<void>(`/api/v1/tasks/tasks/${taskId}/dependencies/${depId}`, {
      method: 'DELETE',
    }),

  // ── Sub-tasks ─────────────────────────────────────────────────────────────

  /** GET /api/v1/tasks/tasks/{id}/sub-tasks */
  listSubTasks: (taskId: string) =>
    request<TaskResponse[]>(`/api/v1/tasks/tasks/${taskId}/sub-tasks`),

  // ── Comments ──────────────────────────────────────────────────────────────

  /** POST /api/v1/tasks/tasks/{id}/comments?commented_by=... */
  addComment: (taskId: string, commentedBy: string, data: TaskCommentCreate) =>
    request<TaskCommentResponse>(
      `/api/v1/tasks/tasks/${taskId}/comments?commented_by=${encodeURIComponent(commentedBy)}`,
      { method: 'POST', body: JSON.stringify(data) },
    ),

  /** GET /api/v1/tasks/tasks/{id}/comments?skip=...&limit=... */
  listComments: (taskId: string, skip = 0, limit = 100) =>
    request<TaskCommentListResponse>(
      `/api/v1/tasks/tasks/${taskId}/comments?skip=${skip}&limit=${limit}`,
    ),

  /** PUT /api/v1/tasks/tasks/{taskId}/comments/{commentId} */
  updateComment: (taskId: string, commentId: string, data: { comment: string }) =>
    request<TaskCommentResponse>(
      `/api/v1/tasks/tasks/${taskId}/comments/${commentId}`,
      { method: 'PUT', body: JSON.stringify(data) },
    ),

  /** DELETE /api/v1/tasks/tasks/{taskId}/comments/{commentId} */
  deleteComment: (taskId: string, commentId: string) =>
    request<void>(`/api/v1/tasks/tasks/${taskId}/comments/${commentId}`, {
      method: 'DELETE',
    }),

  // ── History ───────────────────────────────────────────────────────────────

  /** GET /api/v1/tasks/tasks/{id}/history?skip=...&limit=... */
  listHistory: (taskId: string, skip = 0, limit = 100) =>
    request<HistoryListResponse>(
      `/api/v1/tasks/tasks/${taskId}/history?skip=${skip}&limit=${limit}`,
    ),

  // ── Bulk Operations ───────────────────────────────────────────────────────

  /** POST /api/v1/tasks/tasks/bulk/status */
  bulkStatus: (data: TaskBulkStatusUpdate) =>
    request<unknown>('/api/v1/tasks/tasks/bulk/status', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** POST /api/v1/tasks/tasks/bulk/assign */
  bulkAssign: (data: TaskBulkAssignment) =>
    request<unknown>('/api/v1/tasks/tasks/bulk/assign', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // ── Statistics ────────────────────────────────────────────────────────────

  /** GET /api/v1/tasks/tasks/statistics/summary?project_id=...&wave_id=...&days=... */
  statistics: (params: { project_id?: string; wave_id?: string; days?: number } = {}) =>
    request<TaskStatistics>(
      `/api/v1/tasks/tasks/statistics/summary${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),
};

// ============================================================================
// GOVERNANCE LABELS API — 7 endpoints
// ============================================================================

export const labelsApi = {
  /** POST /api/v1/governance-labels */
  create: (data: LabelCreate) =>
    request<LabelResponse>('/api/v1/governance-labels', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/governance-labels?project_id=...&category=...&is_active=... */
  list: (params: { project_id: string; category?: string; is_active?: boolean }) =>
    request<LabelListResponse>(`/api/v1/governance-labels${qs(params as Record<string, string | number | boolean | undefined>)}`),

  /** GET /api/v1/governance-labels/{id} */
  get: (id: string) =>
    request<LabelResponse>(`/api/v1/governance-labels/${id}`),

  /** PUT /api/v1/governance-labels/{id} */
  update: (id: string, data: LabelUpdate) =>
    request<LabelResponse>(`/api/v1/governance-labels/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** POST /api/v1/governance-labels/assign */
  assign: (data: ItemLabelAssign) =>
    request<unknown>('/api/v1/governance-labels/assign', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/governance-labels/remove?item_type=...&item_id=...&label_id=... */
  remove: (itemType: GovernanceItemType, itemId: string, labelId: string) =>
    request<void>(
      `/api/v1/governance-labels/remove?item_type=${itemType}&item_id=${itemId}&label_id=${labelId}`,
      { method: 'DELETE' },
    ),

  /** GET /api/v1/governance-labels/for-item?item_type=...&item_id=... */
  listForItem: (itemType: GovernanceItemType, itemId: string) =>
    request<LabelResponse[]>(
      `/api/v1/governance-labels/for-item?item_type=${itemType}&item_id=${itemId}`,
    ),
};

// ============================================================================
// GOVERNANCE LINKS API — 3 endpoints
// ============================================================================

export const linksApi = {
  /** POST /api/v1/governance-links */
  create: (data: LinkCreate) =>
    request<LinkResponse>('/api/v1/governance-links', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/governance-links?item_type=...&item_id=... */
  listForItem: (itemType: GovernanceItemType, itemId: string) =>
    request<LinkListResponse>(
      `/api/v1/governance-links?item_type=${itemType}&item_id=${itemId}`,
    ),

  /** DELETE /api/v1/governance-links/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/governance-links/${id}`, { method: 'DELETE' }),
};

// ============================================================================
// SLA CONFIG API — 5 endpoints
// ============================================================================

export const slaApi = {
  /** POST /api/v1/sla-configs?created_by=... */
  create: (data: SLAConfigCreate, createdBy: string) =>
    request<SLAConfigResponse>(
      `/api/v1/sla-configs?created_by=${encodeURIComponent(createdBy)}`,
      { method: 'POST', body: JSON.stringify(data) },
    ),

  /** GET /api/v1/sla-configs?project_id=...&item_type=... */
  list: (projectId: string, itemType?: GovernanceItemType) =>
    request<SLAConfigListResponse>(
      `/api/v1/sla-configs${qs({ project_id: projectId, item_type: itemType } as Record<string, string | number | boolean | undefined>)}`,
    ),

  /** PUT /api/v1/sla-configs/{id} */
  update: (id: string, data: SLAConfigUpdate) =>
    request<SLAConfigResponse>(`/api/v1/sla-configs/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/sla-configs/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/sla-configs/${id}`, { method: 'DELETE' }),

  /** GET /api/v1/sla-configs/aging-report?project_id=...&item_type=... */
  agingReport: (projectId: string, itemType?: GovernanceItemType) =>
    request<AgingReport>(
      `/api/v1/sla-configs/aging-report${qs({ project_id: projectId, item_type: itemType } as Record<string, string | number | boolean | undefined>)}`,
    ),
};

// ============================================================================
// GOVERNANCE DASHBOARD API — 4 endpoints (SESSION 7)
// ============================================================================

export const dashboardApi = {
  /** GET /api/v1/governance-dashboard/statistics?project_id=...&wave_id=...&days=... */
  statistics: (params: { project_id: string; wave_id?: string; days?: number }) =>
    request<CombinedStatistics>(
      `/api/v1/governance-dashboard/statistics${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),

  /** GET /api/v1/governance-dashboard/aging-summary?project_id=... */
  agingSummary: (projectId: string) =>
    request<AgingSummary>(
      `/api/v1/governance-dashboard/aging-summary?project_id=${projectId}`,
    ),

  /** GET /api/v1/governance-dashboard/workload?project_id=... */
  workload: (projectId: string) =>
    request<AssigneeWorkload[]>(
      `/api/v1/governance-dashboard/workload?project_id=${projectId}`,
    ),

  /** GET /api/v1/governance-dashboard/search?project_id=...&q=...&item_types=...&skip=...&limit=... */
  search: (params: { project_id: string; q: string; item_types?: string; skip?: number; limit?: number }) =>
    request<UnifiedSearchResponse>(
      `/api/v1/governance-dashboard/search${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),
};


// ============================================================================
// SAVED FILTERS API (SESSION 9) — 4 endpoints
// ============================================================================

export const savedFiltersApi = {
  /** POST /api/v1/governance-filters */
  create: (data: SavedFilterCreate) =>
    request<SavedFilterResponse>('/api/v1/governance-filters', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/governance-filters?project_id=...&user_id=...&item_type=... */
  list: (params: { project_id: string; user_id?: string; item_type?: string }) =>
    request<SavedFilterListResponse>(
      `/api/v1/governance-filters${qs(params as Record<string, string | number | boolean | undefined>)}`,
    ),

  /** PUT /api/v1/governance-filters/:id */
  update: (id: string, data: SavedFilterUpdate) =>
    request<SavedFilterResponse>(`/api/v1/governance-filters/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/governance-filters/:id */
  delete: (id: string) =>
    request<void>(`/api/v1/governance-filters/${id}`, { method: 'DELETE' }),
};


// ============================================================================
// CSV EXPORT HELPERS (SESSION 9)
// ============================================================================

/** Trigger a CSV file download for the given governance item type and filters */
export async function downloadCsvExport(
  itemType: 'issues' | 'decisions' | 'tasks',
  filters: Record<string, string | number | boolean | undefined>,
): Promise<void> {
  const pathMap = {
    issues: '/api/v1/issues/issues/export/csv',
    decisions: '/api/v1/decisions/decisions/export/csv',
    tasks: '/api/v1/tasks/tasks/export/csv',
  };
  const url = `${API_BASE}${pathMap[itemType]}${qs(filters)}`;
  const token = localStorage.getItem(TOKEN_KEY) ?? '';
  const res = await fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`Export failed: ${res.status}`);

  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  const disposition = res.headers.get('Content-Disposition') ?? '';
  const match = disposition.match(/filename=(.+)/);
  a.download = match ? match[1] : `${itemType}_export.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
}
