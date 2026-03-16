# Load Orchestration — Phase Tracking

> Last updated: 2026-03-08

---

## Phase 1: MappingSelector Cache Fix (P0 — 1 day)

### Goal
Mapping appears in dropdown after navigation between pipeline stages.

### Tasks

| # | Task | File(s) | Status |
|---|------|---------|--------|
| 1.1 | Remove `entityTypeId` from MappingSelector query key | `components/schema-mapping/MappingSelector.tsx:38` | DONE |
| 1.2 | Broaden `invalidateQueries` to `['mappings']` in MappingSelector | `components/schema-mapping/MappingSelector.tsx:126` | DONE (was already correct) |
| 1.3 | Broaden `invalidateQueries` to `['mappings']` in MappingPage | `pages/MappingPage.tsx:90,168,184` | DONE |
| 1.4 | Init `selectedProjectId` from PipelineContext in LoadExecutionPage | `pages/LoadExecutionPage.tsx:64` | DONE |
| 1.5 | Add `useEffect` sync for pipeline `projectId` → local state | `pages/LoadExecutionPage.tsx` + `pages/MappingPage.tsx` | DONE |
| 1.6 | Verify: create mapping → navigate → return → mapping in dropdown | E2E test | TODO |

### Acceptance Criteria
- [ ] Create mapping in Map stage → navigate to Load → navigate back to Map → mapping visible
- [ ] LoadExecutionPage auto-selects project from pipeline context bar
- [ ] No duplicate query fetches (check React Query DevTools)

---

## Phase 2: Load Orchestration Record Selection (P0 — 2-3 days)

### Goal
Users can select specific records for load execution, with "Select All" and record limit options.

### Tasks

| # | Task | File(s) | Status |
|---|------|---------|--------|
| 2.1 | Create `LoadRecordSelector` component | `components/loading/LoadRecordSelector.tsx` (NEW) | DONE |
| 2.2 | Add load table data query (verify/create endpoint) | `api/v1/endpoints/table_registry.py` | DONE |
| 2.3 | Add record selection state to LoadExecutionPage | `pages/LoadExecutionPage.tsx` | DONE |
| 2.4 | Add status filter tabs (Pending/Failed/Success/All) | `components/loading/LoadRecordSelector.tsx` | DONE |
| 2.5 | Add Select All / Deselect All toggle | `components/loading/LoadRecordSelector.tsx` | DONE |
| 2.6 | Add record limit input | `components/loading/LoadRecordSelector.tsx` | DONE |
| 2.7 | Add "Execute Selected" button + mutation | `pages/LoadExecutionPage.tsx` | DONE |
| 2.8 | Add "Execute All Pending" button | `pages/LoadExecutionPage.tsx` | DONE |
| 2.9 | Backend: support `record_ids` in `record_filter` | `services/load_execution_service.py` | DONE (already supported as `src_ids`) |
| 2.10 | Backend: add `record_ids` to schema | `schemas/load_execution_schemas.py` | DONE (already supported as Dict) |
| 2.11 | Add load table data query API (if missing) | `lib/load-execution-api.ts` | DONE |
| 2.12 | Update E2E test Step 13 to use UI record selection | `e2e/tests/supplier-load/supplier-load-ui-e2e.spec.ts` | DONE |

### Component Design: `LoadRecordSelector`

```typescript
interface LoadRecordSelectorProps {
  loadTableId: string
  onSelectionChange: (selection: RecordSelection) => void
}

interface RecordSelection {
  mode: 'all' | 'selected' | 'limit'
  recordIds?: string[]    // For mode='selected'
  limit?: number          // For mode='limit'
  statusFilter?: string   // 'pending' | 'failed' | 'all'
}
```

### API Changes

**New/Modified Endpoint**: `GET /api/v1/oracle-fusion/table-registry/load-tables/{id}/data`
```
Query Params:
  - load_status: string (pending|success|failed|all)
  - limit: int (default 100, max 500)
  - offset: int (pagination)
  - columns: string (comma-separated, for performance)
```

**Modified Request**: `POST /api/v1/load-executions`
```json
{
  "record_filter": {
    "record_ids": ["uuid1", "uuid2"],  // NEW: specific records
    "limit": 1,                         // existing: max records
    "load_status": "pending"            // existing: filter by status
  }
}
```

### Acceptance Criteria
- [ ] Select load table → records appear in grid with checkboxes
- [ ] Status tabs filter records (Pending/Failed/Success)
- [ ] "Select All" toggles all visible checkboxes
- [ ] "Execute Selected" loads only checked records
- [ ] Record limit input constrains execution
- [ ] Progress shows correct total (selected count, not all pending)
- [ ] E2E test loads 1 record via UI record selection

---

## Phase 3: Endpoint Discovery → Load Table Flow (P1 — 2 days)

### Goal
Full UI-driven flow from endpoint search → schema extraction → load table generation.

### Tasks

| # | Task | File(s) | Status |
|---|------|---------|--------|
| 3.1 | Auto-expand modules when search is active | `pages/OracleDiscoveryPage.tsx` | DONE |
| 3.2 | Add project selector in Load Table tab (for unassigned endpoints) | `components/oracle-discovery/EndpointDetailSheet.tsx` | DONE |
| 3.3 | Verify schema extraction polling works correctly | `components/oracle-discovery/EndpointDetailSheet.tsx` | DONE (existing polling logic verified) |
| 3.4 | Add "Assign to Project" button on endpoint row | `pages/OracleDiscoveryPage.tsx` | DEFERRED (project selector in Load Table tab is sufficient) |
| 3.5 | Update E2E test Step 9 to use UI flow | `e2e/tests/supplier-load/supplier-load-ui-e2e.spec.ts` | DONE (already uses UI with API fallback) |

