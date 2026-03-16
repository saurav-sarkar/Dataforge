# File Management — Claude Code Build Steps

> **Purpose:** Break the file-management-build-playbook.md into small, context-friendly
> sessions so Claude Code never exhausts its context window.
>
> **Rule:** Each step is ONE Claude Code session. Start fresh (`/clear`) between steps.
> Each step reads only the files it needs — never the whole playbook.

---

## Pre-Build Findings (Phase 1 — DONE)

| Item | Status | Notes |
|------|--------|-------|
| `FilesPage.tsx` | EXISTS — UI stub | Hardcoded mock data, no API calls |
| `api.ts` filesApi | EXISTS — partial | list/get/getContent/upload only |
| `project-api.ts` filesApi | EXISTS — partial | list/get/delete/download/statistics |
| `project-api.ts` batchesApi | EXISTS — 7 endpoints | Full CRUD already built |
| `types.ts` FileResponse | EXISTS — basic | 16 fields, missing 90+ from backend |
| `project-types.ts` | EXISTS | Has `FileCatalogResponse`, `FileListParams`, `BatchResponse` |
| `useProjectData.ts` | EXISTS | React Query hooks, has `useFiles()` query but basic |
| `useFiles.ts` (standalone) | MISSING | Need dedicated file management hook |
| File components | MISSING | No FileUploader, FilePreviewGrid, FileDetailDrawer |
| Route registration | EXISTS | Wired in AppShell page map as `files: FilesPage` |
| Hook pattern | React Query | Uses `@tanstack/react-query` — NOT raw useState |
| API adapter pattern | `api` from `api.ts` | Wraps fetch, returns `{ data: T }` |
| Existing project-api | `request()` from `project-api.ts` | Alternative fetch wrapper, used by useProjectData |

### Critical Pattern Notes

1. **Two API layers exist.** `api.ts` has a simple `filesApi` object. `project-api.ts` has a
   more complete `filesApi` with `request()` helper. The new `files-api.ts` should use
   the `api` adapter from `api.ts` (same as `wave-scope-api.ts` pattern).

2. **Hooks use React Query.** `useProjectData.ts` uses `useQuery`/`useMutation` from
   `@tanstack/react-query`. The new `useFiles.ts` must follow this pattern, NOT raw
   `useState`/`useCallback` as shown in the playbook.

3. **The playbook's code samples are starting points, not copy-paste.** Adapt them to
   match the actual codebase patterns discovered above.

---

## Step 1 — Types File (`files-types.ts`)

**Session scope:** Create the TypeScript types file only.
**Context needed:** Read 2 files, write 1 file.
**Estimated tokens:** Small session.

### Prompt to give Claude Code:

```
Read these 2 files for pattern reference:
1. frontend/src/lib/project-types.ts (lines 1-50, see BatchResponse, FileCatalogResponse)
2. docs/file-management-build-playbook.md (Phase 2, Task 2.1 — the types section)

Then CREATE frontend/src/lib/files-types.ts with these types:
- FileUploadRequest (multipart form fields)
- FileUploadResponse (upload result)
- FileDetail (110+ field detail response)
- FileSearchRequest (30+ filter fields for POST /files/search)
- FileSearchResponse (paginated search result)
- FileStatistics (overview stats)
- FileContentResponse (preview grid data)
- FileUpdateRequest (PATCH metadata)
- Batch (for cascade selector — may re-export from project-types if already there)

Match the playbook's type definitions but cross-check field names against
the backend schemas in docs/file-management-build-playbook.md section "File Detail Response".
```

### Done when:
- `frontend/src/lib/files-types.ts` exists with all 9 interfaces
- No import errors

---

## Step 2 — API Client (`files-api.ts`)

**Session scope:** Create the API client file only.
**Context needed:** Read 3 files, write 1 file.
**Estimated tokens:** Small session.

### Prompt to give Claude Code:

