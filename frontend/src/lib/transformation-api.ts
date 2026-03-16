// ═══════════════════════════════════════════════════════════════════════════
// DataForge AI — Transformation API Client
// Covers both legacy file-based and new iteration-based endpoints
// ═══════════════════════════════════════════════════════════════════════════

import type {
  ApplyTransformationRequest,
  TransformationTaskResponse,
  TransformationStatusResponse,
  TransformationDownloadResponse,
  TransformationResultsListResponse,
  ApplySourceTableTransformationRequest,
  TransformationIterationListResponse,
  TransformationIterationResponse,
  TransformationDataPreviewResponse,
  TransformationIterationTaskResponse,
  TransformationTaskStatus,
  EnsureStagingResponse,
  TransformationUpdateRowsResponse,
  TransformationFormatColumnResponse,
} from './transformation-types';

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

// ─── Legacy File-Based API (backward compat) ────────────────────────────

export async function applyTransformation(
  req: ApplyTransformationRequest,
): Promise<TransformationTaskResponse> {
  return request('/api/v1/transformations/rules/apply', {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export async function getTransformationStatus(
  taskId: string,
): Promise<TransformationStatusResponse> {
  return request(`/api/v1/transformations/status/${taskId}`);
}

export async function getTransformationDownload(
  fileId: string,
): Promise<TransformationDownloadResponse> {
  return request(`/api/v1/transformations/download/${fileId}`);
}

export async function getTransformationResults(
  fileId: string,
): Promise<TransformationResultsListResponse> {
  return request(`/api/v1/transformations/results/${fileId}`);
}

// ═══════════════════════════════════════════════════════════════════════════
// Iteration-Based API (Source Table → Transformation Table)
// ═══════════════════════════════════════════════════════════════════════════

export async function applySourceTableTransformation(
  req: ApplySourceTableTransformationRequest,
): Promise<TransformationIterationTaskResponse> {
  return request('/api/v1/transformations/source-table/apply', {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export async function getTransformationTaskStatus(
  taskId: string,
): Promise<TransformationTaskStatus> {
  return request(`/api/v1/transformations/task-status/${taskId}`);
}

export async function listIterations(
  sourceTableId: string,
): Promise<TransformationIterationListResponse> {
  return request(`/api/v1/transformations/iterations/${sourceTableId}`);
}

export async function getIteration(
  iterationId: string,
): Promise<TransformationIterationResponse> {
  return request(`/api/v1/transformations/iteration/${iterationId}`);
}

export async function getIterationData(
  iterationId: string,
  skip = 0,
  limit = 100,
): Promise<TransformationDataPreviewResponse> {
  const qs = new URLSearchParams({ skip: String(skip), limit: String(limit) });
  return request(`/api/v1/transformations/iteration/${iterationId}/data?${qs}`);
}

// ═══════════════════════════════════════════════════════════════════════════
// Ensure Staging + Data Modification
// ═══════════════════════════════════════════════════════════════════════════

export async function ensureStaging(
  sourceTableId: string,
  projectId: string,
): Promise<EnsureStagingResponse> {
  const qs = new URLSearchParams({ project_id: projectId });
  return request(`/api/v1/transformations/ensure-staging/${sourceTableId}?${qs}`, {
    method: 'POST',
  });
}

export async function updateTransformationRows(
  iterationId: string,
  updates: { row_id: string; column: string; value: unknown }[],
): Promise<TransformationUpdateRowsResponse> {
  return request(`/api/v1/transformations/iteration/${iterationId}/rows`, {
    method: 'PATCH',
    body: JSON.stringify({ updates }),
  });
}

export async function formatTransformationColumn(
  iterationId: string,
  column: string,
  operation: string,
): Promise<TransformationFormatColumnResponse> {
  return request(`/api/v1/transformations/iteration/${iterationId}/format-column`, {
    method: 'POST',
    body: JSON.stringify({ column, operation }),
  });
}
