# File Management Build Playbook

> **For use with Claude Code** — Feed this playbook as context when building the FilesPage feature.
> Pattern: Same approach as `notification-build-playbook.md`

---

## 0. Context & Architecture

### Hierarchy (Top → Bottom — setup order)

```
Global Settings (SettingsPage)
  └── ERP Systems → ERP Modules → Entity Types (parent = Entity, child = Sub-Entity)

Project Level (ProjectsPage → Wave Detail)
  └── Project → Waves → OpCos (assigned to Wave) → Entities (assigned to Wave+OpCo)
        → Batches → Files (uploaded at File Management, stored in MinIO)
```

**KEY RULE:** Entities and Sub-Entities are created/managed at **Global Settings** level.
At project level they are only **assigned** to Waves (via `wave_entity_assignments`).
Files are NOT uploaded during Project Setup — they are uploaded in the **File Management** section.

### What Already Exists

#### Backend (✅ Complete — no backend changes needed)

| Layer | File | Status |
|-------|------|--------|
| Endpoint | `api/v1/endpoints/files.py` | ✅ 10 endpoints built |
| Endpoint | `api/v1/endpoints/batches.py` | ✅ CRUD built |
| Endpoint | `api/v1/endpoints/entity_types.py` | ✅ CRUD + tree built |
| Endpoint | `api/v1/endpoints/operating_companies.py` | ✅ CRUD built |
| Endpoint | `api/v1/endpoints/wave_entity_assignments.py` | ✅ Assign/list/tree built |
| Endpoint | `api/v1/endpoints/wave_opco_assignments.py` | ✅ Assign/list built |
| Service | `services/file_catalog_service.py` | ✅ Full catalog logic |
| Service | `services/file_service.py` | ✅ Upload + storage |
| Service | `services/minio_service.py` | ✅ MinIO integration |
| Service | `services/batch_service.py` | ✅ Batch CRUD |
| Service | `services/entity_type_service.py` | ✅ Entity CRUD + hierarchy |
| Schema | `schemas/file.py` + `schemas/file_schemas.py` | ✅ All request/response |
| Schema | `schemas/batch.py` | ✅ Batch schemas |
| Schema | `schemas/entity_type.py` | ✅ Entity type schemas |
| Model | `src/models/file_model.py` | ✅ FileCatalog model |
| DB | `file_catalog` table | ✅ 110+ columns, FK to project/wave/opco/batch/dataset/entity_type |
| DB | `batches` table | ✅ FK to project, entity_type, opco |
| DB | `entity_types` table | ✅ 11 rows seeded, parent/child self-ref |
| DB | `entity_relationships` table | ✅ 6 rows seeded |
| Router | `api/v1/router.py` | ✅ All routers registered |

#### Frontend (Partially Built — this playbook completes it)

| File | Status | Notes |
|------|--------|-------|
| `src/pages/FilesPage.tsx` | ⚠️ EXISTS | Needs analysis — may be placeholder or partially wired |
| `src/hooks/useEntityTypes.ts` | ✅ EXISTS | Entity type fetching hook |
| `src/hooks/useWaveScope.ts` | ✅ EXISTS | Wave scope (OpCo + Entity assignments) |
| `src/hooks/useProjectData.ts` | ✅ EXISTS | Project context hook |
| `src/lib/api.ts` | ✅ EXISTS | Axios instance with auth interceptor |
| `src/lib/entity-types-api.ts` | ✅ EXISTS | Entity types API client |
| `src/lib/wave-scope-api.ts` | ✅ EXISTS | Wave scope API client |
| `src/lib/project-api.ts` | ✅ EXISTS | Project API client |
| `src/components/Header.tsx` | ✅ EXISTS | App header with project selector |
| `src/components/Sidebar.tsx` | ✅ EXISTS | Navigation sidebar |
| `src/contexts/AuthContext.tsx` | ✅ EXISTS | JWT auth context |

### Backend API Endpoints (File Management)