### E2E Flow (after fix)

```
1. Navigate to Endpoint Discovery
2. Search "Supplier" → modules auto-expand → supplier endpoint visible
3. Click endpoint row → detail view opens
4. Click "Schema" tab → click "Extract Schema"
5. Wait for extraction complete (polling)
6. Click "Load Table" tab → click "Generate Load Table"
7. Wait for success toast
8. Verify table listed in existing tables
```

### Acceptance Criteria
- [ ] Search "Supplier" → endpoint found and clickable
- [ ] Schema extraction completes with status indicator
- [ ] Load Table tab shows "Generate" button (not project warning)
- [ ] Generate succeeds with toast notification
- [ ] E2E test Step 9 runs fully via UI

---

## Phase 4: Response Capture & DNU Prefix (P1 — 1 day)

### Goal
Response tables are created after successful load and visible in Reference Table Manager. DNU prefix prevents Oracle duplicate errors.

### Tasks

| # | Task | File(s) | Status |
|---|------|---------|--------|
| 4.1 | Auto-suggest capture config after schema extraction | `components/oracle-discovery/EndpointDetailSheet.tsx` | DONE |
| 4.2 | Auto-save suggested config to endpoint | `components/oracle-discovery/EndpointDetailSheet.tsx` | DONE |
| 4.3 | Verify `ResponseTableService` creates dynamic tables | `services/response_table_service.py` | TODO (runtime verification) |
| 4.4 | Verify `ResponseCaptureService` creates config-based tables | `services/response_capture_service.py` | TODO (runtime verification) |
| 4.5 | Add DNU prefix strategy to E2E test | `e2e/tests/supplier-load/supplier-load-ui-e2e.spec.ts` | DONE (already has DNU prefix) |
| 4.6 | Update E2E Steps 13b/13d to verify response tables | `e2e/tests/supplier-load/supplier-load-ui-e2e.spec.ts` | DONE (already verifies via API) |

### DNU Prefix Options

| Option | Approach | Pros | Cons |
|--------|----------|------|------|
| A: Constant mapping | Map `Supplier` to constant `DNU-01-{run}` | Simple | Loses original vendor name |
| B: Expression mapping | `CONCAT('DNU-01-', source.Vendor_Name)` | Preserves original | Needs expression support in mapper |
| C: Source data update | UPDATE source table before mapping | Clean | Modifies source data |
| **D: Load table update** | **UPDATE load table after mapping execution** | **No source/mapping changes** | **Extra SQL step** |

**Recommended**: Option D — After mapping execution completes, run:
```sql
UPDATE load_fin_supplier_rest_create_v1
SET "Supplier" = CONCAT('DNU-{PAD2}-', "Supplier")
WHERE _load_status = 'pending';
```

### Acceptance Criteria
- [ ] Response capture config auto-configured after schema extraction
- [ ] Load 1 record with DNU prefix → success (no duplicate)
- [ ] `oracle_response` table created in Client Data DB
- [ ] `response_capture` table created (if config saved)
- [ ] Reference Table Manager shows response tables
- [ ] Response table data viewable in OracleDataGrid
- [ ] E2E test 13b/13d see response tables with row count > 0

---

## Overall Timeline

```
Week 1:
  Day 1: Phase 1 (MappingSelector fix) — implement + test
  Day 2: Phase 2 start (LoadRecordSelector component)
  Day 3: Phase 2 complete (backend record_ids + UI integration)

Week 2:
  Day 4: Phase 3 (Endpoint Discovery search + Load Table flow)
  Day 5: Phase 4 (Response capture auto-config + DNU prefix)
  Day 6: Full E2E test run + fix cycle
  Day 7: Documentation with screenshots (Word format)
```

---

## Dependencies Graph

```
Phase 1 ──→ Phase 2 ──→ E2E Test Update
   │                         ↑
   └──→ Phase 3 ────────────┘
              ↓
         Phase 4 ──→ E2E Test Update
```

Phase 1 must complete first (mapping selector + context fixes).
Phase 2 and 3 can run in parallel.
Phase 4 depends on Phase 3 (response capture on endpoint).
Final E2E test update depends on all phases.

---

## Supporting: DFMiner BU Reference Tables

> See [DFMiner_BU_Reference_Tables.md](./DFMiner_BU_Reference_Tables.md) for full design.

### Summary

DFMiner extracts Business Unit data from Oracle Fusion via BIP SOAP SQL passthrough, saves as `ref_dfm_business_units` reference table, and makes BU values available for mapping to supplier site `ProcurementBU` field.

### Tasks

| # | Task | Status |
|---|------|--------|
| S.1 | Run BU extraction query via DFMiner (seed template ID 3) | READY |
| S.2 | Save results as reference table `ref_dfm_business_units` | READY |
| S.3 | Map `source.BU` → `load.ProcurementBU` using reference lookup | Phase 2 |

**No code changes needed** — all capabilities already exist in DFMiner (RefTableService) and Mapping UI.
