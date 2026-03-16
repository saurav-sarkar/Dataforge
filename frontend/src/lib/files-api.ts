/**
 * File Management API Client
 * ─────────────────────────────────────────────────────────────────────────────
 * API functions for file catalog operations: upload, search, detail, update,
 * delete, download, content preview, statistics, and batch management.
 *
 * Uses the { api } adapter from ./api for standard JSON requests.
 * Uses raw fetch() for multipart upload, blob download, and PATCH.
 *
 * File: frontend/src/lib/files-api.ts
 */

import { api, getStoredToken, ApiError } from './api';
import type {
  FileUploadRequest,
  FileUploadResponse,
  FileDetail,
  FileListItem,
  FileSearchRequest,
  FileSearchResponse,
  FileUpdateRequest,
  FileUpdateResponse,
  FileStatistics,
  FileContentResponse,
  FilePresignedUrlResponse,
  FileVersionHistory,
  MinioStatusResponse,
  FileSaveContentRequest,
  FileSaveContentResponse,
} from './files-types';
import type { BatchCreate, BatchResponse } from './project-types';

// ─── Internal Helpers (raw fetch for upload, download, PATCH) ────────────────

const API_PREFIX = '/api/v1';

function getBaseUrl(): string {
  if (typeof window !== 'undefined' && (window as any).__DATAFORGE_API_URL__) {
    return (window as any).__DATAFORGE_API_URL__;
  }
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }
  return '';
}

function buildUrl(
  path: string,
  params?: Record<string, string | number | boolean | undefined>,
): string {
  const url = new URL(`${getBaseUrl()}${API_PREFIX}${path}`, window.location.origin);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
    });
  }
  return url.toString();
}

function authHeaders(): Record<string, string> {
  const token = getStoredToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (response.status === 401) {
    window.dispatchEvent(new CustomEvent('df:auth:expired'));
    throw new ApiError('Session expired. Please log in again.', 401);
  }
  if (!response.ok) {
    let detail = `Request failed: ${response.status}`;
    try {
      const err = await response.json();
      if (typeof err.detail === 'string') detail = err.detail;
      else if (Array.isArray(err.detail))
        detail = err.detail.map((d: any) => d.msg).join('; ');
    } catch {
      // ignore parse errors
    }
    throw new ApiError(detail, response.status);
  }
  if (response.status === 204) return {} as T;
  return response.json();
}

// ═══════════════════════════════════════════════════════════════════════════════
// Upload (multipart/form-data — raw fetch, NOT the JSON api adapter)
// ═══════════════════════════════════════════════════════════════════════════════

/** Upload a file with hierarchy context to POST /files/upload */
export async function uploadFile(req: FileUploadRequest): Promise<FileUploadResponse> {
  const formData = new FormData();
  formData.append('file', req.file);
  formData.append('project_id', req.project_id);

  // Organizational hierarchy (optional)
  if (req.wave_id) formData.append('wave_id', req.wave_id);
  if (req.operating_company_id) formData.append('operating_company_id', req.operating_company_id);
  if (req.batch_id) formData.append('batch_id', req.batch_id);
  if (req.batch_name) formData.append('batch_name', req.batch_name);
  if (req.entity_type_id) formData.append('entity_type_id', req.entity_type_id);
  if (req.erp_module_id) formData.append('erp_module_id', req.erp_module_id);
  if (req.dataset_id) formData.append('dataset_id', req.dataset_id);

  // Classification
  if (req.file_purpose) formData.append('file_purpose', req.file_purpose);
  if (req.file_category) formData.append('file_category', req.file_category);
  if (req.file_description) formData.append('file_description', req.file_description);
  if (req.file_tags) formData.append('file_tags', JSON.stringify(req.file_tags));

  // Security
  if (req.is_confidential !== undefined) formData.append('is_confidential', String(req.is_confidential));
  if (req.is_pii !== undefined) formData.append('is_pii', String(req.is_pii));
  if (req.access_level) formData.append('access_level', req.access_level);

  // ERP target
  if (req.target_erp_system_id) formData.append('target_erp_system_id', req.target_erp_system_id);
  if (req.target_module) formData.append('target_module', req.target_module);
  if (req.target_object) formData.append('target_object', req.target_object);
  if (req.load_method) formData.append('load_method', req.load_method);

  // Custom attributes
  if (req.custom_attributes) formData.append('custom_attributes', JSON.stringify(req.custom_attributes));

  const response = await fetch(buildUrl('/files/upload'), {
    method: 'POST',
    headers: authHeaders(), // No Content-Type — browser sets multipart boundary
    body: formData,
  });

  return handleResponse<FileUploadResponse>(response);
}

// ═══════════════════════════════════════════════════════════════════════════════
// Search & List
// ═══════════════════════════════════════════════════════════════════════════════

/** Advanced file search with 30+ filters — POST /files/search */
export async function searchFiles(req: FileSearchRequest): Promise<FileSearchResponse> {
  const { data } = await api.post<FileSearchResponse>('/api/v1/files/search', req);
  return data;
}

/** Simple file list (legacy) — GET /files/ */
export async function listFiles(params: {
  project_id?: string;
  wave_id?: string;
  batch_id?: string;
  status?: string;
  skip?: number;
  limit?: number;
}): Promise<FileListItem[]> {
  const { data } = await api.get<FileListItem[]>('/api/v1/files/', { params });
  return data;
}

// ═══════════════════════════════════════════════════════════════════════════════
// Single File Operations
// ═══════════════════════════════════════════════════════════════════════════════