```
POST   /api/v1/files/upload              — Upload file (multipart/form-data) → MinIO
GET    /api/v1/files/                     — List files (legacy, use search instead)
POST   /api/v1/files/search              — Advanced search (30+ filters)
GET    /api/v1/files/{file_id}           — Get file detail (110+ attributes)
PATCH  /api/v1/files/{file_id}           — Update file metadata
DELETE /api/v1/files/{file_id}           — Soft/hard delete
GET    /api/v1/files/{file_id}/content   — Preview file content (JSON grid)
GET    /api/v1/files/{file_id}/download  — Download original file
GET    /api/v1/files/{file_id}/presigned-url — Time-limited download URL (1-24hr)
GET    /api/v1/files/{file_id}/minio-status — Check MinIO storage status
GET    /api/v1/files/statistics/overview  — File catalog stats (counts by status)
```

### Supporting API Endpoints (Hierarchy Selectors)

```
GET    /api/v1/waves/?project_id={id}                    — List waves for project
GET    /api/v1/waves/{wave_id}/opcos                     — List OpCos assigned to wave
GET    /api/v1/waves/{wave_id}/entities                  — List entities assigned to wave
GET    /api/v1/waves/{wave_id}/entities/tree             — Entity tree (parent + children)
GET    /api/v1/batches/?project_id={id}                  — List batches for project
POST   /api/v1/batches/                                  — Create new batch
GET    /api/v1/entity-types/                             — List all entity types (global)
GET    /api/v1/entity-types/{id}/children                — Get sub-entities
GET    /api/v1/operating-companies/?project_id={id}      — List OpCos for project
```

### Upload Form Fields (multipart/form-data)

```
file: File                          — Required: the actual file
project_id: UUID                    — Required: from AppContext
wave_id: UUID                       — Optional: cascade selector
operating_company_id: UUID          — Optional: cascade from wave
batch_id: UUID                      — Optional: existing batch OR auto-create
batch_name: string                  — Optional: name for new batch
entity_type_id: UUID                — Optional: cascade from wave entities
dataset_id: UUID                    — Optional: link to dataset
file_purpose: string                — Optional: 'migration' | 'validation' | 'test'
file_category: string               — Optional: 'master_data' | 'transactions'
file_type: string                   — Optional: override auto-detected type
file_description: string            — Optional: user notes
auto_profile: boolean               — Default true: auto-run AI profiling
```

### Upload Response (FileUploadResponse)

```json
{
  "file_id": "uuid",
  "file_path": "string",
  "minio_object_key": "string",
  "minio_object_url": "string",
  "file_size_bytes": 12345,
  "file_size_mb": "0.01",
  "sha256_hash": "string",
  "mime_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "upload_timestamp": "2026-02-07T10:00:00Z",
  "processing_status": "uploaded"
}
```

### File Detail Response (FileDetailResponse) — key fields

```json
{
  "file_id": "uuid",
  "original_filename": "DORSECustomers.xlsx",
  "file_size_bytes": 12345,
  "file_size_mb": "0.01",
  "mime_type": "...",
  "row_count": 50,
  "column_count": 23,
  "processing_status": "uploaded | profiled | cleaned | validated | transformed",
  "project_id": "uuid",
  "wave_id": "uuid",
  "operating_company_id": "uuid",
  "batch_id": "uuid",
  "entity_type_id": "uuid",
  "project_name": "DORSE Migration",
  "wave_name": "Wave 1",
  "opco_name": "US Operations",
  "entity_type_name": "Supplier",
  "upload_timestamp": "...",
  "uploaded_by": "uuid",
  "cleaning_status": "pending | in_progress | completed | failed",
  "quality_score": 85.5,
  "is_validated": false,
  "is_deleted": false,
  "is_latest_version": true,
  "version_number": 1
}
```

---

## Phase 1: Analyze Current State (Claude Code — first task)

> **Claude Code instruction:** Before writing any code, analyze the current state of the frontend files.

### Task 1.1: Read and report current FilesPage state

```
Read these files and report what exists vs what's missing:

1. frontend/src/pages/FilesPage.tsx — Is it a placeholder or does it have UI?
2. frontend/src/lib/api.ts — Does it have file upload/search/download methods?
3. frontend/src/lib/types.ts — Does it have File-related TypeScript types?
4. frontend/src/hooks/ — Is there a useFiles.ts hook?
5. frontend/src/components/ — Any FileUploader or FilePreviewGrid components?
6. frontend/src/App.tsx — Is /files route registered?

For each file, report:
- EXISTS / MISSING
- If exists: what's implemented vs what's a stub
- Key functions/components/types present
```

### Expected findings (update after analysis)

