# Target System Configuration & Entity Wiring — Analysis & Build Plan

> **Date**: 2026-02-08
> **Status**: Draft v2 (revised with architectural decisions)
> **Context**: Post-File Management build — fixing Target System ↔ Entity ↔ Project wiring

---

## 0. Architectural Decisions (v2 Revisions)

These decisions supersede the original plan:

| # | Decision | Rationale |
|---|----------|-----------|
| **D1** | **Target System = Multi-select (checkboxes)** | A project can migrate data to multiple ERPs (e.g., Oracle Fusion + SAP for different regions) |
| **D2** | **Batch is a File attribute, not a Project attribute** | Batch is a label on the file. Created at file upload time, not as a project-level entity |
| **D3** | **Replace/Append is a File attribute (load_method)** | Set during file upload. "Replace" = new version of same file, "Append" = merge into existing data |
| **D4** | **Versioning nomenclature should identify file type** | e.g., `SUPPLIER_MASTER_v1_REPLACE`, `SUPPLIER_MASTER_v2_APPEND` |
| **D5** | **Remove Batches tab from ProjectsPage** | Batches are not project attributes — they appear in Files page and file upload flow only |

### Impact on Data Model

```
BEFORE:
  Project.target_system = "Oracle Fusion Cloud"    (single string)
  Batches tab on ProjectsPage                      (project attribute)
  Batch created independently from files            (standalone entity)

AFTER:
  Project ──→ (N) project_erp_systems junction     (multi-select)
  Batches tab REMOVED from ProjectsPage            (file attribute only)
  Batch created inline during file upload           (label on file)
  FileCatalog.load_method = Replace|Append          (set at upload)
  FileCatalog.version_number auto-incremented       (versioning)
```

---

## 1. Current State Analysis

### 1.1 Database — What's Seeded

#### ERP Systems (4 rows)
| system_code | system_name | vendor | modules | entities |
|---|---|---|---|---|
| ORACLE_FUSION | Oracle Fusion Cloud | Oracle | 14 | 11 (5 parent + 6 child) |
| SAP_S4HANA | SAP S/4HANA | SAP | 7 | 0 |
| NETSUITE | Oracle NetSuite | Oracle | 0 | 0 |
| WORKDAY | Workday | Workday Inc | 0 | 0 |

#### Oracle Fusion Modules (14)
AP, AR, CM, CORE_HR, FA, GL, INV, OM, PAYROLL, PO, RECRUITING, SOURCING, SUPPLIER_PORTAL, WMS

#### SAP S/4HANA Modules (7)
CO, FI, HCM, MM, PP, SD, WM

#### Entity Types (11 — all Oracle Fusion)
**Level 1 (Parents):** SUPPLIER_MASTER, CUSTOMER_MASTER, EMPLOYEE_MASTER, CHART_OF_ACCOUNTS, ITEM_MASTER
**Level 2 (Children):** SUPPLIER_SITES, SUPPLIER_CONTACTS, CUSTOMER_SITES, CUSTOMER_CONTACTS, EMPLOYEE_ASSIGNMENTS, EMPLOYEE_SALARY

### 1.2 Data Model — Key Relationships

```
ERPSystem (1) ──→ (N) ERPModule ──→ (N) EntityType
                                         ├─ parent_entity_type_id (self-ref)
                                         ├─ level (1=parent, 2=child)
                                         └─ category / domain

Project.target_system = STRING (stores system_name, NOT FK/ID)
  → Currently single-select dropdown
  → No junction table for multi-select
```

### 1.3 FileCatalog — Already Supports File-Level Attributes

The `file_catalog` table (142 columns) already has:
- `batch_id` (FK to batches) — batch as file label
- `batch_name` (denormalized) — for display
- `load_method` (varchar) — Replace/Append
- `version_number` (integer, default 1) — file versioning
- `is_latest_version` (boolean) — latest flag
- `replaced_by_file_id` (FK to file_catalog) — version chain
- `entity_type_id` (FK to entity_types) — entity association
- `entity_type_name` (denormalized) — for display
- `target_erp_system_id` (FK) — ERP system
- `target_erp_name` (denormalized) — for display

**Key insight**: The backend data model ALREADY supports everything. The gap is in the **frontend UI** which doesn't expose these fields properly.

