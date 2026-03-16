# Load Orchestration UI — Enhancement Plan

> **Date**: 2026-03-08
> **Scope**: Fix & enhance the full pipeline from Generate Load Table through Load Orchestration, including mapping selector fixes and record-level load control.

---

## Executive Summary

The E2E test revealed several UI gaps that prevent a fully UI-driven supplier conversion workflow. This plan addresses **5 core issues** across **4 phases**, with each phase independently deployable.

| Phase | Focus | Effort | Priority |
|-------|-------|--------|----------|
| **Phase 1** | MappingSelector cache/query fix | Small (1 day) | P0 — Blocking |
| **Phase 2** | LoadExecutionPage record selection | Medium (2-3 days) | P0 — Blocking |
| **Phase 3** | Endpoint Discovery → Load Table flow | Medium (2 days) | P1 — Important |
| **Phase 4** | Response Capture setup & verification | Small (1 day) | P1 — Important |

---

## Issues Discovered

### Issue 1: Mapping Not in Dropdown After Navigation
**Symptom**: After creating a mapping in Step 11 and navigating to Step 12 (lock/execute), the MappingSelector shows "Select Mapping..." — the mapping doesn't appear.

**Root Cause (Dual Query Key Mismatch)**:
- `MappingSelector` query key: `['mappings', 'list', projectId, entityTypeId]`
- `MappingPage` query key: `['mappings', projectId, pipelineEntityTypeId]`
- These are two separate cache entries. MappingPage invalidates `['mappings', projectId]` which does NOT invalidate MappingSelector's `['mappings', 'list', ...]` cache.
- After navigation, `entityTypeId` may be undefined (pipeline context lost), creating a different query key.

**Additional Root Cause (LoadExecutionPage local state)**:
- `LoadExecutionPage` uses local `useState('')` for `selectedProjectId` instead of reading from PipelineContext.
- Navigating away and back resets local state to empty.

### Issue 2: No Record Selection in Load Orchestration
**Symptom**: UI "Execute Load" loads ALL pending records. E2E test needs to load 1 record at a time.

**Root Cause**: `LoadExecutionPage` has no record selection UI. The API supports `record_filter: { limit: N }` but this isn't exposed in the UI.

### Issue 3: Endpoint Not Found in Discovery Search
**Symptom**: E2E Step 9 search for "Supplier" didn't find the endpoint in the tree.

**Root Cause**: The search filters by `endpoint_name`, `endpoint_code`, and `rest_endpoint_url`. The supplier endpoint may be under a module group that was collapsed. The tree requires expanding the module first.

### Issue 4: Response Tables Not Created
**Symptom**: Steps 13b/13d show 0 response tables.

**Root Cause**: Response tables are only created when load succeeds. Since supplier records hit duplicate errors (POZ-2130594), no success = no response capture. Additionally, response capture config may not be auto-configured for the endpoint.

---

## Phase 1: MappingSelector Cache Fix (P0)

### 1.1 Align Query Keys

**File**: `frontend/src/components/schema-mapping/MappingSelector.tsx`

**Current** (line 38):
```typescript
queryKey: ['mappings', 'list', projectId, entityTypeId]
```

**Fix**: Remove `entityTypeId` from query key since mappings are project-scoped, not entity-scoped. Entity filtering should be done client-side if needed.
```typescript
queryKey: ['mappings', 'list', projectId]
queryFn: () => mappingApi.list({ project_id: projectId, limit: 200 })
```

### 1.2 Cross-Invalidation on Create

**File**: `frontend/src/components/schema-mapping/MappingSelector.tsx` (line 126)

**Current**:
```typescript
void qc.invalidateQueries({ queryKey: ['mappings', 'list'] })
```

**Fix**: Also invalidate MappingPage's query key pattern:
```typescript
void qc.invalidateQueries({ queryKey: ['mappings'] })  // Broader invalidation
```

### 1.3 MappingPage Invalidation Alignment

**File**: `frontend/src/pages/MappingPage.tsx` (lines 90, 168, 184)

**Current**: Invalidates `['mappings', projectId]`

**Fix**: Use broad invalidation:
```typescript
queryClient.invalidateQueries({ queryKey: ['mappings'] })
```

### 1.4 LoadExecutionPage: Read from PipelineContext