| File | Expected | Action Needed |
|------|----------|---------------|
| `FilesPage.tsx` | Likely placeholder or basic table | Rebuild with full catalog + upload |
| `useFiles.ts` | Likely MISSING | CREATE NEW |
| `files-api.ts` | Likely MISSING | CREATE NEW |
| `FileUploader.tsx` | Likely MISSING | CREATE NEW component |
| File types in `types.ts` | Likely MISSING | ADD to existing types.ts |

---

## Phase 2: TypeScript Types & API Client (NEW files)

### Task 2.1: Create `frontend/src/lib/files-types.ts`

```typescript
// File Management TypeScript types
// Derived from backend schemas: schemas/file.py + schemas/file_schemas.py

export interface FileUploadRequest {
  file: File;
  project_id: string;
  wave_id?: string;
  operating_company_id?: string;
  batch_id?: string;
  batch_name?: string;
  entity_type_id?: string;
  dataset_id?: string;
  file_purpose?: 'migration' | 'validation' | 'test' | 'reference';
  file_category?: 'master_data' | 'transactions' | 'reference' | 'config';
  file_type?: string;
  file_description?: string;
  auto_profile?: boolean;
}

export interface FileUploadResponse {
  file_id: string;
  file_path: string;
  minio_object_key: string;
  minio_object_url: string;
  file_size_bytes: number;
  file_size_mb: string | null;
  sha256_hash: string;
  mime_type: string | null;
  upload_timestamp: string;
  processing_status: string;
}

export interface FileDetail {
  file_id: string;
  original_filename: string;
  file_path: string;
  file_size_bytes: number;
  file_size_mb: string | null;
  mime_type: string | null;
  row_count: number | null;
  column_count: number | null;
  processing_status: string;
  project_id: string;
  wave_id: string | null;
  operating_company_id: string | null;
  batch_id: string | null;
  entity_type_id: string | null;
  dataset_id: string | null;
  // Display names (resolved by backend)
  project_name: string | null;
  wave_name: string | null;
  opco_name: string | null;
  entity_type_name: string | null;
  entity_type_code: string | null;
  // Timestamps
  upload_timestamp: string;
  created_at: string;
  updated_at: string;
  uploaded_by: string | null;
  // Processing status
  cleaning_status: string | null;
  quality_score: number | null;
  transformation_status: string | null;
  osm_validation_status: string | null;
  is_validated: boolean;
  validation_status: string | null;
  validation_score: number | null;
  // Versioning
  version_number: number;
  is_latest_version: boolean;
  is_deleted: boolean;
  // Classification
  file_purpose: string | null;
  file_category: string | null;
  file_type: string | null;
  file_description: string | null;
  // Ownership
  business_owner: string | null;
  technical_owner: string | null;
  data_steward: string | null;
}

export interface FileSearchRequest {
  project_id?: string;
  wave_id?: string;
  batch_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
  processing_status?: string;
  file_type?: string;
  file_category?: string;
  mime_type?: string;
  is_deleted?: boolean;
  is_latest_version?: boolean;
  search_text?: string;
  skip?: number;
  limit?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface FileSearchResponse {
  items: FileDetail[];
  total: number;
  skip: number;
  limit: number;
}

export interface FileStatistics {
  total_files: number;
  total_size_bytes: number;
  by_status: Record<string, number>;
  by_type: Record<string, number>;
  recent_uploads: number;
}

export interface FileContentResponse {
  file_id: string;
  filename: string;
  content_type: string;
  row_count: number;
  column_count: number;
  columns: string[];
  rows: Record<string, any>[];
  preview_limited: boolean;
}

export interface FileUpdateRequest {
  file_description?: string;
  file_purpose?: string;
  file_category?: string;
  file_type?: string;
  wave_id?: string;
  batch_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
  business_owner?: string;
  technical_owner?: string;
  data_steward?: string;
  is_confidential?: boolean;
  is_pii?: boolean;
  access_level?: string;
  custom_attributes?: Record<string, any>;
}

// Batch types (for cascade selector)
export interface Batch {
  id: string;
  batch_name: string;
  project_id: string;
  wave_id: string | null;
  operating_company_id: string | null;
  entity_type_id: string | null;
  status: string;
  file_count: number;
  total_record_count: number;
  created_at: string;
  updated_at: string;
  // Display names
  project_name: string | null;
  wave_name: string | null;
  opco_name: string | null;
  entity_type_name: string | null;
}
```

