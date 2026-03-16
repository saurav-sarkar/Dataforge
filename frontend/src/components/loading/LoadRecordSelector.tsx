// ═══════════════════════════════════════════════════════════
// LoadRecordSelector — Select records for load execution
// Displays load table rows with checkboxes, status filters,
// and Select All / record limit options
// ═══════════════════════════════════════════════════════════

import { useState, useEffect, useMemo, useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Checkbox } from '@/components/ui/checkbox'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  RefreshCcw, ChevronLeft, ChevronRight, Loader2, Database,
} from 'lucide-react'
import {
  loadExecutionApi,
  type RecordSelection,
} from '@/lib/load-execution-api'

// ─── Props ──────────────────────────────────────────────────────────────

interface LoadRecordSelectorProps {
  loadTableId: string | null
  onSelectionChange: (selection: RecordSelection) => void
  disabled?: boolean
}

// ─── Constants ──────────────────────────────────────────────────────────

const PAGE_SIZE = 50
const SYSTEM_COL_PREFIXES = ['_src_', '_load_', '_oracle_', '_execution_']

function isSystemColumn(name: string): boolean {
  return SYSTEM_COL_PREFIXES.some(p => name.startsWith(p))
}

// ─── Status badge ───────────────────────────────────────────────────────

const STATUS_BADGE: Record<string, string> = {
  pending: 'bg-slate-500/15 text-slate-400',
  success: 'bg-emerald-500/15 text-emerald-400',
  failed: 'bg-red-500/15 text-red-400',
}

// ─── Component ──────────────────────────────────────────────────────────