```
Read these files for pattern reference:
1. frontend/src/lib/wave-scope-api.ts (first 60 lines — see how it imports { api } from './api')
2. frontend/src/lib/files-types.ts (the file we just created)
3. docs/file-management-build-playbook.md (Phase 2, Task 2.2 — the API client section)

Then CREATE frontend/src/lib/files-api.ts with these functions:

Upload:
  uploadFile(req: FileUploadRequest) → POST /files/upload (multipart/form-data)
    - Use FormData, append all optional fields if present
    - Do NOT set Content-Type header (let browser set boundary)
    - Use getStoredToken() from api.ts for auth header

Search & List:
  searchFiles(req: FileSearchRequest) → POST /files/search
  listFiles(params) → GET /files/

Single File:
  getFileDetail(fileId) → GET /files/{id}
  updateFile(fileId, req) → PATCH /files/{id}
  deleteFile(fileId, hardDelete?) → DELETE /files/{id}

Content & Download:
  getFileContent(fileId) → GET /files/{id}/content
  getPresignedUrl(fileId, expiresHours?) → GET /files/{id}/presigned-url
  downloadFile(fileId) → GET /files/{id}/download (returns blob)

Storage & Stats:
  getMinioStatus(fileId) → GET /files/{id}/minio-status
  getFileStatistics(projectId?) → GET /files/statistics/overview

Batches:
  listBatches(params) → GET /batches/
  createBatch(req) → POST /batches/

IMPORTANT: Use the { api } adapter from './api' (same pattern as wave-scope-api.ts).
The api adapter already prepends /api/v1 so use relative paths like '/files/upload'.
For upload, use raw fetch() with getStoredToken() since multipart needs special handling
(same pattern as the existing filesApi.upload in api.ts lines 321-343).
```

### Done when:
- `frontend/src/lib/files-api.ts` exists with all 14 functions
- Imports resolve correctly from `files-types.ts` and `api.ts`

---

## Step 3 — React Hook (`useFiles.ts`)

**Session scope:** Create the React Query hook only.
**Context needed:** Read 3 files, write 1 file.
**Estimated tokens:** Medium session.

### Prompt to give Claude Code:

```
Read these files for pattern reference:
1. frontend/src/hooks/useProjectData.ts (first 80 lines — see React Query pattern, queryKeys)
2. frontend/src/hooks/useWaveScope.ts (first 60 lines — see hook structure)
3. frontend/src/lib/files-api.ts (our new API client)

Then CREATE frontend/src/hooks/useFiles.ts following the React Query pattern:

Query keys:
  fileKeys = {
    all: ['files'],
    list: (projectId) => ['files', 'list', projectId],
    search: (projectId, filters) => ['files', 'search', projectId, filters],
    detail: (fileId) => ['files', 'detail', fileId],
    content: (fileId) => ['files', 'content', fileId],
    statistics: (projectId) => ['files', 'statistics', projectId],
    batches: (projectId, filters) => ['batches', projectId, filters],
  }

Hooks to create:
  useFileSearch(projectId, filters) — useQuery wrapping searchFiles()
  useFileDetail(fileId) — useQuery wrapping getFileDetail()
  useFileContent(fileId) — useQuery wrapping getFileContent(), enabled only when fileId set
  useFileStatistics(projectId) — useQuery wrapping getFileStatistics()
  useBatches(projectId, filters) — useQuery wrapping listBatches()
  useUploadFile() — useMutation wrapping uploadFile(), invalidates file list on success
  useUpdateFile() — useMutation wrapping updateFile(), invalidates file list + detail
  useDeleteFile() — useMutation wrapping deleteFile(), invalidates file list
  useCreateBatch() — useMutation wrapping createBatch(), invalidates batches
  useDownloadFile() — callback function (not a query) that fetches blob + triggers download

CRITICAL: Follow React Query pattern from useProjectData.ts, NOT useState pattern.
Use useQuery with enabled flag, useMutation with onSuccess invalidation.
```

### Done when:
- `frontend/src/hooks/useFiles.ts` exists with all 10 hooks
- Uses `@tanstack/react-query` imports
- Proper cache invalidation on mutations

---

## Step 4 — FileUploader Component