### Task 2.2: Create `frontend/src/lib/files-api.ts`

```typescript
// File Management API client
// Uses the existing api.ts Axios instance

import api from './api';
import type {
  FileUploadRequest,
  FileUploadResponse,
  FileDetail,
  FileSearchRequest,
  FileSearchResponse,
  FileStatistics,
  FileContentResponse,
  FileUpdateRequest,
  Batch,
} from './files-types';

// ── Upload ──────────────────────────────────────────────────────────
export async function uploadFile(req: FileUploadRequest): Promise<FileUploadResponse> {
  const formData = new FormData();
  formData.append('file', req.file);
  formData.append('project_id', req.project_id);
  if (req.wave_id) formData.append('wave_id', req.wave_id);
  if (req.operating_company_id) formData.append('operating_company_id', req.operating_company_id);
  if (req.batch_id) formData.append('batch_id', req.batch_id);
  if (req.batch_name) formData.append('batch_name', req.batch_name);
  if (req.entity_type_id) formData.append('entity_type_id', req.entity_type_id);
  if (req.dataset_id) formData.append('dataset_id', req.dataset_id);
  if (req.file_purpose) formData.append('file_purpose', req.file_purpose);
  if (req.file_category) formData.append('file_category', req.file_category);
  if (req.file_type) formData.append('file_type', req.file_type);
  if (req.file_description) formData.append('file_description', req.file_description);
  formData.append('auto_profile', String(req.auto_profile ?? true));

  const { data } = await api.post<FileUploadResponse>('/files/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

// ── Search & List ───────────────────────────────────────────────────
export async function searchFiles(req: FileSearchRequest): Promise<FileSearchResponse> {
  const { data } = await api.post<FileSearchResponse>('/files/search', req);
  return data;
}

export async function listFiles(params: {
  project_id?: string;
  wave_id?: string;
  batch_id?: string;
  status?: string;
}): Promise<FileDetail[]> {
  const { data } = await api.get<FileDetail[]>('/files/', { params });
  return data;
}

// ── Single File ─────────────────────────────────────────────────────
export async function getFileDetail(fileId: string): Promise<FileDetail> {
  const { data } = await api.get<FileDetail>(`/files/${fileId}`);
  return data;
}

export async function updateFile(fileId: string, req: FileUpdateRequest): Promise<FileDetail> {
  const { data } = await api.patch<FileDetail>(`/files/${fileId}`, req);
  return data;
}

export async function deleteFile(fileId: string, hardDelete = false): Promise<void> {
  await api.delete(`/files/${fileId}`, { params: { hard_delete: hardDelete } });
}

// ── Content & Download ──────────────────────────────────────────────
export async function getFileContent(fileId: string): Promise<FileContentResponse> {
  const { data } = await api.get<FileContentResponse>(`/files/${fileId}/content`);
  return data;
}

export async function getPresignedUrl(fileId: string, expiresHours = 1): Promise<{ url: string }> {
  const { data } = await api.get(`/files/${fileId}/presigned-url`, {
    params: { expires_hours: expiresHours },
  });
  return data;
}

export async function downloadFile(fileId: string): Promise<Blob> {
  const { data } = await api.get(`/files/${fileId}/download`, { responseType: 'blob' });
  return data;
}

// ── Storage Status ──────────────────────────────────────────────────
export async function getMinioStatus(fileId: string): Promise<any> {
  const { data } = await api.get(`/files/${fileId}/minio-status`);
  return data;
}

// ── Statistics ──────────────────────────────────────────────────────
export async function getFileStatistics(projectId?: string): Promise<FileStatistics> {
  const { data } = await api.get<FileStatistics>('/files/statistics/overview', {
    params: projectId ? { project_id: projectId } : {},
  });
  return data;
}

// ── Batches (for cascade selector) ─────────────────────────────────
export async function listBatches(params: {
  project_id?: string;
  wave_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
}): Promise<Batch[]> {
  const { data } = await api.get<Batch[]>('/batches/', { params });
  return data;
}

export async function createBatch(req: {
  batch_name: string;
  project_id: string;
  wave_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
  received_date?: string;
}): Promise<Batch> {
  const { data } = await api.post<Batch>('/batches/', req);
  return data;
}
```