### 1.4 Frontend — Current UI State

#### Global Settings (Settings page → ERPConfigSection)
- **ERP Systems tab**: PLACEHOLDER (no table, no CRUD)
- **ERP Modules tab**: PLACEHOLDER (no table, no CRUD)
- **Entity Types tab**: FULLY WIRED (list + tree view, create/edit/delete)

#### ProjectsPage
- **Target System**: Single-select dropdown in create/edit dialog, stores `system_name` string
- **Entities tab**: Shows global tree (all entity types), NOT filtered by project's target system
- **Batches tab**: Exists as project attribute (should be removed per D2/D5)
- **Settings tab**: Has Connections, Rules, Team, Quality sub-sections

#### FileUploader
- Creates batch inline during upload (good — aligns with D2)
- Does NOT set `load_method` (Replace/Append) — needs to be added
- Does NOT set `entity_type_id` — needs to be added

#### WaveDetailPage → Scope tab
- Entity assignment panel doesn't filter by project's target system

### 1.5 Problems Identified

| # | Problem | Impact | Decision |
|---|---------|--------|----------|
| 1 | **No Target System Config UI** — ERP Systems & Modules tabs are placeholders | Admin can't manage from UI | Step 1 |
| 2 | **Project.target_system is single string** — need multi-select | Can't support multi-ERP projects | Step 2 |
| 3 | **Entities tab shows ALL entities globally** — not filtered | Confusing for users | Step 3 |
| 4 | **Batches tab on ProjectsPage** — should be file attribute | Misplaced in UI hierarchy | Step 4 |
| 5 | **FileUploader missing load_method + entity_type** | Can't set Replace/Append or entity at upload | Step 5 |
| 6 | **Wave scope not filtered by target system** | Shows irrelevant entities | Step 6 |

---

## 2. Target Architecture

### 2.1 Conceptual Flow

```
Global Settings
  └─ Target System Configuration
       ├─ ERP Systems: List / Create / Edit / Delete (with capability badges)
       ├─ ERP Modules: Filtered by selected system, CRUD
       └─ Entity Types: Filtered by selected system → module, CRUD + tree

Project
  └─ Target Systems: MULTI-SELECT checkboxes (multiple ERPs per project)
  └─ Project Attributes:
       ├─ Overview: Quick stats + target systems display
       ├─ Waves: Wave list
       ├─ BUs: Business Unit tree
       ├─ Entities: Tree view filtered by project's target systems
       ├─ Files: File list (batches shown as file attribute, not separate tab)
       └─ Settings: Connections, Rules, Team, Quality

File Upload (FileUploader)
  └─ Required at upload:
       ├─ Entity Type: dropdown (filtered by project's target systems)
       ├─ Load Method: Replace / Append toggle
       └─ Batch: existing or create new (label only — batch_name)
  └─ Auto-computed:
       ├─ version_number: auto-increment (if Replace, increment version of same entity file)
       └─ is_latest_version: set to true, previous set to false

Wave (within Project)
  └─ Scope tab:
       ├─ Entity Assignment: filtered by project's target systems
       └─ OpCo Assignment: filtered by project
```

### 2.2 Multi-Target-System Options

| Option | Approach | Pros | Cons |
|--------|----------|------|------|
| **A** | Junction table `project_erp_systems` | Proper relational, queryable | Requires migration + new endpoints |
| **B** | JSON array in `Project.metadata_` | No migration needed | Harder to query, no FK integrity |
| **C** | Change `target_system` to JSON array column | Migration needed, simpler than junction | No FK integrity, but flexible |

**Recommended: Option A** — Junction table. Proper relational approach, supports future features like per-system configuration at project level.

```sql
CREATE TABLE project_erp_systems (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    erp_system_id UUID NOT NULL REFERENCES erp_systems(id) ON DELETE CASCADE,
    is_primary BOOLEAN DEFAULT false,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE (project_id, erp_system_id)
);
```

Keep `project.target_system` as a display/legacy field for now — populate from primary system.

---

## 3. Revised Implementation Steps

### Step 1: Target System Configuration Page (Global Settings)

**Goal**: Replace placeholder ERP Systems and ERP Modules tabs with fully functional CRUD.

