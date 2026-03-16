/**
 * Fusion Instance & Snapshot API client.
 *
 * Phase 2 of Reference Data Framework — Client Data DB.
 */

import { api, apiFetch } from './api';

// ── Types ─────────────────────────────────────────────────────────────────

export interface FusionInstanceResponse {
  id: string;
  project_id: string;
  instance_name: string;
  instance_code: string;
  environment_type: string;
  pod_url: string | null;
  fusion_release: string | null;
  bip_service: string | null;
  dfminer_connection_id: string | null;
  description: string | null;
  is_active: boolean;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  snapshot_count: number;
}

export interface FusionInstanceListResponse {
  items: FusionInstanceResponse[];
  total: number;
}

export interface FusionInstanceCreate {
  project_id: string;
  instance_name: string;
  instance_code: string;
  environment_type: string;
  pod_url?: string;
  fusion_release?: string;
  bip_service?: string;
  dfminer_connection_id?: string;
  description?: string;
}

export interface FusionInstanceUpdate {
  instance_name?: string;
  instance_code?: string;
  environment_type?: string;
  pod_url?: string;
  fusion_release?: string;
  bip_service?: string;
  dfminer_connection_id?: string;
  description?: string;
  is_active?: boolean;
}

export interface RefSnapshotObjectResponse {
  id: string;
  snapshot_id: string;
  object_name: string;
  object_category: string | null;
  record_count: number;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  dfminer_query_id: string | null;
  bip_sql_hash: string | null;
  target_table: string | null;
  created_at: string;
  updated_at: string;
}

export interface RefSnapshotResponse {
  id: string;
  instance_id: string;
  snapshot_label: string;
  snapshot_type: string;
  status: string;
  extracted_at: string | null;
  completed_at: string | null;
  extracted_by: string | null;
  object_count: number;
  total_rows: number;
  checksum: string | null;
  error_message: string | null;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  objects: RefSnapshotObjectResponse[];
}

export interface RefSnapshotListResponse {
  items: RefSnapshotResponse[];
  total: number;
}

export interface RefSnapshotCreate {
  instance_id: string;
  snapshot_label: string;
  snapshot_type?: string;
  extracted_by?: string;
}

export interface RefSnapshotObjectCreate {
  object_name: string;
  object_category?: string;
  dfminer_query_id?: string;
}

export interface RefSnapshotObjectUpdate {
  status: string;
  record_count?: number;
  error_message?: string;
  bip_sql_hash?: string;
  target_table?: string;
}

export interface InstanceSummary {
  id: string;
  instance_name: string;
  instance_code: string;
  environment_type: string;
  is_active: boolean;
  snapshot_count: number;
  latest_snapshot_label: string | null;
  latest_snapshot_status: string | null;
  latest_snapshot_date: string | null;
  total_objects: number;
}

export interface ProjectInstancesSummaryResponse {
  project_id: string;
  instances: InstanceSummary[];
  total: number;
}

// ── Extraction types (Phase 7) ────────────────────────────────────────────

export interface SnapshotExtractionRequest {
  object_names?: string[] | null;
  dfminer_base_url?: string;
}

export interface SnapshotExtractionResponse {
  snapshot_id: string;
  celery_task_id: string;
  status: string;
  total_objects: number;
  message: string;
}

export interface SnapshotExtractionProgress {
  snapshot_id: string;
  celery_task_id: string;
  status: string;
  step: string;
  progress: number;
  objects_completed: number;
  total_objects: number;
  current_object: string | null;
  current_category: string | null;
  rows_extracted: number;
  elapsed_secs: number;
}

// ── Diff types (Phase 7) ──────────────────────────────────────────────────

export interface ObjectDiffSummary {
  object_name: string;
  object_category: string | null;
  base_count: number;
  compare_count: number;
  status: string;
}

export interface SnapshotDiffResponse {
  base_snapshot_id: string;
  compare_snapshot_id: string;
  summary: ObjectDiffSummary[];
  total_added: number;
  total_removed: number;
  total_changed: number;
  total_unchanged: number;
}

// ── API client ────────────────────────────────────────────────────────────

const BASE = '/fusion-references';