---

## Phase 3: React Hook — `useFiles`

### Task 3.1: Create `frontend/src/hooks/useFiles.ts`

```typescript
// useFiles hook — wraps files-api with React state management
// Pattern: matches useProjectData, useEntityTypes, useWaveScope hooks

import { useState, useEffect, useCallback } from 'react';
import {
  searchFiles,
  uploadFile,
  getFileDetail,
  getFileContent,
  updateFile,
  deleteFile,
  getFileStatistics,
  getPresignedUrl,
  downloadFile as downloadFileApi,
  listBatches,
  createBatch,
} from '../lib/files-api';
import type {
  FileDetail,
  FileSearchRequest,
  FileSearchResponse,
  FileUploadRequest,
  FileUploadResponse,
  FileStatistics,
  FileContentResponse,
  FileUpdateRequest,
  Batch,
} from '../lib/files-types';

export function useFiles(projectId: string | null) {
  const [files, setFiles] = useState<FileDetail[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statistics, setStatistics] = useState<FileStatistics | null>(null);
  const [batches, setBatches] = useState<Batch[]>([]);

  // ── Search / List files ─────────────────────────────────────────
  const search = useCallback(async (filters: Partial<FileSearchRequest> = {}) => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await searchFiles({
        project_id: projectId,
        is_deleted: false,
        is_latest_version: true,
        limit: 50,
        sort_by: 'upload_timestamp',
        sort_order: 'desc',
        ...filters,
      });
      setFiles(resp.items);
      setTotal(resp.total);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  // ── Upload ──────────────────────────────────────────────────────
  const upload = useCallback(async (req: Omit<FileUploadRequest, 'project_id'>): Promise<FileUploadResponse | null> => {
    if (!projectId) return null;
    setError(null);
    try {
      const resp = await uploadFile({ ...req, project_id: projectId });
      // Refresh file list after upload
      await search();
      return resp;
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, [projectId, search]);

  // ── File detail ─────────────────────────────────────────────────
  const getDetail = useCallback(async (fileId: string): Promise<FileDetail | null> => {
    try {
      return await getFileDetail(fileId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, []);

  // ── File content preview ────────────────────────────────────────
  const getContent = useCallback(async (fileId: string): Promise<FileContentResponse | null> => {
    try {
      return await getFileContent(fileId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, []);

  // ── Update metadata ─────────────────────────────────────────────
  const update = useCallback(async (fileId: string, req: FileUpdateRequest): Promise<FileDetail | null> => {
    try {
      const updated = await updateFile(fileId, req);
      await search(); // refresh list
      return updated;
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, [search]);

  // ── Delete ──────────────────────────────────────────────────────
  const remove = useCallback(async (fileId: string, hard = false): Promise<boolean> => {
    try {
      await deleteFile(fileId, hard);
      await search(); // refresh list
      return true;
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return false;
    }
  }, [search]);

  // ── Download ────────────────────────────────────────────────────
  const download = useCallback(async (fileId: string, filename: string) => {
    try {
      const blob = await downloadFileApi(fileId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
    }
  }, []);

  // ── Presigned URL ───────────────────────────────────────────────
  const getDownloadUrl = useCallback(async (fileId: string, hours = 1): Promise<string | null> => {
    try {
      const { url } = await getPresignedUrl(fileId, hours);
      return url;
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, []);

  // ── Statistics ──────────────────────────────────────────────────
  const refreshStats = useCallback(async () => {
    if (!projectId) return;
    try {
      const stats = await getFileStatistics(projectId);
      setStatistics(stats);
    } catch (err: any) {
      console.warn('Failed to fetch file statistics:', err);
    }
  }, [projectId]);

  // ── Batches ─────────────────────────────────────────────────────
  const refreshBatches = useCallback(async (filters?: {
    wave_id?: string;
    operating_company_id?: string;
    entity_type_id?: string;
  }) => {
    if (!projectId) return;
    try {
      const data = await listBatches({ project_id: projectId, ...filters });
      setBatches(data);
    } catch (err: any) {
      console.warn('Failed to fetch batches:', err);
    }
  }, [projectId]);

  const addBatch = useCallback(async (name: string, opts?: {
    wave_id?: string;
    operating_company_id?: string;
    entity_type_id?: string;
  }): Promise<Batch | null> => {
    if (!projectId) return null;
    try {
      const batch = await createBatch({
        batch_name: name,
        project_id: projectId,
        ...opts,
      });
      await refreshBatches(opts);
      return batch;
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message);
      return null;
    }
  }, [projectId, refreshBatches]);

  // ── Auto-load on project change ─────────────────────────────────
  useEffect(() => {
    if (projectId) {
      search();
      refreshStats();
      refreshBatches();
    }
  }, [projectId, search, refreshStats, refreshBatches]);

  return {
    // State
    files,
    total,
    loading,
    error,
    statistics,
    batches,
    // Actions
    search,
    upload,
    getDetail,
    getContent,
    update,
    remove,
    download,
    getDownloadUrl,
    refreshStats,
    refreshBatches,
    addBatch,
    // Helpers
    clearError: () => setError(null),
  };
}
```