/** Get full file detail (110+ fields) — GET /files/{id} */
export async function getFileDetail(fileId: string): Promise<FileDetail> {
  const { data } = await api.get<FileDetail>(`/api/v1/files/${fileId}`);
  return data;
}

/** Update file metadata — PATCH /files/{id} (raw fetch, no api.patch) */
export async function updateFile(
  fileId: string,
  req: FileUpdateRequest,
): Promise<FileUpdateResponse> {
  const response = await fetch(buildUrl(`/files/${fileId}`), {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
    },
    body: JSON.stringify(req),
  });
  return handleResponse<FileUpdateResponse>(response);
}

/** Soft/hard delete a file — DELETE /files/{id} */
export async function deleteFile(fileId: string, hardDelete = false): Promise<void> {
  const url = hardDelete
    ? `/api/v1/files/${fileId}?hard_delete=true`
    : `/api/v1/files/${fileId}`;
  await api.delete(url);
}

// ═══════════════════════════════════════════════════════════════════════════════
// Content & Download
// ═══════════════════════════════════════════════════════════════════════════════

/** Get parsed file content as JSON grid — GET /files/{id}/content */
export async function getFileContent(
  fileId: string,
  params?: { version?: string; offset?: number; limit?: number },
): Promise<FileContentResponse> {
  const { data } = await api.get<FileContentResponse>(
    `/api/v1/files/${fileId}/content`,
    { params },
  );
  return data;
}

/** Save modified file content (editor) — PUT /files/{id}/content */
export async function saveFileContent(
  fileId: string,
  req: FileSaveContentRequest,
): Promise<FileSaveContentResponse> {
  const response = await fetch(buildUrl(`/files/${fileId}/content`), {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
    },
    body: JSON.stringify(req),
  });
  return handleResponse<FileSaveContentResponse>(response);
}

/** Get time-limited presigned download URL — GET /files/{id}/presigned-url */
export async function getPresignedUrl(
  fileId: string,
  expiresHours = 1,
): Promise<FilePresignedUrlResponse> {
  const { data } = await api.get<FilePresignedUrlResponse>(
    `/api/v1/files/${fileId}/presigned-url`,
    { params: { expires_hours: expiresHours } },
  );
  return data;
}

/** Download file as blob — GET /files/{id}/download (raw fetch for binary) */
export async function downloadFile(
  fileId: string,
  version = 'raw',
): Promise<{ blob: Blob; filename: string }> {
  const response = await fetch(buildUrl(`/files/${fileId}/download`, { version }), {
    method: 'GET',
    headers: authHeaders(),
  });

  if (response.status === 401) {
    window.dispatchEvent(new CustomEvent('df:auth:expired'));
    throw new ApiError('Session expired. Please log in again.', 401);
  }
  if (!response.ok) {
    let detail = `Download failed: ${response.status}`;
    try {
      const err = await response.json();
      if (typeof err.detail === 'string') detail = err.detail;
    } catch {
      // binary response — no JSON
    }
    throw new ApiError(detail, response.status);
  }

  const blob = await response.blob();

  // Extract filename from Content-Disposition header or fall back
  const disposition = response.headers.get('Content-Disposition');
  let filename = 'download';
  if (disposition) {
    const match = disposition.match(/filename="?([^";\n]+)"?/);
    if (match) filename = match[1];
  }

  return { blob, filename };
}

// ═══════════════════════════════════════════════════════════════════════════════
// Storage & Statistics
// ═══════════════════════════════════════════════════════════════════════════════

/** Check MinIO storage status — GET /files/{id}/minio-status */
export async function getMinioStatus(fileId: string): Promise<MinioStatusResponse> {
  const { data } = await api.get<MinioStatusResponse>(
    `/api/v1/files/${fileId}/minio-status`,
  );
  return data;
}

/** Get file catalog statistics — GET /files/statistics/overview */
export async function getFileStatistics(projectId?: string): Promise<FileStatistics> {
  const { data } = await api.get<FileStatistics>(
    '/api/v1/files/statistics/overview',
    { params: projectId ? { project_id: projectId } : undefined },
  );
  return data;
}

// ═══════════════════════════════════════════════════════════════════════════════
// Version History
// ═══════════════════════════════════════════════════════════════════════════════

/** Get file version history — GET /files/{id}/versions */
export async function getFileVersions(fileId: string): Promise<FileVersionHistory> {
  const { data } = await api.get<FileVersionHistory>(
    `/api/v1/files/${fileId}/versions`,
  );
  return data;
}

// ═══════════════════════════════════════════════════════════════════════════════
// Batches (for cascade selector in upload form)
// Re-uses BatchResponse/BatchCreate from project-types.ts
// ═══════════════════════════════════════════════════════════════════════════════

/** List batches — GET /batches/ (returns paginated {items, total, skip, limit}) */
export async function listBatches(params: {
  project_id?: string;
  wave_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
  skip?: number;
  limit?: number;
}): Promise<BatchResponse[]> {
  const { data } = await api.get<any>('/api/v1/batches/', { params });
  // Backend returns BatchListResponse { items, total, skip, limit } — extract array
  return Array.isArray(data) ? data : (data?.items ?? []);
}

/** Create a new batch — POST /batches/ */
export async function createBatch(req: BatchCreate): Promise<BatchResponse> {
  const { data } = await api.post<BatchResponse>('/api/v1/batches/', req);
  return data;
}