**Session scope:** Create the upload dialog component only.
**Context needed:** Read 4 files, write 1 file.
**Estimated tokens:** Large session (most complex component).

### Prompt to give Claude Code:

```
Read these files:
1. frontend/src/hooks/useFiles.ts (our new hook — see useUploadFile, useBatches)
2. frontend/src/hooks/useWaveScope.ts (for wave → opco → entity cascade)
3. frontend/src/hooks/useProjectData.ts (for useWaves query)
4. frontend/src/lib/files-types.ts (FileUploadRequest shape)

Also scan for available UI components:
  ls frontend/src/components/ui/

Then CREATE frontend/src/components/FileUploader.tsx:

Props:
  interface FileUploaderProps {
    projectId: string
    onUploadComplete: (response: FileUploadResponse) => void
    onClose?: () => void
  }

Requirements:
1. Dialog/Sheet overlay with drag-and-drop zone
2. Accepts: .xlsx, .xls, .csv, .tsv, .json, .xml (max 100MB)
3. Cascade selectors (each filters the next):
   - Wave selector → GET /waves/?project_id={id}
   - OpCo selector → GET /waves/{wave_id}/opcos (only when wave selected)
   - Entity selector → GET /waves/{wave_id}/entities/tree (only when wave selected)
     - Show parent entities with sub-entities indented
     - Entities are READ-ONLY display (managed in Global Settings)
   - Batch selector → GET /batches/?project_id&wave_id&entity_type_id
     - Include "Create New Batch" option → inline text input
4. Optional fields: file_purpose, file_category, file_description
5. Upload progress indicator
6. Success: toast with file_id + row/column counts, call onUploadComplete
7. Error: display error message inline

Use existing hooks: useUploadFile(), useBatches(), useCreateBatch() from useFiles.ts.
Use useWaves() from useProjectData.ts for wave list.
Use wave-scope-api.ts functions for opco/entity cascade data.
Use shadcn/ui components (Dialog, Select, Button, Input, Label, etc.).
Dark theme Tailwind styling matching existing pages.
```

### Done when:
- `frontend/src/components/FileUploader.tsx` exists
- Cascade selectors wire correctly
- Upload mutation triggers with FormData

---

## Step 5 — FilePreviewGrid Component

**Session scope:** Create the data preview grid only.
**Context needed:** Read 2 files, write 1 file.
**Estimated tokens:** Small session.

### Prompt to give Claude Code:

```
Read these files:
1. frontend/src/hooks/useFiles.ts (see useFileContent hook)
2. frontend/src/lib/files-types.ts (see FileContentResponse)

Then CREATE frontend/src/components/FilePreviewGrid.tsx:

Props:
  interface FilePreviewGridProps {
    fileId: string
  }

Requirements:
1. Call useFileContent(fileId) to fetch data
2. Render columns[] as table headers, rows[] as table body
3. Loading skeleton while fetching
4. "Preview limited to N rows" banner if preview_limited is true
5. Client-side column sorting (click header to sort)
6. Search/filter input to filter visible rows
7. Use shadcn Table components
8. Handle empty state and error state
9. Monospace font for data cells, compact row height
10. Horizontal scroll for wide tables
```

### Done when:
- `frontend/src/components/FilePreviewGrid.tsx` exists
- Renders tabular data from API response
- Sorting and filtering work client-side

---

## Step 6 — FileDetailDrawer Component

**Session scope:** Create the detail side drawer only.
**Context needed:** Read 4 files, write 1 file.
**Estimated tokens:** Medium-large session.

### Prompt to give Claude Code:

```
Read these files:
1. frontend/src/hooks/useFiles.ts (useFileDetail, useFileContent, useUpdateFile, useDeleteFile, useDownloadFile)
2. frontend/src/components/FilePreviewGrid.tsx (import it for Content Preview tab)
3. frontend/src/lib/files-types.ts (FileDetail, FileUpdateRequest)
4. frontend/src/components/ui/ — check what Sheet/Drawer component exists (ls the directory)

Then CREATE frontend/src/components/FileDetailDrawer.tsx:

Props:
  interface FileDetailDrawerProps {
    fileId: string | null   // null = closed
    onClose: () => void
  }

Requirements:
1. Side drawer (Sheet) that slides in from the right
2. Fetch full detail via useFileDetail(fileId) when opened
3. Tabs: Overview | Content Preview | Metadata | Storage

Overview tab:
  - Filename, file type icon, size (formatted), row_count, column_count
  - Status badges (processing_status, cleaning_status, validation_status)
  - Hierarchy breadcrumb: Project → Wave → OpCo → Entity → Batch (using resolved names from FileDetail)
  - Version info: version_number, is_latest_version
  - Timestamps: uploaded, created, updated

Content Preview tab:
  - Embed <FilePreviewGrid fileId={fileId} />

Metadata tab:
  - Editable form for: file_description, file_purpose, file_category
  - Editable: business_owner, technical_owner, data_steward
  - Save button → useUpdateFile mutation

Storage tab:
  - MinIO status from GET /files/{id}/minio-status
  - Show: object_key, bucket, size, last_modified
  - Copy presigned URL button

Actions (in drawer header):
  - Download button → useDownloadFile
  - Delete button → confirmation dialog → useDeleteFile → onClose
```

### Done when:
- `frontend/src/components/FileDetailDrawer.tsx` exists
- All 4 tabs render correctly
- Metadata save and delete actions work

---

## Step 7 — FilesPage Rebuild

**Session scope:** Replace the existing FilesPage with full implementation.
**Context needed:** Read 5 files, write 1 file.
**Estimated tokens:** Large session.

### Prompt to give Claude Code:

```
Read these files:
1. frontend/src/pages/FilesPage.tsx (current stub — will be REPLACED)
2. frontend/src/hooks/useFiles.ts (all the hooks we created)
3. frontend/src/components/FileUploader.tsx (upload dialog)
4. frontend/src/components/FileDetailDrawer.tsx (detail drawer)
5. frontend/src/pages/ProjectsPage.tsx (first 40 lines — see how it gets projectId from context)

Then REPLACE frontend/src/pages/FilesPage.tsx with full implementation:

Page layout (top to bottom):
1. Header row: "File Management" title + "Upload Files" button
2. Stats cards row: Total Files | Total Size | By Status breakdown
3. Filter bar: [Wave ▾] [OpCo ▾] [Entity ▾] [Status ▾] [Search input]
4. File catalog table (data from useFileSearch)
5. Pagination controls
6. FileDetailDrawer (opens on row click)
7. FileUploader dialog (opens on Upload button click)

Implementation:
- Get projectId from AppContext (same as ProjectsPage)
- useFileSearch(projectId, filters) for the table
- useFileStatistics(projectId) for stats cards
- Filter bar uses cascade: Wave→OpCo→Entity (same pattern as FileUploader)
- Table columns: Filename | Entity Type | Wave | OpCo | Size | Rows | Status | Uploaded | Actions
- Row click → setSelectedFileId → opens FileDetailDrawer
- "Upload Files" button → setShowUpload(true) → opens FileUploader
- Status badges color-coded:
    uploaded=blue, profiled=purple, cleaned=green,
    validated=emerald, transformed=orange, failed=red
- Empty state: "No files yet. Upload your first file to get started."
- Loading skeleton while fetching
- Pagination: page/page_size from search response

Remove ALL hardcoded mock data. Everything must come from API.
```

### Done when:
- `frontend/src/pages/FilesPage.tsx` is fully rebuilt
- No hardcoded mock data remains
- Stats, filters, table, drawer, and uploader all wired

---

## Step 8 — Integration Wiring & Type Exports

**Session scope:** Patch existing files for integration.
**Context needed:** Read 3 files, edit 2 files.
**Estimated tokens:** Tiny session.

### Prompt to give Claude Code:

```
Read and patch these files:

1. frontend/src/lib/types.ts
   - Add at the bottom: re-export key types from files-types.ts
     export type { FileDetail, FileUploadResponse, FileSearchRequest, Batch } from './files-types'

2. frontend/src/layouts/AppShell.tsx
   - Verify FilesPage import exists and is mapped to 'files' key
   - If not, add it

3. frontend/src/components/Sidebar.tsx
   - Verify there's a "Files" or "File Management" nav item pointing to 'files'
   - If not, add it with a file icon

Only make changes if something is missing. Report what you found and what you changed.
```

### Done when:
- Types re-exported
- Route and sidebar confirmed working

---

## Step 9 — TypeScript Compilation Check

**Session scope:** Fix any TS errors.
**Context needed:** Minimal — just run compiler.
**Estimated tokens:** Small session (may grow if many errors).

### Prompt to give Claude Code:

```
Run TypeScript compilation check:
  cd frontend && npx tsc --noEmit

Fix any errors. Common issues to watch for:
- Import paths (files-types.ts, files-api.ts, useFiles.ts)
- api adapter shape mismatch (api.post returns { data } wrapper)
- React Query hook signatures
- Missing UI component imports from shadcn

Fix each error, re-run tsc, repeat until clean.
```

### Done when:
- `npx tsc --noEmit` passes with zero errors

---

## Step 10 — Docker Build & Smoke Test

**Session scope:** Build and verify in Docker.
**Context needed:** Minimal.
**Estimated tokens:** Small session.

### Prompt to give Claude Code:

```
Build and deploy the frontend:

1. cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
2. docker compose build --no-cache frontend
3. docker compose up -d frontend
4. Verify: curl http://localhost:3001

If build fails, read the error and fix the source file.
Do NOT modify Docker or nginx configs — only fix TypeScript/React code.

Report build status: PASS or FAIL with details.
```

### Done when:
- Frontend container builds and starts
- Page loads without console errors

---

## Context Management Rules

### Between each step:
1. **Run `/clear`** in Claude Code to reset context
2. **Start with the prompt** from the next step — it lists exactly which files to read
3. **Do NOT paste the full playbook** — each step is self-contained
4. **If a step fails mid-way**, note where it stopped and resume with a targeted prompt

### If context gets heavy mid-step:
- Run `/clear` and give a focused resume prompt:
  ```
  I'm in Step N of the file management build. The file [X] is partially done.
  Read [X] and continue from [specific point].
  ```

### Step dependency chain:
```
Step 1 (types) ──→ Step 2 (api) ──→ Step 3 (hook)
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
              Step 4 (uploader)   Step 5 (grid)    Step 6 (drawer)
                    │                   │                   │
                    └───────────────────┼───────────────────┘
                                        ▼
                                  Step 7 (page)
                                        ▼
                                  Step 8 (wiring)
                                        ▼
                                  Step 9 (tsc check)
                                        ▼
                                  Step 10 (docker)
```

Steps 4, 5, 6 can be done in **any order** (they're independent).
Steps 1→2→3 must be sequential.
Steps 7→8→9→10 must be sequential.

---

## Files Created / Modified Summary

| Step | Action  | File | Size Est. |
|------|---------|------|-----------|
| 1 | CREATE | `frontend/src/lib/files-types.ts` | ~150 lines |
| 2 | CREATE | `frontend/src/lib/files-api.ts` | ~180 lines |
| 3 | CREATE | `frontend/src/hooks/useFiles.ts` | ~200 lines |
| 4 | CREATE | `frontend/src/components/FileUploader.tsx` | ~300 lines |
| 5 | CREATE | `frontend/src/components/FilePreviewGrid.tsx` | ~150 lines |
| 6 | CREATE | `frontend/src/components/FileDetailDrawer.tsx` | ~350 lines |
| 7 | REPLACE | `frontend/src/pages/FilesPage.tsx` | ~400 lines |
| 8 | PATCH | `types.ts`, `AppShell.tsx`, `Sidebar.tsx` | ~10 lines each |
| 9 | FIX | Any files with TS errors | varies |
| 10 | VERIFY | Docker build | no code changes |

**Total new code:** ~1,730 lines across 7 new files + 3 patches.
**No backend changes required.**
