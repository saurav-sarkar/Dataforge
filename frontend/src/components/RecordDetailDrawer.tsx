/**
 * RecordDetailDrawer — Transposed record view in a side drawer.
 *
 * Double-click a row in any data grid to open all field name-value pairs
 * stacked vertically — essential for Oracle tables with 50-100+ columns.
 *
 * Features:
 * - Field search/filter (instant, client-side)
 * - Copy single field value or all as JSON
 * - Empty/null values shown dimmed
 * - Prev/Next row navigation (buttons + Arrow keys)
 * - Escape closes the drawer
 */
import { useState, useEffect, useCallback, useMemo } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '@/components/ui/sheet'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Search, ChevronLeft, ChevronRight, Copy, ClipboardList,
} from 'lucide-react'
import { humanizeFieldName } from '@/components/oracle-discovery/EndpointDetailSheet'

export interface RecordDetailDrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  record: Record<string, unknown> | null
  columns: string[]
  rowIndex: number
  totalRows: number
  onNavigate: (delta: -1 | 1) => void
}

export default function RecordDetailDrawer({
  open,
  onOpenChange,
  record,
  columns,
  rowIndex,
  totalRows,
  onNavigate,
}: RecordDetailDrawerProps) {
  const [fieldSearch, setFieldSearch] = useState('')
  const [copiedField, setCopiedField] = useState<string | null>(null)

  // Reset search when record changes
  useEffect(() => { setFieldSearch('') }, [record])

  // Keyboard navigation: Arrow Left/Right for prev/next
  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (!open) return
    // Don't navigate if user is typing in search input
    if ((e.target as HTMLElement)?.tagName === 'INPUT') return
    if (e.key === 'ArrowLeft' && rowIndex > 1) {
      e.preventDefault()
      onNavigate(-1)
    } else if (e.key === 'ArrowRight' && rowIndex < totalRows) {
      e.preventDefault()
      onNavigate(1)
    }
  }, [open, rowIndex, totalRows, onNavigate])

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [handleKeyDown])

  // Filter columns by search term
  const filteredColumns = useMemo(() => {
    if (!fieldSearch) return columns
    const q = fieldSearch.toLowerCase()
    return columns.filter(col =>
      col.toLowerCase().includes(q) ||
      humanizeFieldName(col).toLowerCase().includes(q)
    )
  }, [columns, fieldSearch])

  // Count empty fields
  const emptyCount = useMemo(() => {
    if (!record) return 0
    return columns.filter(col => {
      const v = record[col]
      return v == null || v === ''
    }).length
  }, [record, columns])

  const formatValue = (val: unknown): string => {
    if (val == null || val === '') return ''
    if (typeof val === 'object') {
      try { return JSON.stringify(val, null, 2) } catch { return String(val) }
    }
    return String(val)
  }

  const isEmpty = (val: unknown) => val == null || val === ''

  const copyValue = (col: string) => {
    if (!record) return
    const text = formatValue(record[col])
    navigator.clipboard.writeText(text)
    setCopiedField(col)
    setTimeout(() => setCopiedField(null), 1500)
  }

  const copyAllAsJson = () => {
    if (!record) return
    const obj: Record<string, unknown> = {}
    for (const col of columns) obj[col] = record[col]
    navigator.clipboard.writeText(JSON.stringify(obj, null, 2))
    setCopiedField('__all__')
    setTimeout(() => setCopiedField(null), 1500)
  }

  if (!record) return null

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="w-full sm:max-w-lg p-0 flex flex-col"
        aria-describedby="record-detail-desc"
      >
        {/* Header */}
        <SheetHeader className="px-4 pt-4 pb-3 border-b border-border space-y-2">
          <div className="flex items-center justify-between pr-8">
            <SheetTitle className="text-sm font-semibold">
              Record #{rowIndex.toLocaleString()} of {totalRows.toLocaleString()}
            </SheetTitle>
            <div className="flex items-center gap-1">
              <Button
                variant="outline" size="sm"
                className="h-7 w-7 p-0"
                disabled={rowIndex <= 1}
                onClick={() => onNavigate(-1)}
                aria-label="Previous record"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
              </Button>
              <Button
                variant="outline" size="sm"
                className="h-7 w-7 p-0"
                disabled={rowIndex >= totalRows}
                onClick={() => onNavigate(1)}
                aria-label="Next record"
              >
                <ChevronRight className="w-3.5 h-3.5" />
              </Button>
            </div>
          </div>
          <SheetDescription id="record-detail-desc" className="sr-only">
            Transposed view of a single data record
          </SheetDescription>

          {/* Search + Copy All */}
          <div className="flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input
                placeholder="Search fields..."
                value={fieldSearch}
                onChange={e => setFieldSearch(e.target.value)}
                className="h-8 pl-8 text-xs"
              />
            </div>
            <Button
              variant="outline" size="sm"
              className="h-8 gap-1.5 text-xs flex-shrink-0"
              onClick={copyAllAsJson}
            >
              <ClipboardList className="w-3.5 h-3.5" />
              {copiedField === '__all__' ? 'Copied!' : 'JSON'}
            </Button>
          </div>
        </SheetHeader>

        {/* Field list */}
        <ScrollArea className="flex-1 min-h-0">
          <div className="divide-y divide-border">
            {filteredColumns.map(col => {
              const val = record[col]
              const valStr = formatValue(val)
              const isEmptyVal = isEmpty(val)
              return (
                <div
                  key={col}
                  className="group flex items-start gap-3 px-4 py-2.5 hover:bg-muted/30 transition-colors"
                >
                  {/* Field name */}
                  <div className="w-[40%] flex-shrink-0 pt-0.5">
                    <span className="text-xs font-medium text-muted-foreground break-words leading-relaxed">
                      {humanizeFieldName(col)}
                    </span>
                  </div>
                  {/* Value */}
                  <div className="flex-1 min-w-0">
                    {isEmptyVal ? (
                      <span className="text-xs text-muted-foreground/50 italic">(empty)</span>
                    ) : (
                      <span className="text-xs text-foreground break-words whitespace-pre-wrap leading-relaxed">
                        {valStr}
                      </span>
                    )}
                  </div>
                  {/* Copy button */}
                  {!isEmptyVal && (
                    <Button
                      variant="ghost" size="sm"
                      className="h-6 w-6 p-0 opacity-0 group-hover:opacity-100 flex-shrink-0 transition-opacity"
                      onClick={() => copyValue(col)}
                      aria-label={`Copy ${humanizeFieldName(col)}`}
                    >
                      <Copy className="w-3 h-3" />
                    </Button>
                  )}
                  {copiedField === col && (
                    <span className="text-[10px] text-green-500 flex-shrink-0">Copied</span>
                  )}
                </div>
              )
            })}
          </div>
        </ScrollArea>

        {/* Footer summary */}
        <div className="px-4 py-2.5 border-t border-border flex items-center gap-2">
          <Badge variant="outline" className="text-[10px] font-mono">
            {columns.length} fields
          </Badge>
          {emptyCount > 0 && (
            <Badge variant="secondary" className="text-[10px] font-mono">
              {emptyCount} empty
            </Badge>
          )}
          {fieldSearch && (
            <span className="text-[10px] text-muted-foreground ml-auto">
              Showing {filteredColumns.length} of {columns.length}
            </span>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}
