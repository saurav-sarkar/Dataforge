# LoadRecordSelector — Component Design

> Component for selecting specific records from a load table for Oracle Fusion load execution.

---

## Overview

The `LoadRecordSelector` is a new React component that displays load table records with checkboxes, allowing users to select specific records for load execution instead of always loading all pending records.

## Location

```
frontend/src/components/loading/LoadRecordSelector.tsx
```

## Props

```typescript
interface LoadRecordSelectorProps {
  loadTableId: string | null
  projectId: string | null
  onSelectionChange: (selection: RecordSelection) => void
  disabled?: boolean
}

interface RecordSelection {
  mode: 'all_pending' | 'selected' | 'limit'
  recordIds?: string[]      // When mode='selected'
  limit?: number            // When mode='limit'
  totalPending: number      // Total pending records count
  selectedCount: number     // Number selected
}
```

## State

```typescript
const [statusFilter, setStatusFilter] = useState<'pending' | 'failed' | 'success' | 'all'>('pending')
const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())
const [selectAllChecked, setSelectAllChecked] = useState(false)
const [recordLimit, setRecordLimit] = useState<string>('')
const [page, setPage] = useState(0)
const PAGE_SIZE = 50
```

## Data Query

```typescript
const { data, isLoading, refetch } = useQuery({
  queryKey: ['load-table-data', loadTableId, statusFilter, page],
  queryFn: () => request<LoadTableDataResponse>(
    `/api/v1/oracle-fusion/table-registry/load-tables/${loadTableId}/data` +
    `?load_status=${statusFilter}&limit=${PAGE_SIZE}&offset=${page * PAGE_SIZE}`
  ),
  enabled: !!loadTableId,
  staleTime: 10_000,
})
```

## Layout

```
┌──────────────────────────────────────────────────────────────────┐
│ Card: "Records to Load"                              [↻ Refresh]│
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Status Tabs:                                                    │
│  [● Pending (1225)] [○ Failed (2)] [○ Success (0)] [○ All]      │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ ☑ Select All                           Limit: [____] rows │  │
│  ├───┬────────┬──────────────┬─────────────┬────────────────┤  │
│  │ ☑ │ Row    │ Supplier     │ AlterName   │ _load_status   │  │
│  ├───┼────────┼──────────────┼─────────────┼────────────────┤  │
│  │ ☑ │ 1      │ TPI CORP     │ TPI         │ pending        │  │
│  │ ☑ │ 2      │ ACME LLC     │ ACME        │ pending        │  │
│  │ ☐ │ 3      │ BETA INC     │ BETA        │ pending        │  │
│  └───┴────────┴──────────────┴─────────────┴────────────────┘  │
│                                                                  │
│  Showing 1-50 of 1225       [◀ Prev] Page 1 of 25 [Next ▶]    │
│                                                                  │
│  ─────────────────────────────────────────────────────────────  │
│  Selected: 2 of 1225 pending records                            │
│                                                                  │
│  [▶ Execute Selected (2)]  [▶▶ Execute All Pending]  [👁 Dry]  │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Backend API

### Load Table Data Endpoint

**Path**: `GET /api/v1/oracle-fusion/table-registry/load-tables/{id}/data`

**Query Params**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `load_status` | string | `all` | Filter: `pending`, `success`, `failed`, `all` |
| `limit` | int | 100 | Max rows |
| `offset` | int | 0 | Pagination offset |
| `columns` | string | (all) | Comma-separated column names |
| `order_by` | string | `_src_id` | Sort column |

**Response**:
```json
{
  "table_name": "load_fin_supplier_rest_create_v1",
  "rows": [
    { "_src_id": "uuid", "Supplier": "TPI CORP", "_load_status": "pending", ... }
  ],
  "total_rows": 1225,
  "columns": ["_src_id", "Supplier", "AlternateName", "_load_status", ...],
  "status_counts": {
    "pending": 1225,
    "success": 0,
    "failed": 2
  }
}
```

### Modified Load Execution Request

**Path**: `POST /api/v1/load-executions`

```json
{
  "endpoint_id": "uuid",
  "load_table_id": "uuid",
  "project_id": "uuid",
  "execution_mode": "serial",
  "batch_size": 50,
  "record_filter": {
    "record_ids": ["src_id_1", "src_id_2"],
    "limit": null,
    "load_status": "pending"
  }
}
```

The `record_ids` field is new. When provided, only those specific `_src_id` values are loaded.

## Column Display

Show a subset of columns in the selector grid for readability:

1. Checkbox column (fixed width)
2. Row number (auto-increment)
3. First 3-4 data columns (excluding `_` prefixed system columns)
4. `_load_status` column (with colored badge)

System columns (`_src_id`, `_execution_id`, `_load_timestamp`, etc.) are hidden but `_src_id` is used as the row key for selection.

## Interactions

| Action | Behavior |
|--------|----------|
| Click checkbox | Toggle single record selection |
| Click "Select All" | Toggle all visible records (current page) |
| Enter limit | Set max records to load (overrides individual selection) |
| Click status tab | Filter records by load status |
| Click "Execute Selected" | Create load execution with `record_ids` filter |
| Click "Execute All Pending" | Create load execution with no filter (all pending) |
| Click "Dry Run" | Create dry run with current selection |
| Click "Refresh" | Refetch load table data |
| Click "Prev/Next" | Navigate pagination |

## Integration with LoadExecutionPage

```typescript
// In LoadExecutionPage.tsx
const [recordSelection, setRecordSelection] = useState<RecordSelection | null>(null)

// After dropdowns (project, endpoint, load table, mode)
{selectedLoadTableId && (
  <LoadRecordSelector
    loadTableId={selectedLoadTableId}
    projectId={selectedProjectId}
    onSelectionChange={setRecordSelection}
  />
)}

// Modified execute mutation
const createMutation = useMutation({
  mutationFn: () => loadExecutionApi.create({
    endpoint_id: selectedEndpointId,
    load_table_id: selectedLoadTableId,
    project_id: selectedProjectId,
    execution_mode: executionMode,
    batch_size: batchSize,
    record_filter: recordSelection?.mode === 'selected'
      ? { record_ids: recordSelection.recordIds }
      : recordSelection?.mode === 'limit'
        ? { limit: recordSelection.limit }
        : undefined,
  }),
})
```

## Edge Cases

| Case | Behavior |
|------|----------|
| No load table selected | Component hidden |
| Load table empty (0 rows) | Show "No records in load table" message |
| All records already loaded (0 pending) | Show "All records have been loaded" + filter to "success" |
| Selection cleared after execution | Reset selection after successful execution start |
| Large load table (10K+ rows) | Paginate at 50 rows/page, don't load all at once |
