# Oracle Data Viewer & Reference Tables — Implementation Plan

**Date:** 2026-02-24
**Status:** Pending Approval
**Author:** Claude Code

---

## Context

The Endpoint Discovery page now has schema extraction and inline data fetching from Oracle. However:
- The inline HTML data table in the Schema tab is not suitable for large datasets (hundreds of columns, thousands of rows)
- Users need Excel-like filtering, column visibility controls, and search to verify data correctness
- Fetched Oracle data should be promotable to permanent **Reference Tables** for cross-project lookups
- A dedicated **Reference Tables** page is needed for managing and browsing these tables

**Outcome:** Two new pages (Oracle Data Viewer + Reference Tables) sharing a reusable AG Grid component with Excel-like filtering and column visibility.

## Architecture Overview

```
EndpointDetailSheet (Schema tab)
  └─ "Fetch Data" → confirmation (100 or all) → inline preview
  └─ "Open in Data Viewer" button
       │
       ▼
OracleDataViewerPage (full page, via pageState)
  ├─ AG Grid with OracleDataGrid component
  ├─ Column visibility, quick search, per-column filters, CSV export
  └─ "Promote to Reference Table" → dialog → saves to Client Data DB
       │
       ▼
ReferenceTablesPage (sidebar: "Reference Tables")
  ├─ Project selector + table list
  └─ Click table → data view with same OracleDataGrid
```

## Files to Create

| File | Purpose |
|------|---------|
| `frontend/src/components/OracleDataGrid.tsx` | Shared AG Grid wrapper (filters, column visibility, search, CSV) |
| `frontend/src/pages/OracleDataViewerPage.tsx` | Full-page data viewer (from Endpoint Discovery) |
| `frontend/src/pages/ReferenceTablesPage.tsx` | New sidebar page for reference table management |

## Files to Modify

| File | Changes |
|------|---------|
| `frontend/src/App.tsx` | Add `pageState` to AppContext for cross-page data passing |
| `frontend/src/layouts/AppShell.tsx` | Register `oracle-data-viewer` and `reference-tables` pages |
| `frontend/src/components/Sidebar.tsx` | Add "Reference Tables" nav item in Transform & Load section |
| `frontend/src/components/oracle-discovery/EndpointDetailSheet.tsx` | Replace inline data table with "Open in Data Viewer" button |
| `frontend/src/lib/project-types.ts` | Add Reference Table types, Promote types, OracleDataViewerState |
| `frontend/src/lib/project-api.ts` | Add `referenceTablesApi` object, `promoteToReference` method |
| `frontend/src/hooks/useProjectData.ts` | Add hooks: `useReferenceTables`, `useReferenceTableData`, `usePromoteToReference` |
| `api/v1/endpoints/table_registry.py` | Add `GET /reference-data/tables/{id}/data` endpoint |
| `api/v1/endpoints/oracle_fusion_endpoints.py` | Add `POST /data/promote-reference` endpoint |
| `services/oracle_fusion_service.py` | Add `promote_data_to_reference_table()` method |
| `schemas/oracle_fusion_schemas.py` | Add `PromoteToReferenceRequest/Response` schemas |

## Implementation Steps

### Step 1: Backend — Schemas

**File:** `schemas/oracle_fusion_schemas.py`

Add after `OracleDataFetchResponse`:
```python
class PromoteToReferenceRequest(BaseModel):
    endpoint_code: str
    endpoint_url: str
    project_id: Optional[UUID] = None
    oracle_environment: Optional[str] = None
    oracle_pod_url: Optional[str] = None
    table_name_override: Optional[str] = None
    display_name: Optional[str] = None
    description: Optional[str] = None
    items: List[Dict[str, Any]]     # The actual data rows
    column_names: List[str]          # Column names in order

class PromoteToReferenceResponse(BaseModel):
    success: bool
    reference_table_id: Optional[UUID] = None
    table_name: str
    row_count: int
    column_count: int
    error_message: Optional[str] = None
```

### Step 2: Backend — Reference Table Data Query Endpoint

**File:** `api/v1/endpoints/table_registry.py`

Add after the existing `get_reference_table` endpoint, following the `query_source_table_data` pattern (lines 834-916):