**Files:**
- `frontend/src/lib/project-api.ts` — Add `erpModulesApi` client
- `frontend/src/lib/project-types.ts` — Add ERP Module types
- `frontend/src/hooks/useProjectData.ts` — Add ERP Module CRUD hooks
- `frontend/src/pages/settings/ERPConfigSection.tsx` — Wire real components
- `frontend/src/pages/settings/ERPSystemsTab.tsx` — **NEW** — ERP Systems CRUD table
- `frontend/src/pages/settings/ERPModulesTab.tsx` — **NEW** — ERP Modules CRUD table

**ERP Systems Tab:**
- Table: code, name, vendor, version, FBDI/REST/SOAP badges, active, module count
- Create/Edit dialog: all fields
- Delete: blocked if has modules

**ERP Modules Tab:**
- System filter dropdown at top
- Table: code, name, functional_area, entity count, active
- Create/Edit dialog with system pre-selected
- Delete: blocked if has entity types

### Step 2: Multi-Target-System on Project

**Goal**: Change project target system from single dropdown to multi-select checkboxes.

**Backend:**
- New migration: `project_erp_systems` junction table
- New model: `ProjectERPSystem` in `platform_models.py`
- New endpoint: `GET/POST/DELETE /api/v1/projects/{id}/erp-systems/`
- Update ProjectResponse schema to include `erp_systems: list[ERPSystemResponse]`

**Frontend:**
- `ProjectDialog`: Replace single Select with checkbox list of active ERP systems
- `ProjectResponse` type: add `erp_systems` array
- Overview tab: display all selected target systems with badges

### Step 3: Enhance Entity Types Tab + Filter by System

**Goal**: Entity Types tab in Global Settings shows system/module context. Project Entities tab filters by project's target systems.

**Backend:**
- Add `erp_system_id` filter to entity types list and hierarchy endpoints
- Join through `erp_modules` table

**Frontend (Settings):**
- EntityTypesTab: Add ERP System filter dropdown, module filter
- Create/Edit dialog: ERP Module dropdown (filtered by system)

**Frontend (ProjectsPage):**
- Entities tab: Get project's ERP system IDs → pass to hierarchy endpoint
- Shows only entities relevant to project's target systems

### Step 4: Remove Batches Tab from ProjectsPage

**Goal**: Batch is a file attribute, not a project attribute. Remove the Batches tab.

**Frontend:**
- `ProjectsPage.tsx`: Remove "Batches" from tab list and tab content
- Remove batch-related state/handlers from ProjectsPage (batchDialog, deleteBatch, etc.)
- Remove BatchDialog component (batch creation only happens in FileUploader)
- Keep batch display in FilesPage (as a column on files table)

### Step 5: Enhance FileUploader with Load Method + Entity Type

**Goal**: File upload captures entity type, load method (Replace/Append), and batch label.

