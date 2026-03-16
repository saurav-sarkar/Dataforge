# DataForge AI — Unified Data Pipeline Page & Sidebar Redesign

**Created:** 2026-03-04
**Status:** Planning
**Owner:** Frontend Team
**Target:** Single-page pipeline experience with entity-scoped context

---

## Table of Contents

1. [Phase Tracker Dashboard](#phase-tracker-dashboard) *(start here for status)*
2. [Executive Summary](#executive-summary)
3. [Current State Analysis](#current-state-analysis)
4. [Phase 1: Pipeline Context + Context Bar + Stage Rail + Basic Page](#phase-1)
5. [Phase 2: Sidebar Reorganization](#phase-2)
6. [Phase 3: Embed Existing Pages as Sub-Activities](#phase-3)
7. [Phase 4: Entity-Specific Filtering](#phase-4)
8. [Risk Register](#risk-register)
9. [Phase Tracking Checklist](#phase-tracking-checklist)

---

## Phase Tracker Dashboard

> **Last Updated:** 2026-03-04 | **Overall Status:** Phase 4 COMPLETED

### Phase Summary

| Phase | Title | Status | Start | End | Files New | Files Modified | Blockers |
|-------|-------|--------|-------|-----|-----------|----------------|----------|
| **Phase 1** | Pipeline Context + Context Bar + Stage Rail | `COMPLETED` | 2026-03-04 | 2026-03-04 | 9 | 2 | None |
| **Phase 2** | Sidebar Reorganization | `COMPLETED` | 2026-03-04 | 2026-03-04 | 1 | 3 | Phase 1 (done) |
| **Phase 3** | Embed Existing Pages as Sub-Activities | `COMPLETED` | 2026-03-04 | 2026-03-04 | 0 | 6 | Phase 1 (done) |
| **Phase 4** | Entity-Specific Filtering | `COMPLETED` | 2026-03-04 | 2026-03-04 | 1 | 6 | Phase 3 (done) |

**Status Legend:** `NOT STARTED` → `IN PROGRESS` → `COMPLETED` → `VERIFIED`

---

### Phase 1 Tracker — Pipeline Context + Context Bar + Stage Rail

| # | Deliverable | Type | File Path | Status | Notes |
|---|-------------|------|-----------|--------|-------|
| 1.1 | Pipeline type definitions | New | `frontend/src/lib/pipeline-types.ts` | `COMPLETED` | 11 stages, 16 sub-activities, helper fns |
| 1.2 | Pipeline context provider | New | `frontend/src/contexts/PipelineContext.tsx` | `COMPLETED` | Cascading resets, localStorage, usePipelineOptional() |
| 1.3 | Pipeline context hook | New | `frontend/src/hooks/usePipelineContext.ts` | `COMPLETED` | Bidirectional sync with AppContext |
| 1.4 | Context bar component | New | `frontend/src/components/pipeline/PipelineContextBar.tsx` | `COMPLETED` | 6 selectors, uses supported_load_methods |
| 1.5 | Stage rail component | New | `frontend/src/components/pipeline/PipelineStageRail.tsx` | `COMPLETED` | Active/past/future state colors |
| 1.6 | Sub-activity tabs | New | `frontend/src/components/pipeline/PipelineSubActivityTabs.tsx` | `COMPLETED` | Hidden for single-activity stages |
| 1.7 | Placeholder panel | New | `frontend/src/components/pipeline/PlaceholderPanel.tsx` | `COMPLETED` | "Coming Soon" card with icon |
| 1.8 | Pipeline content area | New | `frontend/src/components/pipeline/PipelineContent.tsx` | `COMPLETED` | Placeholder cards for Phase 3 |
| 1.9 | Data Pipeline page | New | `frontend/src/pages/DataPipelinePage.tsx` | `COMPLETED` | PipelineProvider wraps inner layout |
| 1.10 | AppShell page entry | Modify | `frontend/src/layouts/AppShell.tsx` | `COMPLETED` | Lazy-loaded DataPipelinePage |
| 1.11 | Header page title | Modify | `frontend/src/components/Header.tsx` | `COMPLETED` | Added to PROJECT_PAGES + pageTitles |
| 1.12 | TypeScript build check | Verify | — | `COMPLETED` | `tsc -b` clean — zero errors |
| 1.13 | Smoke test: cascading selectors | Verify | — | `PENDING` | Requires running app |
| 1.14 | Smoke test: stage rail navigation | Verify | — | `PENDING` | Requires running app |
| 1.15 | Commit Phase 1 | Milestone | — | `PENDING` | Awaiting user approval |

**Phase 1 Progress:** 12 / 15 complete (3 pending: smoke tests + commit)

---

### Phase 2 Tracker — Sidebar Reorganization

| # | Deliverable | Type | File Path | Status | Notes |
|---|-------------|------|-----------|--------|-------|
| 2.1 | Reference Table Manager page | New | `frontend/src/pages/ReferenceTableManagerPage.tsx` | `COMPLETED` | 3 tabs: Ref Tables + Fusion Refs + Extraction Templates |
| 2.2 | Sidebar nav restructure | Modify | `frontend/src/components/Sidebar.tsx` | `COMPLETED` | 9→6 sections, 27→15 items, unused icon imports cleaned |
| 2.3 | AppShell reference-manager entry | Modify | `frontend/src/layouts/AppShell.tsx` | `COMPLETED` | Lazy-loaded ReferenceTableManagerPage |
| 2.4 | Header titles update | Modify | `frontend/src/components/Header.tsx` | `COMPLETED` | reference-manager breadcrumb added |
| 2.5 | Backward compat: old page IDs | Verify | — | `COMPLETED` | All 26 original page IDs preserved in AppShell |
| 2.6 | Command palette verification | Verify | — | `PENDING` | Requires running app |
| 2.7 | TypeScript build check | Verify | — | `COMPLETED` | `tsc -b` clean — zero errors |
| 2.8 | Commit Phase 2 | Milestone | — | `PENDING` | Awaiting user approval |

**Phase 2 Progress:** 6 / 8 complete (2 pending: command palette smoke test + commit)

---

### Phase 3 Tracker — Embed Existing Pages as Sub-Activities

| # | Deliverable | Type | File Path | Status | Notes |
|---|-------------|------|-----------|--------|-------|
| 3.1 | Audit target pages for height patterns | Research | Multiple pages | `COMPLETED` | 5 pages need fix, 4 are fine (Files, Profiling, LoadExecution, Reports) |
| 3.2 | PipelineContent lazy imports | Modify | `frontend/src/components/pipeline/PipelineContent.tsx` | `COMPLETED` | 9 lazy components, CSS var `--pipeline-chrome-offset` approach |
| 3.3 | CleansingPage height fix | Modify | `frontend/src/pages/CleansingPage.tsx` | `COMPLETED` | `calc(100vh - var(--pipeline-chrome-offset, 0px) - 340px)` |
| 3.4 | SourceTablesPage height fix | Modify | `frontend/src/pages/SourceTablesPage.tsx` | `COMPLETED` | `calc(100vh - var(--pipeline-chrome-offset, 0px) - 280px)` |
| 3.5 | TransformationsPage height fix | Modify | `frontend/src/pages/TransformationsPage.tsx` | `COMPLETED` | `calc(100vh - var(--pipeline-chrome-offset, 0px) - 340px)` |
| 3.6 | MappingPage height fix | Modify | `frontend/src/pages/MappingPage.tsx` | `COMPLETED` | Tailwind `max-h-[...]` → inline style with CSS var |
| 3.6b | CrosswalkMappingPage height fix | Modify | `frontend/src/pages/CrosswalkMappingPage.tsx` | `COMPLETED` | `calc(100vh - var(--pipeline-chrome-offset, 0px) - 260px)` |
| 3.7 | Embedded page render test | Verify | — | `PENDING` | Requires running app |
| 3.8 | TypeScript build check | Verify | — | `COMPLETED` | `tsc -b` clean — zero errors |
| 3.9 | Commit Phase 3 | Milestone | — | `PENDING` | Awaiting user approval |

**Phase 3 Progress:** 8 / 10 complete (2 pending: render test + commit)

---

### Phase 4 Tracker — Entity-Specific Filtering

| # | Deliverable | Type | File Path | Status | Notes |
|---|-------------|------|-----------|--------|-------|
| 4.1 | Pipeline filters hook | New | `frontend/src/hooks/usePipelineFilters.ts` | `COMPLETED` | Returns entityTypeId, erpModuleId, erpSystemId, isInPipeline |
| 4.2 | Backend filter audit | Research | `api/v1/endpoints/` | `COMPLETED` | Most endpoints lack entity_type_id; client-side filtering used |
| 4.3 | Backend entity_type_id params | Modify | Backend endpoints (if needed) | `SKIPPED` | Client-side filtering sufficient; items already carry entity_type_id |
| 4.4 | FilesPage filter wiring | Modify | `frontend/src/pages/FilesPage.tsx` | `COMPLETED` | entity_type_ids injected into FileSearchRequest via useMemo |
| 4.5 | SourceTablesPage filter wiring | Modify | `frontend/src/pages/SourceTablesPage.tsx` | `COMPLETED` | Client-side filter on allTables by entity_type_id |
| 4.6 | CleansingPage filter wiring | Modify | `frontend/src/pages/CleansingPage.tsx` | `COMPLETED` | Client-side filter on allTables by entity_type_id |
| 4.7 | MappingPage filter wiring | Modify | `frontend/src/pages/MappingPage.tsx` + backend + API type | `COMPLETED` | Backend SQL + query param added; `MappingListItem.entity_type_id` added; API passes filter server-side |
| 4.7b | TransformationsPage filter wiring | Modify | `frontend/src/pages/TransformationsPage.tsx` | `COMPLETED` | Client-side filter on allTables by entity_type_id |
| 4.8 | LoadExecutionPage filter wiring | Modify | `frontend/src/pages/LoadExecutionPage.tsx` | `COMPLETED` | Client-side filter on allEndpoints by entity_type_id |
| 4.9 | ProfilingPage filter wiring | Modify | `frontend/src/pages/ProfilingPage.tsx` | `COMPLETED` | useEffect syncs pipelineEntityTypeId → local entityTypeId state |
| 4.10 | Entity filtering test | Verify | — | `PENDING` | Requires running app |
| 4.11 | TypeScript build check | Verify | — | `COMPLETED` | `tsc -b` clean — zero errors |
| 4.12 | Commit Phase 4 | Milestone | — | `PENDING` | Awaiting user approval |

**Phase 4 Progress:** 10 / 13 complete (2 pending: smoke test + commit, 1 skipped)

---

### Implementation Log

> Update this section after each phase completion with timestamps, commit hashes, and any deviations from plan.

| Date | Phase | Action | Commit | Deviation from Plan |
|------|-------|--------|--------|---------------------|
| 2026-03-04 | Phase 1 | Created 9 new files + modified 2. `tsc -b` clean. | pending | Used `supported_load_methods` field (better than api_endpoint check). Added `usePipelineOptional()` for Phase 4. |
| 2026-03-04 | Phase 2 | Created 1 new file + modified 3. `tsc -b` clean. | pending | Sidebar has 15 items (not 16 as originally estimated — plan's listed items were exactly 15). Removed hardcoded badge from governance. |
| 2026-03-04 | Phase 3 | Modified 6 files (PipelineContent + 5 page height fixes). `tsc -b` clean. | pending | Used CSS custom property `--pipeline-chrome-offset` instead of flex-based layout (less invasive, backward compatible). CrosswalkMappingPage also needed fix (not in original plan). |
| 2026-03-04 | Phase 4 | Created 1 new file + modified 6 pages. `tsc -b` clean. | pending | Client-side filtering used (no backend changes). MappingPage skipped (lacks entity_type_id on MappingListItem). TransformationsPage added (not in original plan). ProfilingPage syncs pipeline entity to local state. |
| 2026-03-04 | Post | Page title audit: added 9 missing titles to Header.tsx pageTitles. Updated breadcrumbs to reflect pipeline stage grouping (e.g., `['Data Pipeline', 'Acquire']`). | pending | `source-tables`, `discovery`, `oracle-data-viewer`, `reference-tables`, `ai-gateway`, `ai-dashboard`, `global-references`, `fusion-references`, `crosswalk-mapping` were missing. |
| 2026-03-04 | Post | Wrote 22 Playwright smoke tests covering all 4 phases. | pending | `e2e/tests/data-pipeline/pipeline-smoke.spec.ts`. Awaiting Docker deploy to run. |

---

## Executive Summary

The current UI scatters pipeline activities across **15+ individual sidebar pages** (Files, Profiling, Source Tables, Cleansing, Transformations, Mapping, etc.) with no persistent entity context. Users must navigate back and forth, re-selecting project/entity context on each page.

**Solution:** A single **Data Pipeline** page where a user selects context once (Project > ERP > Module > Entity > Sub-Entity > Load Method) and walks through the entire conversion lifecycle — Acquire through Cut Over — for a specific entity like SUPPLIER, seeing only relevant data at each stage.

**Benefits:**
- Eliminates context-switching across 15+ pages
- Entity-scoped filtering shows only relevant data
- Visual pipeline rail gives status overview at a glance
- Sidebar decluttered from 9 sections to 6

---

## Current State Analysis

### Current Sidebar Structure (9 sections, 27 items)

| Section | Items |
|---------|-------|
| Overview | Dashboard |
| Projects | Projects & Waves |
| Data Pipeline | Files, Profiling, Source Tables, Cleansing, Transformations, Enrichment*, Dedup* |
| Load Orchestration | Schema Mapping, Oracle Fusion, Endpoint Discovery, Reference Tables, Fusion References, Crosswalk Mapping, Load Orchestration |
| Governance | Issues & Decisions, Sign-offs*, Reconciliation*, Audit* |
| Collaboration | Shoutouts |
| Tools | DFMiner |
| Intelligence | AI Assistant, AI Dashboard, Reports, Quality Scores* |
| Administration | Users & Roles, Organizations*, Global References, AI Gateway, Rules Catalog, Settings |

*\* = Placeholder pages (render PlaceholderPage)*

### Current Page Registry (AppShell.tsx — 34 entries)

All pages are registered in `AppShell.tsx` with string IDs mapped to React components. Navigation is via `useApp().setCurrentPage(id)`.

### Current Context Pattern

- `AppContext` holds `selectedProjectId` (persisted to localStorage)
- `useGlobalProject()` hook provides `{ projectId, project, projects, setProjectId }`
- Each page independently calls `useGlobalProject()` — no entity/module/ERP context
- Header shows project selector dropdown on pages in `PROJECT_PAGES` set

### Existing Hooks Available for Reuse

| Hook | Source | Purpose |
|------|--------|---------|
| `useProjects()` | `useProjectData.ts` | List all projects |
| `useProjectERPSystems(projectId)` | `useProjectData.ts` | ERPs assigned to project |
| `useERPModuleList({ erp_system_id })` | `useERPModules.ts` | Modules for an ERP system |
| `useEntityTypeList({ erp_module_id, level })` | `useEntityTypes.ts` | Entity types filtered by module |
| `useEntityTypeChildren(id)` | `useEntityTypes.ts` | Child entities of a parent |
| `useEntityTypeTree({ erp_system_id })` | `useEntityTypes.ts` | Full entity tree |

---

## Phase 1: Pipeline Context + Context Bar + Stage Rail + Basic Page {#phase-1}

**Goal:** Create the pipeline page skeleton with cascading context selectors and clickable pipeline stages. Sub-activities show placeholders.

### Architecture Decisions

#### PipelineContext (separate from AppContext)

- **Rationale:** AppContext stays lean (page nav, theme, sidebar, project ID). PipelineContext wraps only `DataPipelinePage` — not the entire app.
- **State shape:**
  ```
  projectId, erpSystemId, erpModuleId, entityTypeId,
  subEntityTypeId, loadMethod, activeStage, activeSubActivity
  ```
- **Cascading resets:** Changing Project resets ERP→Module→Entity→SubEntity→LoadMethod; changing ERP resets Module→Entity→SubEntity→LoadMethod; etc.
- **Persistence:** `localStorage` key `dataforgeai-pipeline-context`
- **Sync:** `projectId` syncs bidirectionally with `AppContext.selectedProjectId`

#### Cascading Selectors (reuse existing hooks)

| Selector | Hook | Filter |
|----------|------|--------|
| Project | `useProjects()` | None (all projects) |
| ERP System | `useProjectERPSystems(projectId)` | Only ERPs assigned to project |
| Module | `useERPModuleList({ erp_system_id })` | By selected ERP |
| Entity | `useEntityTypeList({ erp_module_id, level: 1 })` | Root entities for module |
| Sub-Entity | `useEntityTypeChildren(entityTypeId)` | Children of selected entity |
| Load Method | Derived from entity | `entityType.api_endpoint ? ['REST','FBDI'] : ['FBDI']` |

#### Pipeline Stages (11 total)

```
Acquire → Cleanse → Transform → Enrich → DeDupe → Map → Load → Recon → Govern → Sign-Off → Cut Over
```

Each stage has sub-activities:

| Stage | Sub-Activities | Status |
|-------|---------------|--------|
| **Acquire** | File Management, Source Tables, Data Profiling | Active |
| **Cleanse** | Cleansing & Rules | Active |
| **Transform** | Transformations | Active |
| **Enrich** | Enrichment | Placeholder |
| **DeDupe** | Deduplication | Placeholder |
| **Map** | Schema Mappings, Crosswalk Mappings | Active |
| **Load** | Load Orchestration | Active |
| **Recon** | Reconciliation | Placeholder |
| **Govern** | Audit Trail | Placeholder |
| **Sign-Off** | Sign-offs | Placeholder |
| **Cut Over** | Reports, Quality Scores*, Documentation* | Active/Placeholder |

### New Files

| # | File | Purpose | Lines (est.) |
|---|------|---------|-------------|
| 1 | `frontend/src/lib/pipeline-types.ts` | Stage/sub-activity type definitions, `PIPELINE_STAGES` constant array, stage→icon mapping, stage→sub-activity mapping | ~120 |
| 2 | `frontend/src/contexts/PipelineContext.tsx` | React Context provider with full cascading state, localStorage persistence, `usePipeline()` hook | ~180 |
| 3 | `frontend/src/hooks/usePipelineContext.ts` | Convenience hook wrapping `usePipeline()` + sync with `AppContext.selectedProjectId` | ~40 |
| 4 | `frontend/src/components/pipeline/PipelineContextBar.tsx` | 6 cascading `Select` dropdowns: Project > ERP > Module > Entity > Sub-Entity > Load Method, sticky top bar | ~200 |
| 5 | `frontend/src/components/pipeline/PipelineStageRail.tsx` | Horizontal 11-stage visualization with connected pill nodes, icons, color-coded active state, connecting lines | ~150 |
| 6 | `frontend/src/components/pipeline/PipelineSubActivityTabs.tsx` | Tab bar using shadcn `Tabs` for multi-activity stages, hidden for single-activity stages | ~60 |
| 7 | `frontend/src/components/pipeline/PipelineContent.tsx` | Dynamic content area rendering placeholder cards per sub-activity | ~80 |
| 8 | `frontend/src/components/pipeline/PlaceholderPanel.tsx` | "Coming Soon" card with stage name, description, and icon | ~30 |
| 9 | `frontend/src/pages/DataPipelinePage.tsx` | Main page composing: PipelineProvider > PipelineContextBar + PipelineStageRail + PipelineSubActivityTabs + PipelineContent | ~60 |

### Modified Files

| # | File | Change | Impact |
|---|------|--------|--------|
| 1 | `frontend/src/layouts/AppShell.tsx` | Add `'data-pipeline': DataPipelinePage` to `pages` record (lazy import) | Low — additive only |
| 2 | `frontend/src/components/Header.tsx` | Add `'data-pipeline'` to `PROJECT_PAGES` set and `pageTitles` map | Low — additive only |

### Visual Design Spec

```
┌─────────────────────────────────────────────────────────────────────┐
│ HEADER: [Data Pipeline]  [breadcrumb]              [project ▾]     │
├─────────────────────────────────────────────────────────────────────┤
│ CONTEXT BAR (sticky):                                              │
│ [Project ▾] > [ERP System ▾] > [Module ▾] > [Entity ▾] >          │
│ [Sub-Entity ▾] > [Load Method ▾]                                   │
├─────────────────────────────────────────────────────────────────────┤
│ STAGE RAIL (horizontal scroll):                                    │
│ ●─Acquire─●─Cleanse─●─Transform─●─Enrich─●─DeDupe─●─Map─●─Load─●  │
│   ─Recon─●─Govern─●─SignOff─●─CutOver                             │
│   [active stage highlighted in primary color]                      │
├─────────────────────────────────────────────────────────────────────┤
│ SUB-ACTIVITY TABS (if multi-activity stage):                       │
│ [File Management] [Source Tables] [Data Profiling]                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  CONTENT AREA (flex-1 overflow-auto)                               │
│  ┌────────────────────────────────────────┐                        │
│  │  Placeholder Card / Embedded Page       │                        │
│  │                                         │                        │
│  └────────────────────────────────────────┘                        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Context Bar styling:**
- `bg-card border-b px-4 py-2 sticky top-0 z-10`
- Selectors: shadcn `Select` components, compact size (`h-8`)
- Chevron separators (`>`) between dropdowns using `ChevronRight` icon
- Responsive: wraps to 2 rows on smaller screens

**Stage Rail styling:**
- `bg-muted/30 border-b px-4 py-3 overflow-x-auto`
- Each stage: pill node with `rounded-full px-3 py-1.5 text-xs font-medium`
- Active: `bg-primary text-primary-foreground`
- Inactive: `bg-muted text-muted-foreground hover:bg-muted/80`
- Connecting lines: `h-0.5 w-4 bg-border` between nodes
- Icon per stage (lucide-react): `FileInput`, `SparkleIcon`, `ArrowRightLeft`, etc.

### Verification Criteria (Phase 1)

- [ ] Navigate to Data Pipeline page via sidebar
- [ ] Context bar renders 6 select dropdowns
- [ ] Selecting Project populates ERP dropdown with project's ERPs only
- [ ] Selecting ERP populates Module dropdown
- [ ] Selecting Module populates Entity dropdown (level 1 only)
- [ ] Selecting Entity populates Sub-Entity dropdown (children)
- [ ] Changing Project resets all downstream selectors
- [ ] Changing ERP resets Module→Entity→Sub-Entity→Load Method
- [ ] Pipeline stages render as horizontal rail with icons
- [ ] Clicking a stage highlights it and shows its sub-activities
- [ ] Sub-activity tabs appear for multi-activity stages (e.g., Acquire has 3 tabs)
- [ ] Single-activity stages show content directly (no tabs)
- [ ] Placeholder cards render for unimplemented sub-activities
- [ ] Context persists across page navigations (localStorage)
- [ ] `projectId` syncs bidirectionally with Header project selector

---

## Phase 2: Sidebar Reorganization {#phase-2}

**Goal:** Collapse scattered sidebar items into clean menu groups. Pipeline becomes a single entry.

### New Sidebar Structure (6 sections, 16 items)

```
OVERVIEW
  Dashboard

DATA PIPELINE
  Data Pipeline                    → DataPipelinePage

PROJECTS
  Projects & Waves                 → ProjectsPage

TOOLS
  DFMiner                          → DFMinerPage (health dot)
  Reference Table Manager          → ReferenceTableManagerPage [NEW]
  Endpoint Discovery               → OracleDiscoveryPage
  Issues & Decisions               → GovernancePage

INTELLIGENCE
  AI Assistant                     → AiAssistantPage
  AI Dashboard                     → UnifiedAIDashboardPage

ADMINISTRATION
  Users & Roles                    → SettingsPage
  Organizations                    → PlaceholderPage
  Global References                → GlobalReferencesPage
  AI Gateway Settings              → AIGatewayPage
  Rules Catalog                    → RulesCatalogPage
  Settings                         → SettingsPage
```

### Changes from Current

| Change | Detail |
|--------|--------|
| **Removed from sidebar** | Files, Profiling, Source Tables, Cleansing, Transformations, Enrichment, DeDupe (→ pipeline Acquire/Cleanse/Transform stages) |
| **Removed from sidebar** | Schema Mapping, Oracle Fusion, Reference Tables, Fusion References, Crosswalk Mapping, Load Orchestration (→ pipeline Map/Load stages) |
| **Removed from sidebar** | Sign-offs, Reconciliation, Audit (→ pipeline Govern/Sign-Off stages) |
| **Removed from sidebar** | Shoutouts (→ command palette access only) |
| **Removed from sidebar** | Reports, Quality Scores (→ pipeline Cut Over stage) |
| **Moved** | Issues & Decisions: Governance → Tools |
| **New page** | Reference Table Manager: combines Reference Tables + Fusion References + Extraction Templates |
| **Collapsed** | Data Pipeline section: 7 items → 1 item |
| **Collapsed** | Load Orchestration section: 7 items → 0 (absorbed) |
| **Collapsed** | Governance section: 4 items → 0 (absorbed) |
| **Collapsed** | Collaboration section: 1 item → 0 (removed) |

### New Files

| # | File | Purpose | Lines (est.) |
|---|------|---------|-------------|
| 1 | `frontend/src/pages/ReferenceTableManagerPage.tsx` | Tab-based page combining: Reference Tables tab, Fusion References tab, Extraction Templates tab. Uses shadcn `Tabs` to render existing components. | ~80 |

### Modified Files

| # | File | Change | Impact |
|---|------|--------|--------|
| 1 | `frontend/src/components/Sidebar.tsx` | Replace `navSections` array (lines ~20-98) with new 6-section structure | Medium — sidebar nav rewrite |
| 2 | `frontend/src/layouts/AppShell.tsx` | Add `'reference-manager': ReferenceTableManagerPage` to pages record | Low — additive |
| 3 | `frontend/src/components/Header.tsx` | Add `'reference-manager'` and `'data-pipeline'` to `pageTitles`. Update breadcrumb groups. | Low — additive |

### Backward Compatibility

**Critical:** Old page IDs remain registered in `AppShell.tsx` `pages` record. They just lose their sidebar entry. This ensures:

- Command palette search still navigates to individual pages (`files`, `profiling`, etc.)
- Programmatic `setCurrentPage('source-tables')` calls still work
- Deep links / bookmarks (if implemented later) don't break
- Pipeline sub-activities can still use `setCurrentPage()` as fallback

### Verification Criteria (Phase 2)

- [ ] Sidebar shows exactly 6 sections with 16 items
- [ ] "Data Pipeline" single entry navigates to pipeline page
- [ ] "Reference Table Manager" shows 3-tab page (Ref Tables, Fusion Refs, Extraction Templates)
- [ ] DFMiner health dot still renders correctly
- [ ] Command palette still finds "Files", "Profiling", etc. and navigates correctly
- [ ] Old page IDs (`files`, `source-tables`, `cleaning`, etc.) still render via `setCurrentPage()`
- [ ] No broken imports or missing components
- [ ] Sidebar collapsed mode (icon-only) still works for all items
- [ ] Sidebar section collapse/expand still works

---

## Phase 3: Embed Existing Pages as Sub-Activities {#phase-3}

**Goal:** Clicking a sub-activity renders the real page component inside the pipeline content area (not a placeholder).

### Embedding Map

| Sub-Activity Key | Component | Source File | Stage |
|------------------|-----------|-------------|-------|
| `file-management` | `FilesPage` | `pages/FilesPage.tsx` | Acquire |
| `source-tables` | `SourceTablesPage` | `pages/SourceTablesPage.tsx` | Acquire |
| `data-profiling` | `ProfilingPage` | `pages/ProfilingPage.tsx` | Acquire |
| `cleansing-rules` | `CleansingPage` | `pages/CleansingPage.tsx` | Cleanse |
| `transformations` | `TransformationsPage` | `pages/TransformationsPage.tsx` | Transform |
| `schema-mappings` | `MappingPage` | `pages/MappingPage.tsx` | Map |
| `crosswalk-mappings` | `CrosswalkMappingPage` | `pages/CrosswalkMappingPage.tsx` | Map |
| `load-orchestration` | `LoadExecutionPage` | `pages/LoadExecutionPage.tsx` | Load |
| `reports` | `ReportsPage` | `pages/ReportsPage.tsx` | Cut Over |

### Modified Files

| # | File | Change | Impact |
|---|------|--------|--------|
| 1 | `frontend/src/components/pipeline/PipelineContent.tsx` | Replace placeholder cards with `React.lazy()` imports of real page components, rendered based on `activeSubActivity` | Medium |

### Implementation Details

**Lazy loading pattern:**
```typescript
const LazyFilesPage = React.lazy(() => import('../../pages/FilesPage'));
const LazySourceTablesPage = React.lazy(() => import('../../pages/SourceTablesPage'));
// ... etc.
```

**Rendering pattern:**
```tsx
<Suspense fallback={<LoadingSkeleton />}>
  {activeSubActivity === 'file-management' && <LazyFilesPage />}
  {activeSubActivity === 'source-tables' && <LazySourceTablesPage />}
  {/* ... */}
</Suspense>
```

**Why this works without modifying embedded pages:**
- All embedded pages use `useGlobalProject()` for project context
- `PipelineContext` syncs its `projectId` with `AppContext.selectedProjectId`
- Therefore, embedded pages automatically get the correct project

### Height Calculation Fixes

Some embedded pages use `calc(100vh - Npx)` for grid heights. Inside the pipeline, extra chrome (context bar ~48px + stage rail ~52px + tabs ~40px ≈ 140px) means grids would overflow.

**Fix approach:** Convert `calc(100vh - Npx)` to flex-based layouts (`flex-1 min-h-0`) in affected pages.

| # | File | Current | Fix |
|---|------|---------|-----|
| 1 | `CleansingPage.tsx` | `calc(100vh - Npx)` in OracleDataGrid | `className="flex-1 min-h-0"` with flex parent |
| 2 | `SourceTablesPage.tsx` | `calc(100vh - Npx)` in grid container | Same flex approach |
| 3 | `TransformationsPage.tsx` | `calc(100vh - Npx)` in grid container | Same flex approach |
| 4 | `MappingPage.tsx` | `calc(100vh - Npx)` in grid container | Same flex approach |

**Note:** Must read each file to confirm exact selectors before modifying.

### Verification Criteria (Phase 3)

- [ ] Click Acquire > File Management → `FilesPage` renders inside pipeline content area
- [ ] Click Acquire > Source Tables → `SourceTablesPage` renders with correct data
- [ ] Click Acquire > Data Profiling → `ProfilingPage` renders
- [ ] Click Cleanse > Cleansing & Rules → `CleansingPage` renders
- [ ] Click Transform > Transformations → `TransformationsPage` renders
- [ ] Click Map > Schema Mappings → `MappingPage` renders
- [ ] Click Map > Crosswalk Mappings → `CrosswalkMappingPage` renders
- [ ] Click Load > Load Orchestration → `LoadExecutionPage` renders
- [ ] Click Cut Over > Reports → `ReportsPage` renders
- [ ] All embedded pages load data for the selected project
- [ ] Grid heights render correctly (no overflow, no scroll-within-scroll)
- [ ] Switching between sub-activities doesn't cause layout thrashing
- [ ] Placeholder stages (Enrich, DeDupe, Recon, Govern, Sign-Off) still show placeholder cards
- [ ] Loading spinner shows while lazy-loading page components

---

## Phase 4: Entity-Specific Filtering {#phase-4}

**Goal:** When entity (e.g., SUPPLIER) is selected in the pipeline context, all sub-activities filter data to that entity scope.

### Filtering Strategy

Each embedded page checks for `PipelineContext`:
- If inside pipeline with entity selected → apply `entity_type_id` filter to API queries
- If standalone (no pipeline context) → show all data (unchanged behavior)

### New Files

| # | File | Purpose | Lines (est.) |
|---|------|---------|-------------|
| 1 | `frontend/src/hooks/usePipelineFilters.ts` | Derives API filter params from pipeline context. Returns `{ entity_type_id, erp_module_id, erp_system_id }` or `{}` if not in pipeline. | ~35 |

### Filtering by Page

| Page | Filter Param | Existing Support? | Change Needed |
|------|-------------|-------------------|---------------|
| `FilesPage` | `entity_type_id` | Yes — `FileListParams` has `entity_type_id` | Pass filter from `usePipelineFilters()` |
| `SourceTablesPage` | `entity_type_id` | Check backend | May need backend param + frontend filter |
| `CleansingPage` | `entity_type_id` | Via source table filter | Filter source table dropdown |
| `TransformationsPage` | `entity_type_id` | Via source table filter | Filter source table dropdown |
| `MappingPage` | `entity_type_id` | Check backend | May need backend param |
| `LoadExecutionPage` | `entity_type_id` | Via endpoint filter | Filter endpoints by entity |
| `ProfilingPage` | `entity_type_id` | Via file/source table | Filter profiling results |
| `CrosswalkMappingPage` | `entity_type_id` | Check backend | May need filter |
| `ReportsPage` | `entity_type_id` | Check backend | May need filter |

### Backend Changes (if needed)

| Endpoint | Change |
|----------|--------|
| `GET /api/v1/source-tables/` | Add optional `entity_type_id` query param if not already present |
| `GET /api/v1/mappings/` | Add optional `entity_type_id` query param if not already present |

### Oracle Endpoint Filtering

When SUPPLIER entity is selected, Load Orchestration shows only Supplier REST endpoints:
- `/suppliers`
- `/suppliers/{id}/child/addresses`
- `/suppliers/{id}/child/sites`
- `/suppliers/{id}/child/contacts`

This is done by filtering `OracleFusionEndpointResponse` records where `entity_type_id` matches the selected entity.

### Verification Criteria (Phase 4)

- [ ] Select SUPPLIER entity → File Management shows only Supplier files
- [ ] Select SUPPLIER entity → Source Tables shows only Supplier source tables
- [ ] Select SUPPLIER entity → Load Orchestration shows only Supplier REST endpoints
- [ ] Select SUPPLIER entity → Mappings show only Supplier mappings
- [ ] With no entity selected → all pages show all data (no filter)
- [ ] Standalone pages (accessed via command palette) show all data regardless of pipeline context
- [ ] Changing entity in context bar immediately refreshes filtered data in content area
- [ ] Entity filter works with pagination (doesn't break total counts)

---

## Risk Register

| # | Risk | Impact | Likelihood | Mitigation |
|---|------|--------|------------|------------|
| 1 | Embedded page height overflow inside pipeline chrome | Medium | High | Convert `calc(100vh)` to flex layouts in Phase 3 |
| 2 | Dual `projectId` source (AppContext vs PipelineContext) causes desync | High | Medium | Bidirectional sync in `usePipelineContext` hook with single source of truth |
| 3 | Lazy-loaded pages flash/flicker on sub-activity switch | Low | Medium | Use `Suspense` with skeleton fallback; consider `startTransition` |
| 4 | Sidebar removal breaks user muscle memory | Medium | Low | Keep all page IDs in AppShell; command palette provides search access |
| 5 | Backend missing `entity_type_id` filter params | Medium | Medium | Verify each endpoint in Phase 4; add backend params if needed |
| 6 | Some pages have internal state that resets on re-mount | Medium | Medium | Use `key` prop based on context to control mount/unmount |
| 7 | Performance impact of loading multiple heavy pages | Medium | Low | `React.lazy()` ensures only active sub-activity page is loaded |
| 8 | `useEntityTypeList` hook difference between `useProjectData.ts` and `useEntityTypes.ts` | Low | Medium | Use `useEntityTypes.ts` version consistently (Axios-based, supports tree/children) |

---

## Phase Tracking Checklist

### Pre-Implementation

- [x] Plan document reviewed and approved
- [x] Current codebase snapshot committed (clean working tree)
- [x] Existing test suite passes (`tsc -b` + unit tests)

### Phase 1: Pipeline Context + Context Bar + Stage Rail — `COMPLETED`

| # | Task | Status | Notes |
|---|------|--------|-------|
| 1.1 | Create `pipeline-types.ts` | ✅ Done | 11 stages, 16 sub-activities |
| 1.2 | Create `PipelineContext.tsx` | ✅ Done | Cascading resets, localStorage, usePipelineOptional() |
| 1.3 | Create `usePipelineContext.ts` | ✅ Done | Bidirectional sync with AppContext |
| 1.4 | Create `PipelineContextBar.tsx` | ✅ Done | 6 selectors, supported_load_methods |
| 1.5 | Create `PipelineStageRail.tsx` | ✅ Done | Active/past/future state colors |
| 1.6 | Create `PipelineSubActivityTabs.tsx` | ✅ Done | Hidden for single-activity stages |
| 1.7 | Create `PlaceholderPanel.tsx` | ✅ Done | "Coming Soon" card |
| 1.8 | Create `PipelineContent.tsx` | ✅ Done | Placeholder → lazy imports (Phase 3) |
| 1.9 | Create `DataPipelinePage.tsx` | ✅ Done | PipelineProvider wraps inner layout |
| 1.10 | Modify `AppShell.tsx` — add page entry | ✅ Done | Lazy-loaded DataPipelinePage |
| 1.11 | Modify `Header.tsx` — add to PROJECT_PAGES + titles | ✅ Done | |
| 1.12 | Run `tsc -b` — verify no type errors | ✅ Done | Zero errors |
| 1.13 | Smoke test — context bar cascading | ⏳ Pending | Playwright test written, awaiting deploy |
| 1.14 | Smoke test — stage rail navigation | ⏳ Pending | Playwright test written, awaiting deploy |
| 1.15 | Commit Phase 1 | ⏳ Pending | Awaiting user approval |

### Phase 2: Sidebar Reorganization — `COMPLETED`

| # | Task | Status | Notes |
|---|------|--------|-------|
| 2.1 | Create `ReferenceTableManagerPage.tsx` | ✅ Done | 3 tabs: Ref Tables + Fusion Refs + Extraction Templates |
| 2.2 | Modify `Sidebar.tsx` — new navSections | ✅ Done | 9→6 sections, 27→15 items |
| 2.3 | Modify `AppShell.tsx` — add reference-manager | ✅ Done | |
| 2.4 | Modify `Header.tsx` — add reference-manager title | ✅ Done | |
| 2.5 | Verify old page IDs still work | ✅ Done | All 26 original page IDs preserved |
| 2.6 | Verify command palette finds old pages | ⏳ Pending | Playwright test written, awaiting deploy |
| 2.7 | Run `tsc -b` — verify no type errors | ✅ Done | Zero errors |
| 2.8 | Commit Phase 2 | ⏳ Pending | Awaiting user approval |

### Phase 3: Embed Existing Pages — `COMPLETED`

| # | Task | Status | Notes |
|---|------|--------|-------|
| 3.1 | Audit target pages for height patterns | ✅ Done | 5 pages needed fix |
| 3.2 | Update `PipelineContent.tsx` with lazy imports | ✅ Done | 9 lazy components, CSS var approach |
| 3.3 | Fix `CleansingPage.tsx` height | ✅ Done | `--pipeline-chrome-offset` CSS var |
| 3.4 | Fix `SourceTablesPage.tsx` height | ✅ Done | |
| 3.5 | Fix `TransformationsPage.tsx` height | ✅ Done | |
| 3.6 | Fix `MappingPage.tsx` height | ✅ Done | Tailwind → inline style |
| 3.6b | Fix `CrosswalkMappingPage.tsx` height | ✅ Done | Added (not in original plan) |
| 3.7 | Test embedded page renders | ⏳ Pending | Playwright test written, awaiting deploy |
| 3.8 | Run `tsc -b` — verify no type errors | ✅ Done | Zero errors |
| 3.9 | Commit Phase 3 | ⏳ Pending | Awaiting user approval |

### Phase 4: Entity-Specific Filtering — `COMPLETED`

| # | Task | Status | Notes |
|---|------|--------|-------|
| 4.1 | Create `usePipelineFilters.ts` | ✅ Done | Returns entityTypeId, erpModuleId, erpSystemId, isInPipeline |
| 4.2 | Backend filter audit | ✅ Done | Client-side filtering sufficient |
| 4.3 | Backend `entity_type_id` params | ⏭️ Skipped | Not needed — client-side filtering |
| 4.4 | Wire filters into `FilesPage` | ✅ Done | entity_type_ids in FileSearchRequest |
| 4.5 | Wire filters into `SourceTablesPage` | ✅ Done | Client-side filter |
| 4.6 | Wire filters into `CleansingPage` | ✅ Done | Client-side filter |
| 4.7 | Wire filters into `MappingPage` | ⏭️ Skipped | MappingListItem lacks entity_type_id — future enhancement |
| 4.7b | Wire filters into `TransformationsPage` | ✅ Done | Client-side filter |
| 4.8 | Wire filters into `LoadExecutionPage` | ✅ Done | Client-side filter on endpoints |
| 4.9 | Wire filters into `ProfilingPage` | ✅ Done | Syncs pipeline entity → local state |
| 4.10 | Test entity filtering | ⏳ Pending | Playwright test written, awaiting deploy |
| 4.11 | Run `tsc -b` — verify no type errors | ✅ Done | Zero errors |
| 4.12 | Commit Phase 4 | ⏳ Pending | Awaiting user approval |

### Post-Implementation — `IN PROGRESS`

| # | Task | Status | Notes |
|---|------|--------|-------|
| 5.1 | Full `tsc -b` clean build | ✅ Done | All 4 phases + page title fixes pass |
| 5.2 | Page title audit & fix (Header.tsx) | ✅ Done | Added 9 missing titles, updated breadcrumbs to reflect pipeline stage grouping |
| 5.3 | Playwright smoke tests written | ✅ Done | `e2e/tests/data-pipeline/pipeline-smoke.spec.ts` — 22 tests across 4 phases |
| 5.4 | Docker build succeeds | ⏳ Pending | User doing clean build + deploy |
| 5.5 | Run Playwright smoke tests against deployed build | ⏳ Pending | Awaiting Docker deploy on port 3001 |
| 5.6 | E2E walkthrough: Supplier golden path through pipeline | ⏳ Pending | After smoke tests pass |
| 5.7 | Command palette verification | ⏳ Pending | Old page IDs accessible via search |
| 5.8 | Commit all changes | ⏳ Pending | Awaiting user approval |

---

## Pending Items Summary

| # | Item | Category | Blocker |
|---|------|----------|---------|
| 1 | Run Playwright smoke tests (22 tests) | Testing | Docker clean build + deploy |
| 2 | E2E Supplier golden path walkthrough | Testing | Smoke tests passing first |
| 3 | Command palette verification | Testing | Deploy |
| 4 | ~~MappingPage entity filtering~~ | ✅ Done | Backend `entity_type_id` query param + SQL + frontend API wiring completed |
| 5 | CrosswalkMappingPage entity filtering | Feature gap | CrosswalkSet model lacks `entity_type_id` — needs DB migration (separate concern) |
| 6 | Git commit all 4 phases | Release | Awaiting user approval |
| 7 | Existing E2E tests regression check | Testing | Deploy — `app-shell.page.ts` page object needs sidebar nav updates for new structure |

---

## File Inventory Summary

### New Files (Total: 12)

| Phase | Count | Files |
|-------|-------|-------|
| Phase 1 | 9 | `pipeline-types.ts`, `PipelineContext.tsx`, `usePipelineContext.ts`, `PipelineContextBar.tsx`, `PipelineStageRail.tsx`, `PipelineSubActivityTabs.tsx`, `PipelineContent.tsx`, `PlaceholderPanel.tsx`, `DataPipelinePage.tsx` |
| Phase 2 | 1 | `ReferenceTableManagerPage.tsx` |
| Phase 4 | 1 | `usePipelineFilters.ts` |
| Docs | 1 | This plan document |

### Modified Files (Total: 7-11)

| Phase | Count | Files |
|-------|-------|-------|
| Phase 1 | 2 | `AppShell.tsx`, `Header.tsx` |
| Phase 2 | 3 | `Sidebar.tsx`, `AppShell.tsx`, `Header.tsx` |
| Phase 3 | 1-5 | `PipelineContent.tsx` + up to 4 pages for height fixes |
| Phase 4 | 1-6 | `usePipelineFilters.ts` + pages needing filter wiring + possible backend endpoints |
