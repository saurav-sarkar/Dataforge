/**
 * OracleDataGrid — Reusable AG Grid wrapper for Oracle data viewing.
 *
 * Features:
 * - Quick search (AG Grid built-in quickFilterText)
 * - Column visibility popover with select/deselect all + column search
 * - Per-column filters (AG Grid built-in)
 * - Row numbers pinned left
 * - CSV export
 * - Record count badge
 * - Humanized column headers
 * - AG Grid pagination with page size selector
 * - Enhanced scrollbar visibility
 * - CSS-based fullscreen (no browser Fullscreen API — ensures portals work)
 */
import { useState, useMemo, useCallback, useRef, useEffect, type ChangeEvent } from 'react'
import { AgGridReact } from 'ag-grid-react'
import {
  AllCommunityModule,
  ModuleRegistry,
  type ColDef,
  type GridApi,
  type GridReadyEvent,
  type CellValueChangedEvent,
} from 'ag-grid-community'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Popover, PopoverContent, PopoverTrigger,
} from '@/components/ui/popover'
import { Checkbox } from '@/components/ui/checkbox'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Search, Download, Columns3, ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, EyeOff, Maximize2, Minimize2, Wand2 } from 'lucide-react'
import { humanizeFieldName } from '@/components/oracle-discovery/EndpointDetailSheet'
import RecordDetailDrawer from '@/components/RecordDetailDrawer'
import { applyFormatToValue, type FormatOperation } from '@/components/ColumnFormatMenu'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

// Register AG Grid community modules
ModuleRegistry.registerModules([AllCommunityModule])

export interface OracleDataGridProps {
  rows: Record<string, unknown>[]
  columns?: string[]
  totalRows?: number
  isLoading?: boolean
  showRowNumbers?: boolean
  toolbarExtra?: React.ReactNode
  /** Default page size (default: 100) */
  defaultPageSize?: number
  /** Theme mode — controls AG Grid light/dark theme class */
  theme?: 'dark' | 'light'
  /** Enable cell editing for data columns (default: false) */
  editable?: boolean
  /** Callback fired when a cell value is changed */
  onCellValueChanged?: (event: {
    field: string; oldValue: unknown; newValue: unknown;
    data: Record<string, unknown>
  }) => void
  /** Columns starting with this prefix are NOT editable (e.g. '_src_') */
  metaColumnPrefix?: string
  /** Callback for bulk operations (column formatting). Receives all changed cells at once. */
  onBulkCellsChanged?: (changes: { field: string; data: Record<string, unknown>; oldValue: unknown; newValue: unknown }[]) => void
  /** Server-side column formatting. When provided, Clean toolbar calls this instead of client-side formatting. */
  onServerFormatColumn?: (column: string, operation: string) => void
  /** Server-side pagination: when true, rows are already one page — grid won't slice */
  serverPagination?: boolean
  /** Server page (1-indexed) */
  serverPage?: number
  /** Server page size */
  serverPageSize?: number
  /** Callback when user changes page/pageSize in server mode */
  onServerPageChange?: (page: number, pageSize: number) => void
}

const PAGE_SIZE_OPTIONS = [50, 100, 250, 500, 1000, 5000, 10000]