**File**: `frontend/src/pages/LoadExecutionPage.tsx`

**Current** (line 64):
```typescript
const [selectedProjectId, setSelectedProjectId] = useState<string>('')
```

**Fix**: Initialize from pipeline context:
```typescript
const { projectId: pipelineProjectId } = usePipelineFilters()
const [selectedProjectId, setSelectedProjectId] = useState<string>(pipelineProjectId ?? '')

// Sync when pipeline context changes
useEffect(() => {
  if (pipelineProjectId && !selectedProjectId) {
    setSelectedProjectId(pipelineProjectId)
  }
}, [pipelineProjectId])
```

### Phase 1 — Files to Modify

| File | Change | Lines |
|------|--------|-------|
| `components/schema-mapping/MappingSelector.tsx` | Remove entityTypeId from query key, broaden invalidation | 38, 126 |
| `pages/MappingPage.tsx` | Broaden invalidation to `['mappings']` | 90, 168, 184 |
| `pages/LoadExecutionPage.tsx` | Init selectedProjectId from PipelineContext | 64 |

### Phase 1 — Verification

- [ ] Create mapping in Schema Mappings UI
- [ ] Navigate away (to Load stage)
- [ ] Navigate back to Map stage
- [ ] Mapping appears in MappingSelector dropdown
- [ ] LoadExecutionPage auto-selects project from pipeline context

---

## Phase 2: Load Orchestration Record Selection (P0)

### 2.1 Add Record Selection Grid

**File**: `frontend/src/pages/LoadExecutionPage.tsx`

Add a new section between the configuration card and the execution history card: a **Record Preview & Selection** card that shows load table records with checkboxes.

**New Component**: `LoadRecordSelector`

```
┌─────────────────────────────────────────────────────────────┐
│ Records to Load                                    [Refresh]│
├─────────────────────────────────────────────────────────────┤
│ ☑ Select All (1227 pending)    Records: [___10___] ▾       │
│                                                             │
│ ┌──┬──────────┬──────────────┬──────────┬─────────────────┐│
│ │☑ │ _src_id   │ Supplier     │ AlterName│ Status         ││
│ ├──┼──────────┼──────────────┼──────────┼─────────────────┤│
│ │☑ │ 001      │ TPI CORP     │ TPI      │ pending        ││
│ │☑ │ 002      │ ACME LLC     │ ACME     │ pending        ││
│ │☐ │ 003      │ BETA INC     │ BETA     │ success        ││
│ │☑ │ 004      │ GAMMA CORP   │ GAMMA    │ pending        ││
│ └──┴──────────┴──────────────┴──────────┴─────────────────┘│
│                                                             │
│ Status: ● All  ● Pending (1225)  ● Failed (2)  ● Success  │
│                                                             │
│ Selected: 3 of 1227  │  [Execute Selected]  [Execute All]  │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 New State Variables

```typescript
// Record selection
const [selectedRecordIds, setSelectedRecordIds] = useState<Set<string>>(new Set())
const [selectAll, setSelectAll] = useState(false)
const [recordLimit, setRecordLimit] = useState<number | null>(null)
const [statusFilter, setStatusFilter] = useState<'all' | 'pending' | 'failed' | 'success'>('pending')
```

### 2.3 Load Table Data Query

New query to fetch load table records for selection:
```typescript
const { data: loadTableRecords } = useQuery({
  queryKey: ['load-table-records', selectedLoadTableId, statusFilter],
  queryFn: () => loadTablesApi.getData(selectedLoadTableId, {
    load_status: statusFilter === 'all' ? undefined : statusFilter,
    limit: 500,
  }),
  enabled: !!selectedLoadTableId,
})
```

### 2.4 API Enhancement: Load Table Data Endpoint

**Backend**: Add/verify endpoint to query load table data with status filter.

**Endpoint**: `GET /api/v1/oracle-fusion/table-registry/load-tables/{id}/data`

**Query Params**:
- `load_status` — Filter by `_load_status` column (pending/success/failed)
- `limit` — Row limit
- `offset` — Pagination offset

### 2.5 Execute Selected Records

Modify the "Execute Load" mutation to pass selected record IDs:

```typescript
// Execute selected records only
const executeSelectedMutation = useMutation({
  mutationFn: () => loadExecutionApi.create({
    endpoint_id: selectedEndpointId,
    load_table_id: selectedLoadTableId,
    project_id: selectedProjectId,
    execution_mode: executionMode,
    batch_size: batchSize,
    record_filter: selectAll
      ? (recordLimit ? { limit: recordLimit } : {})
      : { record_ids: Array.from(selectedRecordIds) },
  }),
})
```

### 2.6 API Enhancement: Record Filter by IDs

**Backend**: `services/load_execution_service.py`

Add support for `record_filter.record_ids` (array of `_src_id` values):
```python
if 'record_ids' in record_filter:
    src_ids = record_filter['record_ids']
    where_clause += f" AND CAST(_src_id AS text) IN :src_ids"
    params['src_ids'] = tuple(src_ids)