export const fusionReferencesApi = {
  // ── Instances ─────────────────────────────────────────────────────────

  createInstance: async (data: FusionInstanceCreate) => {
    const res = await api.post<FusionInstanceResponse>(`${BASE}/instances`, data);
    return res.data;
  },

  listInstances: async (params: {
    project_id: string;
    environment_type?: string;
    active_only?: boolean;
  }) => {
    const res = await api.get<FusionInstanceListResponse>(`${BASE}/instances`, { params });
    return res.data;
  },

  getInstance: async (id: string) => {
    const res = await api.get<FusionInstanceResponse>(`${BASE}/instances/${id}`);
    return res.data;
  },

  updateInstance: async (id: string, data: FusionInstanceUpdate) => {
    return apiFetch<FusionInstanceResponse>(`${BASE}/instances/${id}`, {
      method: 'PATCH',
      body: data,
    });
  },

  deactivateInstance: async (id: string) => {
    await api.delete(`${BASE}/instances/${id}`);
  },

  // ── Snapshots ─────────────────────────────────────────────────────────

  createSnapshot: async (data: RefSnapshotCreate) => {
    const res = await api.post<RefSnapshotResponse>(`${BASE}/snapshots`, data);
    return res.data;
  },

  listSnapshots: async (params: {
    instance_id: string;
    status?: string;
    skip?: number;
    limit?: number;
  }) => {
    const res = await api.get<RefSnapshotListResponse>(`${BASE}/snapshots`, { params });
    return res.data;
  },

  getSnapshot: async (id: string) => {
    const res = await api.get<RefSnapshotResponse>(`${BASE}/snapshots/${id}`);
    return res.data;
  },

  deleteSnapshot: async (id: string) => {
    await api.delete(`${BASE}/snapshots/${id}`);
  },

  // ── Snapshot Objects ──────────────────────────────────────────────────

  listSnapshotObjects: async (snapshotId: string) => {
    const res = await api.get<RefSnapshotObjectResponse[]>(
      `${BASE}/snapshots/${snapshotId}/objects`,
    );
    return res.data;
  },

  registerObject: async (snapshotId: string, data: RefSnapshotObjectCreate) => {
    const res = await api.post<RefSnapshotObjectResponse>(
      `${BASE}/snapshots/${snapshotId}/objects`,
      data,
    );
    return res.data;
  },

  updateObject: async (
    snapshotId: string,
    objectId: string,
    data: RefSnapshotObjectUpdate,
  ) => {
    return apiFetch<RefSnapshotObjectResponse>(
      `${BASE}/snapshots/${snapshotId}/objects/${objectId}`,
      { method: 'PATCH', body: data },
    );
  },

  // ── Project Summary ───────────────────────────────────────────────────

  getProjectSummary: async (projectId: string) => {
    const res = await api.get<ProjectInstancesSummaryResponse>(
      `${BASE}/project/${projectId}/summary`,
    );
    return res.data;
  },

  // ── Extraction (Phase 7) ────────────────────────────────────────────

  triggerExtraction: async (
    snapshotId: string,
    data?: SnapshotExtractionRequest,
  ) => {
    const res = await api.post<SnapshotExtractionResponse>(
      `${BASE}/snapshots/${snapshotId}/extract`,
      data ?? {},
    );
    return res.data;
  },

  getExtractionStatus: async (snapshotId: string) => {
    const res = await api.get<SnapshotExtractionProgress>(
      `${BASE}/snapshots/${snapshotId}/extract/status`,
    );
    return res.data;
  },

  cancelExtraction: async (snapshotId: string) => {
    const res = await api.post<{ snapshot_id: string; status: string; message: string }>(
      `${BASE}/snapshots/${snapshotId}/extract/cancel`,
    );
    return res.data;
  },

  // ── Diff (Phase 7) ──────────────────────────────────────────────────

  diffSnapshots: async (baseSnapshotId: string, compareSnapshotId: string) => {
    const res = await api.post<SnapshotDiffResponse>(
      `${BASE}/snapshots/diff`,
      { base_snapshot_id: baseSnapshotId, compare_snapshot_id: compareSnapshotId },
    );
    return res.data;
  },
};