export default function OracleDataGrid({
  rows,
  columns: columnsProp,
  totalRows,
  isLoading = false,
  showRowNumbers = true,
  toolbarExtra,
  defaultPageSize = 100,
  theme = 'dark',
  editable = false,
  onCellValueChanged,
  metaColumnPrefix,
  onBulkCellsChanged,
  onServerFormatColumn,
  serverPagination = false,
  serverPage = 1,
  serverPageSize,
  onServerPageChange,
}: OracleDataGridProps) {
  const gridApiRef = useRef<GridApi | null>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const [quickFilter, setQuickFilter] = useState('')
  const [hiddenCols, setHiddenCols] = useState<Set<string>>(new Set())
  const [hideBlankCols, setHideBlankCols] = useState(false)
  const [isFullscreen, setIsFullscreen] = useState(false)

  // Editable mode: selected column for formatting
  const [formatColumn, setFormatColumn] = useState<string | null>(null)
  const [metaColsInitialized, setMetaColsInitialized] = useState(false)

  // CSS-based fullscreen: toggle fixed overlay (no browser Fullscreen API)
  // This keeps all Radix portals (Popover, Select, DropdownMenu, Sheet) working
  const toggleFullscreen = useCallback(() => {
    setIsFullscreen(prev => !prev)
  }, [])

  // Escape key exits CSS fullscreen
  useEffect(() => {
    if (!isFullscreen) return
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsFullscreen(false)
    }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [isFullscreen])

  // Pagination state
  const [currentPage, setCurrentPage] = useState(0)
  const [pageSize, setPageSize] = useState(defaultPageSize)

  // Derive column list from rows if not provided
  const allColumns = useMemo(() => {
    if (columnsProp?.length) return columnsProp
    if (!rows.length) return []
    return Object.keys(rows[0]).filter(k => k !== 'links')
  }, [columnsProp, rows])

  // Auto-hide meta columns on first load (e.g. _src_ columns)
  useEffect(() => {
    if (metaColumnPrefix && allColumns.length > 0 && !metaColsInitialized) {
      const metaCols = allColumns.filter(col => col.startsWith(metaColumnPrefix))
      if (metaCols.length > 0) {
        setHiddenCols(new Set(metaCols))
      }
      setMetaColsInitialized(true)
    }
  }, [metaColumnPrefix, allColumns, metaColsInitialized])

  // Detect columns where every row is null/empty
  const blankCols = useMemo(() => {
    if (!rows.length) return new Set<string>()
    const blank = new Set<string>()
    for (const col of allColumns) {
      const allBlank = rows.every(row => {
        const v = row[col]
        return v == null || v === ''
      })
      if (allBlank) blank.add(col)
    }
    return blank
  }, [rows, allColumns])

  // Effective hidden columns (user-hidden + optionally blank)
  const effectiveHiddenCols = useMemo(() => {
    if (!hideBlankCols) return hiddenCols
    const merged = new Set(hiddenCols)
    for (const col of blankCols) merged.add(col)
    return merged
  }, [hiddenCols, hideBlankCols, blankCols])

  // Pagination computed values — server vs client mode (computed early for use in columnDefs)
  const effectivePageSize = serverPagination ? (serverPageSize ?? pageSize) : pageSize
  const totalRecords = serverPagination ? (totalRows ?? rows.length) : rows.length
  const totalPages = Math.max(1, Math.ceil(totalRecords / effectivePageSize))
  // In server mode, page is controlled externally (1-indexed → 0-indexed)
  const safeCurrentPage = serverPagination
    ? Math.min(Math.max(serverPage - 1, 0), totalPages - 1)
    : Math.min(currentPage, totalPages - 1)
  const startIdx = safeCurrentPage * effectivePageSize
  const endIdx = Math.min(startIdx + effectivePageSize, totalRecords)
  // In server mode, rows ARE the page — don't slice. In client mode, slice.
  const pageRows = serverPagination ? rows : rows.slice(startIdx, endIdx)

  // Column definitions
  const columnDefs = useMemo<ColDef[]>(() => {
    const defs: ColDef[] = []

    if (showRowNumbers) {
      defs.push({
        headerName: '#',
        valueGetter: (params) => {
          const idx = params.node?.rowIndex ?? 0
          return startIdx + idx + 1
        },
        width: 75,
        pinned: 'left',
        editable: false,
        sortable: false,
        filter: false,
        suppressMovable: true,
        cellStyle: {
          color: 'hsl(var(--muted-foreground))',
          fontSize: '11px',
          textAlign: 'center',
        },
      })
    }

    for (const col of allColumns) {
      if (effectiveHiddenCols.has(col)) continue
      const isMeta = metaColumnPrefix ? col.startsWith(metaColumnPrefix) : false
      defs.push({
        headerName: humanizeFieldName(col),
        field: col,
        editable: editable && !isMeta,
        sortable: true,
        filter: true,
        resizable: true,
        minWidth: 100,
        ...(isMeta ? {
          cellStyle: {
            color: 'hsl(var(--muted-foreground) / 0.4)',
            fontStyle: 'italic',
            backgroundColor: 'hsl(var(--muted) / 0.2)',
          },
        } : {}),
        cellRenderer: editable ? undefined : (params: { value: unknown }) => {
          const val = params.value
          if (val == null) return ''
          if (typeof val === 'object') {
            return Array.isArray(val) ? `[${(val as unknown[]).length}]` : '{...}'
          }
          return String(val)
        },
      })
    }

    // Row detail (transpose) action button — pinned right
    defs.push({
      headerName: '',
      colId: '_action_detail',
      width: 44,
      pinned: 'right',
      editable: false,
      sortable: false,
      filter: false,
      suppressMovable: true,
      cellRenderer: (params: { data: Record<string, unknown>; node: { rowIndex: number | null } }) => {
        if (!params.data) return null
        return (
          <button
            className="w-full h-full flex items-center justify-center opacity-40 hover:opacity-100 transition-opacity"
            title="View record detail"
            onClick={(e) => {
              e.stopPropagation()
              const globalIdx = startIdx + (params.node.rowIndex ?? 0)
              setDetailRecord(params.data)
              setDetailRowIndex(globalIdx)
              setDetailOpen(true)
            }}
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect width="18" height="18" x="3" y="3" rx="2"/>
              <line x1="3" x2="21" y1="9" y2="9"/>
              <line x1="3" x2="21" y1="15" y2="15"/>
            </svg>
          </button>
        )
      },
    })

    return defs
  }, [allColumns, effectiveHiddenCols, showRowNumbers, startIdx, editable, metaColumnPrefix])

  const defaultColDef = useMemo<ColDef>(() => ({
    editable: false,
    sortable: true,
    filter: true,
    floatingFilter: true,
    resizable: true,
    minWidth: 100,
  }), [])

  const handleCellValueChanged = useCallback((event: CellValueChangedEvent) => {
    if (onCellValueChanged && event.colDef.field) {
      onCellValueChanged({
        field: event.colDef.field,
        oldValue: event.oldValue,
        newValue: event.newValue,
        data: event.data,
      })
    }
  }, [onCellValueChanged])

  // Column formatting: apply a format operation to all rows in the selected column
  const handleColumnFormat = useCallback((op: FormatOperation) => {
    if (!formatColumn) return

    // Server-side formatting: applies to ALL rows across all pages
    if (onServerFormatColumn) {
      onServerFormatColumn(formatColumn, op)
      return
    }

    // Client-side fallback: only applies to rows loaded in grid
    const api = gridApiRef.current
    if (!api) return

    const changes: { field: string; data: Record<string, unknown>; oldValue: unknown; newValue: unknown }[] = []
    api.forEachNode((node) => {
      if (!node.data) return
      const oldVal = node.data[formatColumn]
      const newVal = applyFormatToValue(oldVal, op)
      if (newVal !== oldVal) {
        changes.push({ field: formatColumn, data: node.data, oldValue: oldVal, newValue: newVal })
        node.setDataValue(formatColumn, newVal)
      }
    })

    if (changes.length > 0 && onBulkCellsChanged) {
      onBulkCellsChanged(changes)
    }
  }, [formatColumn, onServerFormatColumn, onBulkCellsChanged])

  // Data columns available for formatting (exclude meta columns)
  const editableColumns = useMemo(() => {
    if (!editable) return []
    return allColumns.filter(col => !(metaColumnPrefix && col.startsWith(metaColumnPrefix)))
  }, [editable, allColumns, metaColumnPrefix])

  const onGridReady = useCallback((params: GridReadyEvent) => {
    gridApiRef.current = params.api
  }, [])

  const handleExportCsv = () => {
    gridApiRef.current?.exportDataAsCsv({ fileName: 'oracle-data-export.csv' })
  }

  const toggleColumn = (col: string) => {
    setHiddenCols(prev => {
      const next = new Set(prev)
      if (next.has(col)) next.delete(col)
      else next.add(col)
      return next
    })
  }

  const showAllColumns = () => { setHiddenCols(new Set()); setHideBlankCols(false) }
  const hideAllColumns = () => setHiddenCols(new Set(allColumns))
  const visibleCount = allColumns.length - effectiveHiddenCols.size
  const allVisible = effectiveHiddenCols.size === 0
  const noneVisible = effectiveHiddenCols.size === allColumns.length
  const displayTotal = totalRows ?? rows.length

  // Record detail drawer state
  const [detailOpen, setDetailOpen] = useState(false)
  const [detailRecord, setDetailRecord] = useState<Record<string, unknown> | null>(null)
  const [detailRowIndex, setDetailRowIndex] = useState(0)

  const handleDetailNavigate = useCallback((delta: -1 | 1) => {
    const newIdx = detailRowIndex + delta
    if (newIdx < 0 || newIdx >= rows.length) return
    setDetailRecord(rows[newIdx])
    setDetailRowIndex(newIdx)
  }, [detailRowIndex, rows])

  // Column search within the popover
  const [colSearch, setColSearch] = useState('')

  const goToPage = (page: number) => {
    const p = Math.max(0, Math.min(page, totalPages - 1))
    if (serverPagination && onServerPageChange) {
      onServerPageChange(p + 1, effectivePageSize) // callback is 1-indexed
    } else {
      setCurrentPage(p)
    }
  }

  const handlePageSizeChange = (newSize: string) => {
    const size = Number(newSize)
    if (serverPagination && onServerPageChange) {
      onServerPageChange(1, size) // reset to page 1
    } else {
      setPageSize(size)
      setCurrentPage(0)
    }
  }

  return (
    <div
      ref={containerRef}
      className={`flex flex-col gap-2 ${
        isFullscreen
          ? 'fixed inset-0 z-50 bg-background p-3'
          : 'h-full'
      }`}
      role="region"
      aria-label="Data grid"
    >
      {/* Toolbar */}
      <div className="flex items-center gap-2 flex-wrap" role="toolbar" aria-label="Grid controls">
        {/* ── Left group ── */}

        {/* Quick search */}
        <div className="relative flex-1 min-w-[200px] max-w-[320px]">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" aria-hidden="true" />
          <Input
            placeholder="Quick search..."
            value={quickFilter}
            onChange={e => setQuickFilter(e.target.value)}
            className="h-8 pl-8 text-xs"
            aria-label="Quick search across all columns"
          />
        </div>

        {/* Column visibility */}
        <Popover>
          <PopoverTrigger asChild>
            <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" aria-label="Toggle column visibility">
              <Columns3 className="w-3.5 h-3.5" aria-hidden="true" />
              Columns
              {hiddenCols.size > 0 && (
                <Badge variant="secondary" className="text-[9px] px-1 py-0 ml-0.5">
                  {visibleCount}/{allColumns.length}
                </Badge>
              )}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-72 p-0" align="start">
            {/* Search columns */}
            <div className="p-2 border-b border-border">
              <div className="relative">
                <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3 h-3 text-muted-foreground" />
                <Input
                  placeholder="Search columns..."
                  value={colSearch}
                  onChange={(e: ChangeEvent<HTMLInputElement>) => setColSearch(e.target.value)}
                  className="h-7 pl-7 text-xs"
                />
              </div>
            </div>

            {/* Select All / Deselect All */}
            <div className="px-3 py-2 border-b border-border flex items-center justify-between">
              <label className="flex items-center gap-2 cursor-pointer">
                <Checkbox
                  checked={allVisible ? true : noneVisible ? false : 'indeterminate'}
                  onCheckedChange={(checked) => {
                    if (checked) showAllColumns()
                    else hideAllColumns()
                  }}
                />
                <span className="text-xs font-medium text-foreground">
                  {allVisible ? 'Deselect All' : 'Select All'}
                </span>
              </label>
              <span className="text-[10px] text-muted-foreground tabular-nums">
                {visibleCount}/{allColumns.length}
              </span>
            </div>

            {/* Column list */}
            <ScrollArea className="h-[400px]">
              <div className="p-2 space-y-0.5">
                {allColumns
                  .filter(col => !colSearch || humanizeFieldName(col).toLowerCase().includes(colSearch.toLowerCase()) || col.toLowerCase().includes(colSearch.toLowerCase()))
                  .map(col => (
                    <label key={col} className="flex items-center gap-2 px-1.5 py-1 rounded hover:bg-muted/40 cursor-pointer">
                      <Checkbox
                        checked={!hiddenCols.has(col)}
                        onCheckedChange={() => toggleColumn(col)}
                      />
                      <span className="text-xs text-foreground truncate">{humanizeFieldName(col)}</span>
                    </label>
                  ))}
              </div>
            </ScrollArea>
          </PopoverContent>
        </Popover>

        {/* Separator + record count */}
        <div className="h-5 w-px bg-border mx-1" />
        <Badge variant="outline" className="text-[10px] h-6 font-mono">
          {totalRecords.toLocaleString()} {displayTotal > totalRecords ? `of ${displayTotal.toLocaleString()}` : ''} records
        </Badge>

        {/* CSV export */}
        <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={handleExportCsv} aria-label="Export as CSV">
          <Download className="w-3.5 h-3.5" /> CSV
        </Button>

        {/* Hide blank columns toggle */}
        {blankCols.size > 0 && (
          <Button
            variant={hideBlankCols ? 'secondary' : 'outline'}
            size="sm"
            className="h-8 gap-1.5 text-xs"
            onClick={() => setHideBlankCols(prev => !prev)}
            aria-label={hideBlankCols ? 'Show blank columns' : 'Hide blank columns'}
            aria-pressed={hideBlankCols}
          >
            <EyeOff className="w-3.5 h-3.5" />
            {hideBlankCols ? `Blanks hidden (${blankCols.size})` : `Hide blanks (${blankCols.size})`}
          </Button>
        )}

        {/* Cleaning tools (editable mode only) */}
        {editable && editableColumns.length > 0 && (
          <>
            <div className="h-5 w-px bg-border mx-1" />
            <Select
              value={formatColumn ?? '__none__'}
              onValueChange={(v) => setFormatColumn(v === '__none__' ? null : v)}
            >
              <SelectTrigger className="h-8 w-44 text-xs">
                <SelectValue placeholder="Select column..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__none__">Select column...</SelectItem>
                {editableColumns.map(col => (
                  <SelectItem key={col} value={col}>{humanizeFieldName(col)}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  className="h-8 gap-1.5 text-xs"
                  disabled={!formatColumn}
                >
                  <Wand2 className="w-3.5 h-3.5" /> Clean
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start">
                <DropdownMenuLabel className="text-[11px] text-muted-foreground">
                  {formatColumn ? `Apply to "${humanizeFieldName(formatColumn)}"` : 'Select a column first'}
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('trim')}>Trim Whitespace</DropdownMenuItem>
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('uppercase')}>UPPERCASE</DropdownMenuItem>
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('lowercase')}>lowercase</DropdownMenuItem>
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('titlecase')}>Title Case</DropdownMenuItem>
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('snakecase')}>snake_case</DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('remove_linebreaks')}>Remove Line Breaks</DropdownMenuItem>
                <DropdownMenuItem className="text-xs" onClick={() => handleColumnFormat('remove_special_chars')}>Remove Special Characters</DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </>
        )}

        {/* Extra toolbar content */}
        {toolbarExtra}

        {/* ── Right group (fullscreen toggle, always last) ── */}
        <div className="ml-auto">
          <Button
            variant="outline"
            size="sm"
            className="h-8 w-8 p-0"
            onClick={toggleFullscreen}
            aria-label={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'}
            title={isFullscreen ? 'Exit fullscreen (Esc)' : 'Fullscreen'}
          >
            {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
          </Button>
        </div>
      </div>

      {/* Grid with enhanced scrollbars */}
      <div className={`flex-1 ${theme === 'light' ? 'ag-theme-quartz' : 'ag-theme-quartz-dark'} oracle-data-grid`} style={{ width: '100%', height: '100%' }}>
        <AgGridReact
          rowData={pageRows}
          columnDefs={columnDefs}
          defaultColDef={defaultColDef}
          quickFilterText={quickFilter}
          onGridReady={onGridReady}
          animateRows={false}
          {...(editable ? {
            undoRedoCellEditing: true,
            undoRedoCellEditingLimit: 50,
            stopEditingWhenCellsLoseFocus: true,
            onCellValueChanged: handleCellValueChanged,
          } : {
            suppressCellFocus: true,
            enableCellTextSelection: true,
          })}
          loading={isLoading}
          rowHeight={32}
          headerHeight={36}
        />
      </div>

      {/* Pagination bar */}
      {totalRecords > 0 && (
        <nav className="flex items-center justify-between gap-4 px-1 py-1.5 border-t border-border" aria-label="Pagination">
          {/* Left: page size selector */}
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-muted-foreground">Rows per page</span>
            <Select value={String(pageSize)} onValueChange={handlePageSizeChange}>
              <SelectTrigger className="h-7 w-[70px] text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {PAGE_SIZE_OPTIONS.map(size => (
                  <SelectItem key={size} value={String(size)}>{size}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Center: showing range */}
          <span className="text-[11px] text-muted-foreground tabular-nums">
            <span className="font-medium text-foreground">{(startIdx + 1).toLocaleString()}</span>
            {' - '}
            <span className="font-medium text-foreground">{endIdx.toLocaleString()}</span>
            {' of '}
            <span className="font-medium text-foreground">{totalRecords.toLocaleString()}</span>
            {displayTotal > totalRecords && (
              <span className="text-muted-foreground/60"> ({displayTotal.toLocaleString()} total in Oracle)</span>
            )}
          </span>

          {/* Right: page navigation */}
          <div className="flex items-center gap-1">
            <span className="text-[11px] text-muted-foreground mr-1 tabular-nums">
              Page <span className="font-medium text-foreground">{safeCurrentPage + 1}</span> of <span className="font-medium text-foreground">{totalPages}</span>
            </span>
            <Button
              variant="outline" size="sm"
              className="h-7 w-7 p-0"
              disabled={safeCurrentPage === 0}
              onClick={() => goToPage(0)}
              title="First page"
              aria-label="First page"
            >
              <ChevronsLeft className="w-3.5 h-3.5" />
            </Button>
            <Button
              variant="outline" size="sm"
              className="h-7 w-7 p-0"
              disabled={safeCurrentPage === 0}
              onClick={() => goToPage(safeCurrentPage - 1)}
              title="Previous page"
              aria-label="Previous page"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </Button>
            <Button
              variant="outline" size="sm"
              className="h-7 w-7 p-0"
              disabled={safeCurrentPage >= totalPages - 1}
              onClick={() => goToPage(safeCurrentPage + 1)}
              title="Next page"
              aria-label="Next page"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
            <Button
              variant="outline" size="sm"
              className="h-7 w-7 p-0"
              disabled={safeCurrentPage >= totalPages - 1}
              onClick={() => goToPage(totalPages - 1)}
              title="Last page"
              aria-label="Last page"
            >
              <ChevronsRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </nav>
      )}

      {/* Record detail drawer */}
      <RecordDetailDrawer
        open={detailOpen}
        onOpenChange={setDetailOpen}
        record={detailRecord}
        columns={allColumns}
        rowIndex={detailRowIndex + 1}
        totalRows={rows.length}
        onNavigate={handleDetailNavigate}
      />

      {/* Enhanced scrollbar styles */}
      <style>{`
        .oracle-data-grid ::-webkit-scrollbar {
          width: 12px;
          height: 12px;
        }
        .oracle-data-grid ::-webkit-scrollbar-track {
          background: hsl(var(--muted) / 0.3);
          border-radius: 6px;
        }
        .oracle-data-grid ::-webkit-scrollbar-thumb {
          background: hsl(var(--muted-foreground) / 0.35);
          border-radius: 6px;
          border: 2px solid transparent;
          background-clip: content-box;
        }
        .oracle-data-grid ::-webkit-scrollbar-thumb:hover {
          background: hsl(var(--muted-foreground) / 0.55);
          background-clip: content-box;
        }
        .oracle-data-grid ::-webkit-scrollbar-corner {
          background: transparent;
        }
        /* Firefox scrollbar styling */
        .oracle-data-grid * {
          scrollbar-width: auto;
          scrollbar-color: hsl(var(--muted-foreground) / 0.35) hsl(var(--muted) / 0.3);
        }
      `}</style>
    </div>
  )
}