```

### 2.7 New Buttons

| Button | Location | Action |
|--------|----------|--------|
| **Execute Selected** | Record selector footer | Execute only checked records |
| **Execute All** | Record selector footer | Execute all pending records |
| **Select All** | Record selector header | Toggle all visible checkboxes |
| **Refresh** | Record selector header | Refetch load table data |

### Phase 2 — Files to Modify

| File | Change |
|------|--------|
| `pages/LoadExecutionPage.tsx` | Add LoadRecordSelector component, record selection state, new mutations |
| `lib/load-execution-api.ts` | Add `record_filter.record_ids` support to create request type |
| `services/load_execution_service.py` | Handle `record_ids` in record filter |
| `schemas/load_execution_schemas.py` | Add `record_ids` to RecordFilter schema |

### Phase 2 — New Component

| Component | File | Purpose |
|-----------|------|---------|
| `LoadRecordSelector` | `components/loading/LoadRecordSelector.tsx` | Record grid with checkboxes, status filter, limit input |

### Phase 2 — Verification

- [ ] Select project, endpoint, load table in Load Orchestration
- [ ] Load table records appear in record selector grid
- [ ] Check individual rows, verify "Selected: N of M" counter
- [ ] "Select All" toggles all visible records
- [ ] "Execute Selected" sends only checked records
- [ ] Status filter (Pending/Failed/Success) works
- [ ] Record limit input works (e.g., limit=1 for E2E test)
- [ ] "Execute All" sends all pending records

---

## Phase 3: Endpoint Discovery → Load Table UI Flow (P1)

### 3.1 Fix Endpoint Search for E2E

**Issue**: Search for "Supplier" doesn't find the endpoint because:
1. Module groups are collapsed by default
2. Search matches name/code/URL but the tree rendering requires expanding modules

**Fix**: When search is active, auto-expand all modules that contain matching endpoints.

**File**: `frontend/src/pages/OracleDiscoveryPage.tsx` (line 345)

```typescript
// Auto-expand modules when search is active
useEffect(() => {
  if (search && search.length >= 2) {
    const matchingModules = new Set<string>()
    filteredEndpoints.forEach(ep => {
      if (ep.erp_module_id) matchingModules.add(ep.erp_module_id)
    })
    setExpandedModules(matchingModules)
  }
}, [search, filteredEndpoints])
```

### 3.2 Add Project Assignment to Endpoint

**Issue**: Load Table generation requires `endpoint.project_id`. If the endpoint has no project assigned, the "Generate Load Table" button shows a warning.

**Fix**: Add a project selector in the Load Table tab for unassigned endpoints:

**File**: `frontend/src/components/oracle-discovery/EndpointDetailSheet.tsx` (line 1668)

```typescript
// If no project_id, show project selector instead of warning
if (!endpoint.project_id) {
  return (
    <div className="flex items-center gap-2">
      <Select onValueChange={(v) => assignProject(endpoint.id, v)}>
        <SelectTrigger><SelectValue placeholder="Assign project" /></SelectTrigger>
        <SelectContent>
          {projects.map(p => <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  )
}
```

### 3.3 Schema Extraction Status Polling

**Issue**: Schema extraction is async (Celery). The UI shows "Extracting..." but needs better polling.

**Current behavior**: Uses `useQuery` with `refetchInterval` if extraction is pending.

**Verification**: Ensure the UI polls and auto-transitions from "Extracting..." to "Extracted" with field count.

### 3.4 Auto-Navigate After Generation

After "Generate Load Table" succeeds, the UI should:
1. Show success toast with table name and column count (already done)
2. Invalidate `['load-tables']` queries (already done)
3. Show the generated table in the existing tables list (already done)
4. Consider auto-navigating to Schema Mappings stage

### Phase 3 — Files to Modify

| File | Change |
|------|--------|
| `pages/OracleDiscoveryPage.tsx` | Auto-expand modules on search |
| `components/oracle-discovery/EndpointDetailSheet.tsx` | Project selector in Load Table tab |

### Phase 3 — Verification

- [ ] Search "Supplier" in Endpoint Discovery → modules auto-expand
- [ ] Click supplier endpoint → Schema tab visible
- [ ] Extract Schema → polls until complete
- [ ] Load Table tab → project auto-assigned or selector available
- [ ] Generate Load Table → success toast, table listed
- [ ] E2E test navigates full flow without API fallback

---

## Phase 4: Response Capture Setup & Verification (P1)

### 4.1 Auto-Configure Response Capture

**Issue**: Response tables are not created because:
1. `response_capture_config` is not set on the endpoint
2. Load execution calls `capture_svc.capture_post_response()` but config is empty → no capture

**Fix**: After schema extraction, auto-suggest response capture config.

**File**: `frontend/src/components/oracle-discovery/EndpointDetailSheet.tsx`

In SchemaTab, after extraction success, auto-trigger capture config suggestion:
```typescript
// After schema extraction completes
onSuccess: () => {
  // Auto-suggest response capture config
  oracleFusionApi.suggestCaptureConfig(endpoint.id)
    .then(suggestion => {
      // Auto-save the suggested config
      return oracleFusionApi.updateEndpoint(endpoint.id, {
        response_capture_config: suggestion.suggested_config,
      })
    })
    .catch(() => { /* non-fatal */ })
}
```

### 4.2 Verify Response Tables in Reference Table Manager

After load execution, the Reference Table Manager should show:
- `oracle_response` type tables (dynamic schema from `ResponseTableService`)
- `response_capture` type tables (config-based from `ResponseCaptureService`)

**Verification flow**:
1. Configure capture on endpoint (auto-suggest or manual)
2. Execute load (at least 1 success)
3. Navigate to Reference Table Manager
4. Filter by project + `oracle_response` type
5. Click table to view data in OracleDataGrid

### 4.3 E2E Test: Add DNU Prefix to Avoid Duplicates

**Issue**: EBS vendor names already exist in Oracle, causing duplicate errors.

**Fix**: In the mapping constant values step, add a transformation or prefix the Supplier field:

Option A — Constant value override for Supplier name:
```typescript
// In Step 11, modify the Supplier mapping to prepend DNU prefix
if (f.target_field_name.toLowerCase() === 'supplier') {
  return {
    ...f,
    mapping_type: 'expression',
    expression: `CONCAT('DNU-${PAD2}-', source.Vendor_Name)`,
  }
}
```

Option B — Update source data before mapping execution (more invasive).

Option C — Use the existing source data but with a different target mapping that concatenates DNU prefix.

### Phase 4 — Files to Modify

| File | Change |
|------|--------|
| `components/oracle-discovery/EndpointDetailSheet.tsx` | Auto-suggest capture config after schema extraction |
| `services/load_execution_service.py` | Verify response capture calls work (already in place) |
| E2E test | Add DNU prefix strategy |

### Phase 4 — Verification

- [ ] Extract schema → capture config auto-suggested
- [ ] Load 1 record successfully (no duplicate error)
- [ ] Response table (`oracle_response` type) created
- [ ] Response table (`response_capture` type) created
- [ ] Reference Table Manager shows both response tables
- [ ] Click table → data visible in OracleDataGrid

---

## Tracking Matrix

| # | Task | Phase | Status | Files | Depends On |
|---|------|-------|--------|-------|------------|
| 1.1 | Align MappingSelector query key | P1 | TODO | MappingSelector.tsx | — |
| 1.2 | Broaden create invalidation | P1 | TODO | MappingSelector.tsx | 1.1 |
| 1.3 | Broaden MappingPage invalidation | P1 | TODO | MappingPage.tsx | 1.1 |
| 1.4 | LoadExecutionPage read from pipeline context | P1 | TODO | LoadExecutionPage.tsx | — |
| 2.1 | LoadRecordSelector component | P2 | TODO | LoadRecordSelector.tsx (new) | — |
| 2.2 | Record selection state | P2 | TODO | LoadExecutionPage.tsx | 2.1 |
| 2.3 | Load table data query | P2 | TODO | LoadExecutionPage.tsx | 2.1 |
| 2.4 | Load table data endpoint (verify/add) | P2 | TODO | table_registry.py | — |
| 2.5 | Execute selected records mutation | P2 | TODO | LoadExecutionPage.tsx | 2.2 |
| 2.6 | Record filter by IDs (backend) | P2 | TODO | load_execution_service.py | — |
| 2.7 | UI buttons (Execute Selected/All) | P2 | TODO | LoadExecutionPage.tsx | 2.5 |
| 3.1 | Auto-expand modules on search | P3 | TODO | OracleDiscoveryPage.tsx | — |
| 3.2 | Project assignment in Load Table tab | P3 | TODO | EndpointDetailSheet.tsx | — |
| 3.3 | Schema extraction polling verification | P3 | TODO | EndpointDetailSheet.tsx | — |
| 4.1 | Auto-configure response capture | P4 | TODO | EndpointDetailSheet.tsx | — |
| 4.2 | Verify response tables in Reference Manager | P4 | TODO | (testing) | 4.1 |
| 4.3 | DNU prefix strategy for E2E | P4 | TODO | E2E test | — |

---

## UI Wireframes

### Load Record Selector (Phase 2)

```
┌─────────────────────────────────────────────────────────────────────┐
│ 📋 Records to Load                                        [↻ Refresh]│
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Status:  (● Pending: 1225)  (○ Failed: 2)  (○ Success: 0)        │
│                                                                     │
│  ☑ Select All (1225)                    Limit: [_________] records  │
│                                                                     │
│  ┌───┬───────────┬─────────────────┬──────────────┬──────────────┐ │
│  │ ☑ │ Row #     │ Supplier        │ AlternateName│ _load_status │ │
│  ├───┼───────────┼─────────────────┼──────────────┼──────────────┤ │
│  │ ☑ │ 1         │ TPI CORPORATION │ TPI CORP     │ pending      │ │
│  │ ☑ │ 2         │ ACME LLC        │ ACME         │ pending      │ │
│  │ ☑ │ 3         │ BETA INC        │ BETA INC     │ pending      │ │
│  │ ☑ │ 4         │ GAMMA CORP      │ GAMMA        │ pending      │ │
│  │ ☑ │ 5         │ DELTA SYSTEMS   │ DELTA        │ pending      │ │
│  └───┴───────────┴─────────────────┴──────────────┴──────────────┘ │
│                                                                     │
│  Page 1 of 245  │  [◀ Prev]  [Next ▶]                              │
│                                                                     │
│  Selected: 1225 records                                             │
│                                                                     │
│  [▶ Execute Selected (1225)]  [▶▶ Execute All Pending]  [Dry Run]  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Mapping Selector Fix (Phase 1)

```
Before Fix:                          After Fix:
┌───────────────────────┐           ┌───────────────────────┐
│ Select Mapping...   ▾ │           │ EBS Vendor → Sup... ▾ │
└───────────────────────┘           └───────────────────────┘
  (empty — cache miss)                (mapping auto-loaded)
```

---

## Dependencies & Risks

| Risk | Mitigation |
|------|-----------|
| Query key change may break other consumers | Grep for `['mappings'` across codebase before changing |
| Record selection with 1000+ rows may be slow | Paginate records, lazy load, limit initial display to 100 |
| Load table data endpoint may not exist | Verify via API, add if missing (similar to source table data) |
| Response capture auto-config may produce wrong fields | Keep manual override in Capture tab |
| DNU prefix may break mapping if Supplier field isn't mapped | Verify field mapping before applying prefix |

---

## Success Criteria

After all 4 phases:

1. E2E test Step 9 (Generate Load Table) works via Endpoint Discovery UI
2. E2E test Step 11-12 (Mapping) works with mapping visible in dropdown after navigation
3. E2E test Step 13 (Load) works with record selection (1 record) via UI
4. Response tables are created and visible in Reference Table Manager
5. Full supplier conversion lifecycle runs end-to-end through the UI