---

## Phase 4: UI Components

### Task 4.1: Create `frontend/src/components/FileUploader.tsx`

> **Drag-and-drop upload zone** with hierarchy cascade selectors.
> Upload form needs: Wave → OpCo → Entity → Batch cascade.

**Key behavior:**
- Project ID comes from AppContext (already selected in Header)
- Wave selector: `GET /waves/?project_id={id}`
- When Wave selected → OpCo selector: `GET /waves/{wave_id}/opcos`
- When Wave selected → Entity selector: `GET /waves/{wave_id}/entities/tree`
- Batch selector: `GET /batches/?project_id={id}&wave_id={id}&entity_type_id={id}`
- "Create New Batch" option in batch selector → inline text input
- Entities/Sub-Entities are READ-ONLY here (managed in Global Settings)
- Drop zone accepts: `.xlsx`, `.xls`, `.csv`, `.tsv`, `.json`, `.xml`
- Show upload progress bar
- On success: show toast with file_id + row_count + column_count
- Auto-refresh file catalog table

**Component props:**
```typescript
interface FileUploaderProps {
  projectId: string;
  onUploadComplete: (response: FileUploadResponse) => void;
  onClose?: () => void;
}
```

**Cascade selector logic:**
```
Wave selector → fetches waves for project
  └── OpCo selector → fetches opcos assigned to selected wave
  └── Entity selector → fetches entity tree for selected wave
       └── Shows parent entities with sub-entities as indented children
       └── Entity is DISPLAY NAME only (not editable — managed in Settings)
  └── Batch selector → filters by wave + opco + entity
       └── Option: "➕ Create New Batch" → shows inline name input
```

**Important:** Use existing hooks where available:
- `useWaveScope` for wave-level opco/entity data
- `useEntityTypes` for entity type metadata
- `useProjectData` for project-level wave listing

### Task 4.2: Create `frontend/src/components/FilePreviewGrid.tsx`

> Data grid showing file content from `GET /files/{id}/content`

**Key behavior:**
- Receives `fileId` prop
- Calls `GET /files/{file_id}/content` on mount
- Renders columns[] as table headers, rows[] as table body
- Paginated display (backend may limit preview rows)
- Column sorting (client-side on preview data)
- Search/filter within preview
- Show "Preview limited to N rows" banner if `preview_limited: true`

### Task 4.3: Create `frontend/src/components/FileDetailDrawer.tsx`

> Side drawer (Sheet) showing full file detail + content preview + actions

**Key behavior:**
- Opens from file catalog table row click
- Tabs: Overview | Content Preview | Metadata | Storage
- Overview tab: filename, size, row_count, column_count, status badges, hierarchy breadcrumb (Project → Wave → OpCo → Entity → Batch)
- Content Preview tab: uses `FilePreviewGrid` component
- Metadata tab: editable form for file_description, file_purpose, file_category, owners
- Storage tab: MinIO status from `GET /files/{id}/minio-status`
- Actions: Download, Copy Presigned URL, Delete (with confirmation)

---

## Phase 5: FilesPage — Full Implementation

### Task 5.1: Rebuild `frontend/src/pages/FilesPage.tsx`

> **PATCH or REPLACE** existing FilesPage.tsx with full implementation.