```python
@router.get("/reference-data/tables/{reference_table_id}/data")
def query_reference_table_data(
    reference_table_id: UUID,
    columns: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    order_by: Optional[str] = Query(None),
    order_desc: bool = Query(False),
    limit: int = Query(100, ge=1, le=10000),
    offset: int = Query(0, ge=0),
    clientdata_db: Session = Depends(get_client_data_session)
) -> QuerySourceTableResponse:
```

Reuses existing `QuerySourceTableResponse` schema. Pattern: look up `table_name` from `reference_table_definitions`, then `SELECT * FROM "{table_name}" LIMIT/OFFSET`.

### Step 3: Backend — Promote Service Method

**File:** `services/oracle_fusion_service.py`

Add `promote_data_to_reference_table(db, clientdata_db, promote_request)`:
1. Generate table name: `ref_{endpoint_code_snake}_{YYYYMMDD}` (sanitized)
2. All columns as TEXT (matching source table pattern from CLAUDE.md)
3. `CREATE TABLE IF NOT EXISTS` in Client Data DB
4. Bulk INSERT rows
5. Register in `reference_table_definitions` with column_definitions JSONB
6. Return reference_table_id + stats

### Step 4: Backend — Promote Endpoint

**File:** `api/v1/endpoints/oracle_fusion_endpoints.py`

```python
@router.post("/data/promote-reference", status_code=201)
def promote_to_reference_table(
    promote_request: PromoteToReferenceRequest,
    db: Session = Depends(get_platform_db),
    clientdata_db: Session = Depends(get_client_data_session)
) -> PromoteToReferenceResponse:
```

### Step 5: Frontend — Types

**File:** `frontend/src/lib/project-types.ts`

Add:
- `ReferenceTableDefinitionResponse` — id, table_name, display_name, description, source_object_name, column_definitions, column_count, row_count, extraction_status, is_active, project_id, created_at, etc.
- `ReferenceTableDataResponse` — success, table_name, rows[], row_count, total_rows, columns[]
- `PromoteToReferenceRequest` / `PromoteToReferenceResponse`
- `OracleDataViewerState` — endpoint (EnrichedEndpoint), fetchedData, effectiveEnv

### Step 6: Frontend — API Methods

**File:** `frontend/src/lib/project-api.ts`

Add `referenceTablesApi` object:
- `list(params)` → GET `/oracle-fusion/table-registry/reference-data/tables`
- `get(id)` → GET `/oracle-fusion/table-registry/reference-data/tables/{id}`
- `getData(id, params)` → GET `/oracle-fusion/table-registry/reference-data/tables/{id}/data`
- `refresh(id)` → POST `/oracle-fusion/table-registry/reference-data/tables/{id}/refresh`

Add to `oracleFusionApi`:
- `promoteToReference(data)` → POST `/oracle-fusion/data/promote-reference`

### Step 7: Frontend — Hooks

**File:** `frontend/src/hooks/useProjectData.ts`

- `useReferenceTables(params?)` — query
- `useReferenceTableData(id?, params?)` — query
- `usePromoteToReference()` — mutation

### Step 8: Frontend — AppContext `pageState`

**File:** `frontend/src/App.tsx`

Extend `AppContextType`:
```typescript
pageState: unknown
setCurrentPage: (p: string, state?: unknown) => void
```

Minimal change: `setCurrentPage` now accepts optional `state` param, stored in `pageState` state. Existing callers unaffected (second arg defaults to undefined → `null`).

### Step 9: Frontend — OracleDataGrid Component

**File:** `frontend/src/components/OracleDataGrid.tsx`

Reusable AG Grid wrapper. Follows `DataEditor.tsx` patterns (lines 89-128, 256-268).

**Props:**
```typescript
interface OracleDataGridProps {
  rows: Record<string, unknown>[]
  columns?: string[]
  totalRows?: number
  isLoading?: boolean
  showRowNumbers?: boolean
  toolbarExtra?: React.ReactNode
}
```

**Features:**
1. **AG Grid core** — `AgGridReact` with `ag-theme-quartz-dark`, `editable: false`
2. **Quick search** — Input sets `quickFilterText` prop (AG Grid built-in)
3. **Column visibility** — Popover with checkbox list + "All Columns" toggle. Uses `gridApi.setColumnsVisible()` API
4. **Per-column filters** — AG Grid built-in (`filter: true` on each ColDef)
5. **Row number column** — Pinned left `#` column (same as DataEditor line 91-105)
6. **CSV export** — Button calls `gridApi.exportDataAsCsv()`
7. **Record count badge** — `{rows.length} / {totalRows}` display
8. **Column headers** — Humanized via `humanizeFieldName()` from EndpointDetailSheet