**Frontend:**
- `FileUploader.tsx`: Add required fields:
  - Entity Type dropdown (filtered by project's target systems)
  - Load Method: Replace / Append radio buttons
  - Batch name (existing — keep as label)
- Send `entity_type_id`, `load_method` in upload payload
- Auto-version logic: if Replace + same entity + same project → increment version_number

**Backend:**
- File upload endpoint already accepts `entity_type_id`
- Verify `load_method` is saved to FileCatalog
- Add version auto-increment logic for Replace mode

### Step 6: Filter Wave Scope Entity Assignment

**Goal**: Wave entity assignment only shows entities from project's target systems.

**Frontend:**
- `WaveScopeTab.tsx` / `EntityAssignmentPanel.tsx`:
  - Get project's ERP systems → filter entity list
  - Only show relevant entities in assignment panel

### Step 7: Verification

- TypeScript: `cd frontend && npx tsc -b`
- Docker: rebuild base → api → frontend
- Smoke test: CRUD on Target System Config page
- Functional test: Create project with 2 target systems → verify entity filtering

---

## 4. File Inventory (Complete)

| # | File | Action | Step |
|---|------|--------|------|
| 1 | `migrations/versions/xxxx_project_erp_systems.py` | **NEW** — Junction table migration | 2 |
| 2 | `src/models/platform_models.py` | Add `ProjectERPSystem` model | 2 |
| 3 | `schemas/project.py` | Add `erp_systems` to ProjectResponse | 2 |
| 4 | `api/v1/endpoints/projects.py` | Add project ERP system assignment endpoints | 2 |
| 5 | `services/project_service.py` | Add ERP system assignment methods | 2 |
| 6 | `api/v1/endpoints/entity_types.py` | Add `erp_system_id` filter | 3 |
| 7 | `services/entity_type_service.py` | Add `erp_system_id` filter to list + hierarchy | 3 |
| 8 | `frontend/src/lib/project-api.ts` | Add `erpModulesApi` + project ERP system API | 1, 2 |
| 9 | `frontend/src/lib/project-types.ts` | Add ERP Module types + ProjectERPSystem types | 1, 2 |
| 10 | `frontend/src/hooks/useProjectData.ts` | Add ERP Module hooks + project ERP hooks | 1, 2 |
| 11 | `frontend/src/pages/settings/ERPConfigSection.tsx` | Wire real components | 1 |
| 12 | `frontend/src/pages/settings/ERPSystemsTab.tsx` | **NEW** — ERP Systems CRUD | 1 |
| 13 | `frontend/src/pages/settings/ERPModulesTab.tsx` | **NEW** — ERP Modules CRUD | 1 |
| 14 | `frontend/src/pages/settings/EntityTypesTab.tsx` | Add system/module filters | 3 |
| 15 | `frontend/src/pages/ProjectsPage.tsx` | Multi-select target systems, remove Batches tab, filter entities | 2, 3, 4 |
| 16 | `frontend/src/components/FileUploader.tsx` | Add entity_type + load_method fields | 5 |
| 17 | `frontend/src/pages/projects/WaveScopeTab.tsx` | Filter entity assignment | 6 |

---

## 5. Dependencies Between Steps

```
Step 1 (Target System Config page — Global Settings)
  └─ Independent — build first
  └─ Creates: erpModulesApi, module types, module hooks

Step 2 (Multi-Target-System on Project)
  └─ Independent of Step 1 (but shares ERP system hooks)
  └─ Creates: junction table, project ERP endpoints, frontend multi-select

Step 3 (Entity Types filtering)
  └─ Backend: depends on nothing (add erp_system_id filter)
  └─ Frontend Settings: depends on Step 1 (module hooks)
  └─ Frontend ProjectsPage: depends on Step 2 (project ERP system IDs)

Step 4 (Remove Batches tab from ProjectsPage)
  └─ Independent — pure removal
  └─ Can be done anytime

Step 5 (FileUploader enhancements)
  └─ Depends on Step 3 (entity types filtered by project's systems)
  └─ Depends on Step 2 (project has ERP system IDs)

Step 6 (Wave scope filtering)
  └─ Depends on Step 2 + Step 3 (project ERP IDs + entity filtering)

Step 7 (Verification)
  └─ After all steps
```

**Recommended build order**: 1 → 2 → 3 → 4 → 5 → 6 → 7

---

## 6. Existing Backend Support

### Endpoints Already Built (No changes needed)
- `GET/POST/PUT/DELETE /api/v1/erp-systems/` — Full CRUD
- `GET/POST/PUT/DELETE /api/v1/erp-modules/` — Full CRUD + hierarchy
- `GET/POST/PUT/DELETE /api/v1/entity-types/` — Full CRUD + hierarchy + level filter

### FileCatalog Already Supports
- `batch_id` + `batch_name` — batch as file label
- `load_method` — Replace/Append
- `version_number` + `is_latest_version` + `replaced_by_file_id` — versioning
- `entity_type_id` + `entity_type_name` — entity association
- `target_erp_system_id` + `target_erp_name` — ERP system per file

### Frontend Hooks Already Built
- `useERPSystems()`, `useCreateERPSystem()`, `useUpdateERPSystem()`, `useDeleteERPSystem()`
- `useEntityTypes(params)`, `useEntityTypeHierarchy(erpModuleId)`
- `useCreateEntityType()`, `useUpdateEntityType()`, `useDeleteEntityType()`

### Need to Create
- `erpModulesApi` client + hooks (frontend)
- `project_erp_systems` junction table + model + endpoints (backend)
- `erp_system_id` filter on entity types endpoints (backend)