**Page layout:**
```
┌─────────────────────────────────────────────────────────┐
│ Files                                    [Upload File]  │
├─────────────────────────────────────────────────────────┤
│ Stats Cards: Total Files | Total Size | By Status       │
├─────────────────────────────────────────────────────────┤
│ Filter Bar:                                             │
│ [Wave ▾] [OpCo ▾] [Entity ▾] [Status ▾] [🔍 Search]   │
├─────────────────────────────────────────────────────────┤
│ File Catalog Table                                      │
│ ┌──────────┬────────┬──────┬────────┬────────┬────────┐ │
│ │ Filename │ Entity │ Size │ Rows   │ Status │ Upload │ │
│ ├──────────┼────────┼──────┼────────┼────────┼────────┤ │
│ │ DORSE... │ Suppl. │ 12KB │ 50     │ ●Ready │ 2m ago │ │
│ │ EBS_P... │ PO     │ 45KB │ 200    │ ●Clean │ 1h ago │ │
│ └──────────┴────────┴──────┴────────┴────────┴────────┘ │
│                                          Page 1 of 3    │
├─────────────────────────────────────────────────────────┤
│ [FileDetailDrawer — slides in from right on row click]  │
└─────────────────────────────────────────────────────────┘
```

**Implementation requirements:**
1. Get `projectId` from AppContext (same pattern as ProjectsPage)
2. Use `useFiles(projectId)` hook for all data operations
3. Stats cards from `statistics` state
4. Filter bar triggers `search()` with filter params
5. Cascade filters: Wave → OpCo → Entity (same logic as upload form)
6. Table columns: Filename, Entity Type, Wave, Size, Rows, Status, Uploaded, Actions
7. Row click → opens `FileDetailDrawer`
8. "Upload File" button → opens `FileUploader` as dialog/sheet
9. Status badges: color-coded by processing_status
10. Pagination: skip/limit from search response
11. Empty state: "No files yet. Upload your first file to get started."

**Status badge colors:**
```
uploaded   → blue
profiled   → purple
cleaned    → green
validated  → emerald
transformed → orange
failed     → red
```

---

## Phase 6: Integration & Wiring

### Task 6.1: PATCH `frontend/src/lib/types.ts`

Add file-related types if not already imported. Or re-export from `files-types.ts`:

```typescript
// Add at bottom of types.ts
export type { FileDetail, FileUploadResponse, Batch } from './files-types';
```

### Task 6.2: Verify Route Registration

Check `App.tsx` has the `/files` route pointing to `FilesPage`:

```typescript
// Should already exist — verify:
<Route path="/files" element={<FilesPage />} />
```

### Task 6.3: Verify Sidebar Link

Check `Sidebar.tsx` has the Files navigation item:

```typescript
// Should already exist — verify there's an entry like:
{ label: 'Files', icon: FileIcon, path: '/files' }
```

---

## Phase 7: Verification & Testing

### Task 7.1: TypeScript Compilation Check

```bash
cd frontend
npx tsc --noEmit
```

Fix any compilation errors before proceeding.

### Task 7.2: Manual E2E Walkthrough

```
1. Login as Admin
2. Select/create a project (e.g., DORSE_TEST)
3. Navigate to Files page
4. Verify: Stats cards show (may be zeros)
5. Verify: Empty state message shown
6. Click "Upload File"
7. Verify: Upload dialog opens with cascade selectors
8. Select Wave (if waves exist) → verify OpCo selector populates
9. Drag DORSECustomers.xlsx into upload zone
10. Verify: Upload progress shown
11. Verify: Success toast with row_count=50, column_count=23
12. Verify: File appears in catalog table
13. Click file row → verify detail drawer opens
14. Click "Content Preview" tab → verify data grid shows 50 rows
15. Click "Download" → verify file downloads
16. Apply Wave filter → verify table filters
17. Search for "DORSE" → verify search works
```

### Task 7.3: Docker Build & Deploy

```powershell
# Build frontend
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
docker compose build --no-cache frontend

# Restart
docker compose up -d frontend

# Verify
curl http://localhost:3001/files
```

---

## File Summary — What Claude Code Creates