**Toolbar layout:**
```
[ Quick Search ] [ Columns ▾ ] | {N} of {Total} records | [ CSV ⬇ ] [ toolbarExtra ]
```

### Step 10: Frontend — OracleDataViewerPage

**File:** `frontend/src/pages/OracleDataViewerPage.tsx`

Receives data via `useApp().pageState` (type: `OracleDataViewerState`).

**Layout:**
- Back button → returns to `discovery` page
- Header: endpoint name, method badge, record count
- `OracleDataGrid` fills remaining height
- "Promote to Reference Table" button in toolbar
- Promote Dialog: table name (auto-generated), display name, description, project (pre-selected)

**Graceful fallback:** If `pageState` is null (e.g., direct navigation or page refresh), show message with link back to Endpoint Discovery.

### Step 11: Frontend — Modify EndpointDetailSheet

**File:** `frontend/src/components/oracle-discovery/EndpointDetailSheet.tsx`

In SchemaTab, replace the large inline data table (lines ~934-1062) with:
- Keep the fetch confirmation flow (100 or all records)
- After fetch completes, show a compact summary (record count, column count)
- **"Open in Data Viewer"** button that calls `setCurrentPage('oracle-data-viewer', { endpoint, fetchedData, effectiveEnv })`
- Remove the large HTML `<table>` rendering of fetched data

### Step 12: Frontend — ReferenceTablesPage

**File:** `frontend/src/pages/ReferenceTablesPage.tsx`

Two view modes: **List** and **Data**.

**List mode:**
- Project selector dropdown at top
- Table of reference tables: display name, source object, row/column count, extraction status badge, last extracted date, actions (View Data, Refresh)
- Click row → switches to Data mode

**Data mode:**
- Back button → List mode
- Table metadata header (name, description, row count, last extracted)
- `OracleDataGrid` with data from `GET /reference-data/tables/{id}/data`
- Refresh button to re-extract from Oracle

### Step 13: Frontend — Register Pages & Sidebar

**File:** `frontend/src/layouts/AppShell.tsx`
- Import and register `OracleDataViewerPage` (id: `oracle-data-viewer`)
- Import and register `ReferenceTablesPage` (id: `reference-tables`)

**File:** `frontend/src/components/Sidebar.tsx`
- Add `{ id: 'reference-tables', label: 'Reference Tables', icon: BookOpen }` to "Transform & Load" section, after `discovery` and before `loading`
- `BookOpen` already imported from lucide-react

## Key Patterns to Reuse

| Pattern | Source | Reuse In |
|---------|--------|----------|
| AG Grid setup | `DataEditor.tsx:16-33,89-128,256-268` | `OracleDataGrid.tsx` |
| `humanizeFieldName()` | `EndpointDetailSheet.tsx:84-103` | `OracleDataGrid.tsx` (import from EndpointDetailSheet) |
| `query_source_table_data` | `table_registry.py:834-916` | `query_reference_table_data` |
| `QuerySourceTableResponse` | `schemas/table_registry_schemas.py` | Reference table data response |
| Page registration | `AppShell.tsx:25-43` | Add new pages |
| Sidebar nav item | `Sidebar.tsx:36-44` | Add Reference Tables item |
| Cross-DB service | `services/reference_data_extraction_service.py` | Promote method DDL + INSERT logic |

## Verification

1. **Schema tab** — Fetch data → see compact summary → click "Open in Data Viewer"
2. **Data Viewer page** — AG Grid loads with all records, column filters work, quick search works
3. **Column visibility** — Toggle columns on/off, "All Columns" resets
4. **CSV export** — Downloads data as CSV
5. **Promote** — Click "Promote to Reference Table", fill dialog, submit → success toast
6. **Reference Tables page** — Navigate via sidebar, see project selector, see promoted table in list
7. **Reference table data** — Click table → see data in OracleDataGrid with same filter/search features
8. **TypeScript build** — `npx tsc -b` passes with no errors
9. **Python syntax** — All modified .py files parse correctly