export default function LoadRecordSelector({
  loadTableId,
  onSelectionChange,
  disabled,
}: LoadRecordSelectorProps) {
  const [statusFilter, setStatusFilter] = useState<string>('pending')
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())
  const [recordLimit, setRecordLimit] = useState<string>('')
  const [page, setPage] = useState(0)

  // Reset state when load table changes
  useEffect(() => {
    setSelectedIds(new Set())
    setRecordLimit('')
    setPage(0)
    setStatusFilter('pending')
  }, [loadTableId])

  // ─── Data Query ─────────────────────────────────────────────────────

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['load-table-data', loadTableId, statusFilter, page],
    queryFn: () => loadExecutionApi.loadTableData(loadTableId!, {
      load_status: statusFilter === 'all' ? undefined : statusFilter,
      limit: PAGE_SIZE,
      offset: page * PAGE_SIZE,
    }),
    enabled: !!loadTableId,
    staleTime: 10_000,
  })

  const rows = data?.rows ?? []
  const totalRows = data?.total_rows ?? 0
  const statusCounts = data?.status_counts ?? { pending: 0, success: 0, failed: 0 }
  const totalPages = Math.max(1, Math.ceil(totalRows / PAGE_SIZE))

  // ─── Display columns ───────────────────────────────────────────────

  const displayColumns = useMemo(() => {
    const allCols = data?.columns ?? []
    const dataCols = allCols.filter(c => !isSystemColumn(c))
    // Show first 4 data columns + _load_status
    const shown = dataCols.slice(0, 4)
    if (allCols.includes('_load_status') && !shown.includes('_load_status')) {
      shown.push('_load_status')
    }
    return shown
  }, [data?.columns])

  // ─── Selection helpers ────────────────────────────────────────────

  const getRowId = useCallback((row: Record<string, unknown>): string => {
    return String(row['_src_id'] ?? row['id'] ?? '')
  }, [])

  const allVisibleIds = useMemo(
    () => rows.map(r => getRowId(r)).filter(Boolean),
    [rows, getRowId]
  )

  const allVisibleSelected = allVisibleIds.length > 0 && allVisibleIds.every(id => selectedIds.has(id))
  const someVisibleSelected = allVisibleIds.some(id => selectedIds.has(id))

  const toggleOne = useCallback((id: string) => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }, [])

  const toggleAllVisible = useCallback(() => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (allVisibleSelected) {
        allVisibleIds.forEach(id => next.delete(id))
      } else {
        allVisibleIds.forEach(id => next.add(id))
      }
      return next
    })
  }, [allVisibleIds, allVisibleSelected])

  // ─── Notify parent of selection changes ───────────────────────────

  useEffect(() => {
    const limitNum = recordLimit ? parseInt(recordLimit, 10) : undefined

    if (limitNum && limitNum > 0) {
      onSelectionChange({
        mode: 'limit',
        limit: limitNum,
        totalPending: statusCounts.pending,
        selectedCount: limitNum,
      })
    } else if (selectedIds.size > 0) {
      onSelectionChange({
        mode: 'selected',
        recordIds: Array.from(selectedIds),
        totalPending: statusCounts.pending,
        selectedCount: selectedIds.size,
      })
    } else {
      onSelectionChange({
        mode: 'all_pending',
        totalPending: statusCounts.pending,
        selectedCount: statusCounts.pending,
      })
    }
  }, [selectedIds, recordLimit, statusCounts.pending]) // eslint-disable-line react-hooks/exhaustive-deps

  // ─── Early returns ────────────────────────────────────────────────

  if (!loadTableId) return null

  // ─── Render ───────────────────────────────────────────────────────

  return (
    <Card>
      <CardContent className="pt-5 space-y-3">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Database className="w-4 h-4 text-blue-400" />
            <h3 className="text-sm font-semibold">Records to Load</h3>
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="h-7 px-2 text-xs"
            onClick={() => void refetch()}
            disabled={isLoading}
          >
            <RefreshCcw className={`w-3 h-3 mr-1 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>

        {/* Status tabs */}
        <Tabs value={statusFilter} onValueChange={(v) => { setStatusFilter(v); setPage(0) }}>
          <TabsList className="h-8">
            <TabsTrigger value="pending" className="text-xs h-7 gap-1">
              Pending
              <Badge variant="secondary" className="text-[9px] px-1 h-4">{statusCounts.pending}</Badge>
            </TabsTrigger>
            <TabsTrigger value="failed" className="text-xs h-7 gap-1">
              Failed
              <Badge variant="secondary" className="text-[9px] px-1 h-4">{statusCounts.failed}</Badge>
            </TabsTrigger>
            <TabsTrigger value="success" className="text-xs h-7 gap-1">
              Success
              <Badge variant="secondary" className="text-[9px] px-1 h-4">{statusCounts.success}</Badge>
            </TabsTrigger>
            <TabsTrigger value="all" className="text-xs h-7">All</TabsTrigger>
          </TabsList>
        </Tabs>

        {/* Select All + Limit row */}
        <div className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2">
            <Checkbox
              checked={allVisibleSelected ? true : someVisibleSelected ? 'indeterminate' : false}
              onCheckedChange={() => toggleAllVisible()}
              disabled={disabled || rows.length === 0}
            />
            <span className="text-xs text-muted-foreground">Select All</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Limit:</span>
            <Input
              className="h-7 w-20 text-xs"
              type="number"
              placeholder="rows"
              min={1}
              value={recordLimit}
              onChange={e => setRecordLimit(e.target.value)}
              disabled={disabled}
            />
          </div>
        </div>

        {/* Data grid */}
        {isLoading ? (
          <div className="flex items-center justify-center py-8 text-sm text-muted-foreground gap-2">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading records...
          </div>
        ) : rows.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            {statusFilter === 'pending' ? 'No pending records' :
             statusFilter === 'failed' ? 'No failed records' :
             statusFilter === 'success' ? 'All records have been loaded' :
             'No records in load table'}
          </div>
        ) : (
          <ScrollArea className="max-h-[350px]">
            <div className="min-w-full">
              {/* Table header */}
              <div
                className="grid items-center gap-0 text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2 border-b border-border bg-muted/30 sticky top-0 z-10"
                style={{
                  gridTemplateColumns: `36px 50px ${displayColumns.map(() => '1fr').join(' ')}`,
                }}
              >
                <div />
                <div>Row</div>
                {displayColumns.map(col => (
                  <div key={col} className="truncate px-1">{col}</div>
                ))}
              </div>

              {/* Table rows */}
              {rows.map((row, idx) => {
                const rowId = getRowId(row)
                const isSelected = selectedIds.has(rowId)

                return (
                  <div
                    key={rowId || idx}
                    className={`grid items-center gap-0 px-3 py-1.5 border-b border-border/40 text-xs transition-colors cursor-pointer hover:bg-muted/30 ${
                      isSelected ? 'bg-blue-500/5' : ''
                    }`}
                    style={{
                      gridTemplateColumns: `36px 50px ${displayColumns.map(() => '1fr').join(' ')}`,
                    }}
                    onClick={() => !disabled && toggleOne(rowId)}
                  >
                    <div>
                      <Checkbox
                        checked={isSelected}
                        onCheckedChange={() => toggleOne(rowId)}
                        disabled={disabled}
                      />
                    </div>
                    <div className="text-muted-foreground font-mono text-[11px]">
                      {page * PAGE_SIZE + idx + 1}
                    </div>
                    {displayColumns.map(col => (
                      <div key={col} className="truncate px-1">
                        {col === '_load_status' ? (
                          <Badge
                            variant="outline"
                            className={`text-[9px] px-1.5 py-0 ${STATUS_BADGE[String(row[col])] ?? ''}`}
                          >
                            {String(row[col] ?? '')}
                          </Badge>
                        ) : (
                          <span className="text-xs">{String(row[col] ?? '')}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )
              })}
            </div>
          </ScrollArea>
        )}

        {/* Pagination */}
        {totalRows > PAGE_SIZE && (
          <div className="flex items-center justify-between pt-1">
            <span className="text-xs text-muted-foreground">
              Showing {page * PAGE_SIZE + 1}-{Math.min((page + 1) * PAGE_SIZE, totalRows)} of {totalRows}
            </span>
            <div className="flex items-center gap-1">
              <Button
                variant="outline"
                size="sm"
                className="h-7 px-2 text-xs"
                disabled={page === 0}
                onClick={() => setPage(p => p - 1)}
              >
                <ChevronLeft className="w-3 h-3 mr-0.5" /> Prev
              </Button>
              <span className="text-xs text-muted-foreground px-2">
                Page {page + 1} of {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                className="h-7 px-2 text-xs"
                disabled={page >= totalPages - 1}
                onClick={() => setPage(p => p + 1)}
              >
                Next <ChevronRight className="w-3 h-3 ml-0.5" />
              </Button>
            </div>
          </div>
        )}

        {/* Selection summary */}
        <div className="flex items-center justify-between pt-1 border-t border-border/50">
          <span className="text-xs text-muted-foreground">
            {recordLimit && parseInt(recordLimit, 10) > 0
              ? `Limit: first ${recordLimit} pending records`
              : selectedIds.size > 0
                ? `Selected: ${selectedIds.size} of ${statusCounts.pending} pending records`
                : `All ${statusCounts.pending} pending records`
            }
          </span>
        </div>
      </CardContent>
    </Card>
  )
}