| # | Action | Path | Type |
|---|--------|------|------|
| 1 | CREATE | `frontend/src/lib/files-types.ts` | NEW — TypeScript types |
| 2 | CREATE | `frontend/src/lib/files-api.ts` | NEW — API client |
| 3 | CREATE | `frontend/src/hooks/useFiles.ts` | NEW — React hook |
| 4 | CREATE | `frontend/src/components/FileUploader.tsx` | NEW — Upload dialog |
| 5 | CREATE | `frontend/src/components/FilePreviewGrid.tsx` | NEW — Data grid |
| 6 | CREATE | `frontend/src/components/FileDetailDrawer.tsx` | NEW — Detail panel |
| 7 | REPLACE | `frontend/src/pages/FilesPage.tsx` | REBUILD — Full page |
| 8 | PATCH | `frontend/src/lib/types.ts` | ADD re-exports |
| 9 | VERIFY | `frontend/src/App.tsx` | CHECK route exists |
| 10 | VERIFY | `frontend/src/components/Sidebar.tsx` | CHECK nav item exists |

**No backend changes required.** All 10 File Management endpoints are already built and deployed.

---

## Claude Code Usage Tips

### How to feed this playbook

```bash
# In your project directory:
claude

# Then in Claude Code:
> Read file-management-build-playbook.md and start with Phase 1
```

### Recommended sequence

1. **Phase 1 first** — Let Claude Code analyze what exists. Update the playbook findings.
2. **Phase 2-3 together** — Types + API + Hook are foundational, do them in one shot.
3. **Phase 4 one at a time** — FileUploader is the most complex. Build it, test it, then move to PreviewGrid and DetailDrawer.
4. **Phase 5 last** — FilesPage assembles everything. Only build once components are solid.
5. **Phase 6-7** — Integration checks and testing.

### If Claude Code asks questions, provide:

- **Project ID:** Get from `GET /api/v1/projects/` or the browser URL
- **Existing hook patterns:** Point it to `useProjectData.ts` or `useWaveScope.ts` as examples
- **UI component library:** shadcn/ui components in `src/components/ui/`
- **Styling:** Tailwind CSS classes, dark theme (see existing pages for patterns)

---

## Appendix: Database Schema Reference

### file_catalog table — Key columns + FKs

```
file_id              UUID PK
project_id           UUID FK → projects.id
wave_id              UUID FK → waves.id
operating_company_id UUID FK → operating_companies.id
batch_id             UUID FK → batches.id
dataset_id           UUID FK → datasets.id
entity_type_id       UUID FK → entity_types.id
original_filename    VARCHAR(500)
file_path            VARCHAR(1000)
minio_object_key     VARCHAR(1000) UNIQUE
sha256_hash          VARCHAR(64) UNIQUE
mime_type            VARCHAR(100)
file_size_bytes      BIGINT
row_count            INTEGER
column_count         INTEGER
processing_status    VARCHAR(50)
upload_timestamp     TIMESTAMPTZ
uploaded_by          UUID
is_deleted           BOOLEAN DEFAULT false
is_latest_version    BOOLEAN DEFAULT true
version_number       INTEGER DEFAULT 1
```

### batches table — Key columns

```
id                   UUID PK
project_id           UUID FK → projects.id
batch_name           VARCHAR(255)
entity_type_id       UUID FK → entity_types.id
operating_company_id UUID FK → operating_companies.id
wave_id              UUID FK → waves.id (via entity assignment)
status               VARCHAR(20) DEFAULT 'draft'
file_count           INTEGER DEFAULT 0
total_record_count   INTEGER DEFAULT 0
```

### entity_types table — Key columns (GLOBAL — managed in Settings)

```
id                    UUID PK
entity_code           VARCHAR(100) UNIQUE
entity_name           VARCHAR(255)
parent_entity_type_id UUID FK → entity_types.id (self-ref for sub-entities)
erp_module_id         UUID FK → erp_modules.id
category              VARCHAR(100) — 'MASTER' | 'TRANSACTION'
domain                VARCHAR(100) — 'PROCUREMENT' | 'HCM' | 'FINANCE'
level                 INTEGER — 1=entity, 2=sub-entity
is_standalone         BOOLEAN
```

### wave_entity_assignments table — Links entities to waves at project level

```
id                    UUID PK
wave_id               UUID FK → waves.id
entity_type_id        UUID FK → entity_types.id
operating_company_id  UUID FK → operating_companies.id (optional, NULL = all OpCos)
status                VARCHAR(20) DEFAULT 'active'
priority              INTEGER DEFAULT 0
```
