// ═══════════════════════════════════════════════════════════
// SourcePanel — Left panel: Source + Additional + Reference table tree
// ═══════════════════════════════════════════════════════════

import { useMemo, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { Search, Database, BookOpen, Plus, X, Layers } from 'lucide-react'
import { mappingApi, type MappingDetail } from '@/lib/mapping-api'
import { useReferenceTables } from '@/hooks/useReferenceTables'
import type { DragFieldRef, FieldMappingBulkItem, ColumnDef } from '@/lib/schema-mapping-types'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from '@/components/ui/tooltip'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import SourceTableNode from './SourceTableNode'
import ReferenceTableNode from './ReferenceTableNode'

interface SourcePanelProps {
  projectId: string
  mappingDetail: MappingDetail | null
  localFields: FieldMappingBulkItem[] | null
  clickSelectedSources: DragFieldRef[]
  hoveredFieldId: string | null
  onFieldClick: (source: DragFieldRef, ctrlKey: boolean) => void
  onFieldHover: (fieldId: string | null) => void
  onDragStart: (source: DragFieldRef) => void
  onDragEnd: () => void
}

export default function SourcePanel({
  projectId, mappingDetail, localFields,
  clickSelectedSources, hoveredFieldId,
  onFieldClick, onFieldHover, onDragStart, onDragEnd,
}: SourcePanelProps) {
  const [searchText, setSearchText] = useState('')
  const [addSourceOpen, setAddSourceOpen] = useState(false)
  const [addRefOpen, setAddRefOpen] = useState(false)
  const qc = useQueryClient()

  const mappingId = mappingDetail?.id ?? null

  // Fetch reference tables (project-level)
  const { data: refTables = [] } = useReferenceTables(projectId)

  // Fetch additional source tables for this mapping
  const { data: additionalSources = [] } = useQuery({
    queryKey: ['additional-sources', mappingId],
    queryFn: () => mappingApi.getAdditionalSources(mappingId!),
    enabled: !!mappingId,
  })

  // Fetch mapping-level reference tables
  const { data: mappingRefTables = [] } = useQuery({
    queryKey: ['mapping-ref-tables', mappingId],
    queryFn: () => mappingApi.getMappingReferenceTables(mappingId!),
    enabled: !!mappingId,
  })

  // Remove additional source mutation
  const removeSourceMutation = useMutation({
    mutationFn: (sourceTableId: string) => mappingApi.removeAdditionalSource(mappingId!, sourceTableId),
    onSuccess: () => {
      toast.success('Source table removed')
      void qc.invalidateQueries({ queryKey: ['additional-sources', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Remove mapping-level reference table mutation
  const removeRefMutation = useMutation({
    mutationFn: (refTableId: string) => mappingApi.removeMappingReferenceTable(mappingId!, refTableId),
    onSuccess: () => {
      toast.success('Reference table removed')
      void qc.invalidateQueries({ queryKey: ['mapping-ref-tables', mappingId] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  // Set of mapping-level reference table IDs (for showing remove buttons)
  const mappingRefIds = useMemo(
    () => new Set(mappingRefTables.map((t) => t.id)),
    [mappingRefTables]
  )

  // Build selected field IDs set for highlighting
  const selectedFieldIds = useMemo(() => {
    const ids = new Set<string>()
    for (const s of clickSelectedSources) {
      ids.add(`${s.tableId}::${s.fieldName}`)
    }
    return ids
  }, [clickSelectedSources])

  // Build set of source fields that are already mapped
  const mappedSourceFields = useMemo(() => {
    const mapped = new Set<string>()
    if (localFields) {
      for (const f of localFields) {
        if (f.source_field_name && f.mapping_type !== 'unmapped') {
          mapped.add(f.source_field_name)
        }
      }
    }
    return mapped
  }, [localFields])

  // Source table columns from mapping detail
  const sourceColumns = useMemo(() => {
    if (!mappingDetail?.source_columns) return []
    const cols = mappingDetail.source_columns
    if (!searchText) return cols
    const q = searchText.toLowerCase()
    return cols.filter((c) => c.name.toLowerCase().includes(q))
  }, [mappingDetail, searchText])

  // Filter additional source columns
  const filteredAdditionalSources = useMemo(() => {
    if (!searchText) return additionalSources
    const q = searchText.toLowerCase()
    return additionalSources.filter(
      (t) =>
        t.table_name?.toLowerCase().includes(q) ||
        t.display_name?.toLowerCase().includes(q)
    )
  }, [additionalSources, searchText])

  // Combine project-level + mapping-level reference tables (deduplicated)
  const allRefTables = useMemo(() => {
    const ids = new Set<string>()
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const result: any[] = []
    // Mapping-level first (higher priority)
    for (const t of mappingRefTables) {
      if (!ids.has(t.id)) {
        ids.add(t.id)
        result.push(t)
      }
    }
    // Then project-level
    for (const t of refTables) {
      const tid = (t as any).id
      if (!ids.has(tid)) {
        ids.add(tid)
        result.push(t)
      }
    }
    return result
  }, [refTables, mappingRefTables])

  // Filter reference table columns
  const filteredRefTables = useMemo(() => {
    if (!searchText) return allRefTables
    const q = searchText.toLowerCase()
    return allRefTables.filter(
      (t: any) =>
        t.table_name?.toLowerCase().includes(q) ||
        t.display_name?.toLowerCase().includes(q)
    )
  }, [allRefTables, searchText])

  return (
    <div className="flex flex-col h-full bg-card">
      {/* Header */}
      <div className="px-3 py-2 border-b bg-muted/30">
        <div className="flex items-center gap-2 mb-2">
          <Database className="h-4 w-4 text-emerald-500" />
          <span className="text-sm font-semibold">Source Fields</span>
          {mappingId && (
            <TooltipProvider delayDuration={200}>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-5 w-5 ml-auto"
                    onClick={() => setAddSourceOpen(true)}
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Add additional source table</TooltipContent>
              </Tooltip>
            </TooltipProvider>
          )}
        </div>
        <div className="relative">
          <Search className="absolute left-2 top-2 h-3.5 w-3.5 text-muted-foreground" />
          <Input
            placeholder="Filter fields..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            className="pl-8 h-7 text-xs"
          />
        </div>
      </div>

      {/* Scrollable content */}
      <ScrollArea className="flex-1">
        {/* Primary source table */}
        {mappingDetail && (
          <div>
            <div className="px-3 pt-2 pb-1">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Primary Source Table
              </span>
            </div>
            <SourceTableNode
              tableId={mappingDetail.source_table_id}
              tableName={mappingDetail.source_table_name}
              displayName={mappingDetail.source_display_name}
              columns={sourceColumns}
              selectedFieldIds={selectedFieldIds}
              hoveredFieldId={hoveredFieldId}
              mappedSourceFields={mappedSourceFields}
              onFieldClick={onFieldClick}
              onFieldHover={onFieldHover}
              onDragStart={onDragStart}
              onDragEnd={onDragEnd}
              defaultExpanded
            />
          </div>
        )}

        {/* Additional source tables */}
        {filteredAdditionalSources.length > 0 && (
          <div>
            <div className="px-3 pt-3 pb-1 flex items-center gap-1.5">
              <Layers className="h-3 w-3 text-violet-500" />
              <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Additional Sources
              </span>
            </div>
            {filteredAdditionalSources.map((t) => {
              const cols: ColumnDef[] = Array.isArray(t.column_definitions)
                ? t.column_definitions
                : []
              return (
                <div key={t.id} className="relative group">
                  <SourceTableNode
                    tableId={t.id}
                    tableName={t.table_name}
                    displayName={t.display_name}
                    rowCount={t.row_count ?? undefined}
                    columns={searchText
                      ? cols.filter((c) => c.name.toLowerCase().includes(searchText.toLowerCase()))
                      : cols
                    }
                    selectedFieldIds={selectedFieldIds}
                    hoveredFieldId={hoveredFieldId}
                    mappedSourceFields={mappedSourceFields}
                    onFieldClick={onFieldClick}
                    onFieldHover={onFieldHover}
                    onDragStart={onDragStart}
                    onDragEnd={onDragEnd}
                  />
                  <button
                    className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity
                               p-0.5 rounded hover:bg-destructive/10 text-muted-foreground hover:text-destructive"
                    onClick={() => removeSourceMutation.mutate(t.id)}
                    title="Remove additional source"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </div>
              )
            })}
          </div>
        )}

        {/* Reference tables — always show section when mapping selected */}
        {mappingDetail && (
          <div>
            <div className="px-3 pt-3 pb-1 flex items-center gap-1.5">
              <BookOpen className="h-3 w-3 text-blue-500" />
              <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Reference Tables
              </span>
              <TooltipProvider delayDuration={200}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-5 w-5 ml-auto"
                      onClick={() => setAddRefOpen(true)}
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Add reference table to mapping</TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </div>
            {filteredRefTables.length === 0 && (
              <div className="px-3 py-3 text-xs text-muted-foreground">
                No reference tables. Click + to add one.
              </div>
            )}
            {filteredRefTables.map((t: any) => (
              <div key={t.id} className="relative group">
                <ReferenceTableNode
                  tableId={t.id}
                  tableName={t.table_name}
                  displayName={t.display_name}
                  referenceType={t.reference_type}
                  columns={t.columns ?? t.column_definitions ?? []}
                  hoveredFieldId={hoveredFieldId}
                  onFieldClick={onFieldClick}
                  onFieldHover={onFieldHover}
                  onDragStart={onDragStart}
                  onDragEnd={onDragEnd}
                />
                {/* Show remove button only for mapping-level refs (not project-level) */}
                {mappingRefIds.has(t.id) && (
                  <button
                    className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity
                               p-0.5 rounded hover:bg-destructive/10 text-muted-foreground hover:text-destructive"
                    onClick={() => removeRefMutation.mutate(t.id)}
                    title="Remove reference table from mapping"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

        {!mappingDetail && (
          <div className="flex items-center justify-center h-32 text-sm text-muted-foreground">
            Select a mapping to view source fields
          </div>
        )}
      </ScrollArea>

      {/* Add Source Table Dialog */}
      {addSourceOpen && mappingId && (
        <AddSourceTableDialog
          projectId={projectId}
          mappingId={mappingId}
          primarySourceId={mappingDetail?.source_table_id ?? ''}
          existingAdditionalIds={additionalSources.map((s) => s.id)}
          open={addSourceOpen}
          onClose={() => setAddSourceOpen(false)}
        />
      )}

      {/* Add Reference Table Dialog */}
      {addRefOpen && mappingId && (
        <AddReferenceTableDialog
          projectId={projectId}
          mappingId={mappingId}
          existingRefIds={allRefTables.map((t: any) => t.id)}
          open={addRefOpen}
          onClose={() => setAddRefOpen(false)}
        />
      )}
    </div>
  )
}

// ─── Add Source Table Dialog ──────────────────────────────────

function AddSourceTableDialog({
  projectId, mappingId, primarySourceId, existingAdditionalIds, open, onClose,
}: {
  projectId: string
  mappingId: string
  primarySourceId: string
  existingAdditionalIds: string[]
  open: boolean
  onClose: () => void
}) {
  const [selectedId, setSelectedId] = useState('')
  const qc = useQueryClient()

  const { data: allSourceTables = [] } = useQuery({
    queryKey: ['source-tables', projectId],
    queryFn: () => mappingApi.listSourceTables(projectId),
    enabled: !!projectId,
  })

  // Filter out already-added tables
  const excludeIds = new Set([primarySourceId, ...existingAdditionalIds])
  const available = allSourceTables.filter((t) => !excludeIds.has(t.id))

  const addMutation = useMutation({
    mutationFn: () => mappingApi.addAdditionalSource(mappingId, selectedId),
    onSuccess: () => {
      toast.success('Source table added')
      void qc.invalidateQueries({ queryKey: ['additional-sources', mappingId] })
      onClose()
    },
    onError: (e: Error) => toast.error(e.message),
  })

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[400px]">
        <DialogHeader>
          <DialogTitle>Add Additional Source Table</DialogTitle>
        </DialogHeader>
        <div className="py-2">
          <Select value={selectedId} onValueChange={setSelectedId}>
            <SelectTrigger>
              <SelectValue placeholder="Select source table..." />
            </SelectTrigger>
            <SelectContent>
              {available.map((t) => (
                <SelectItem key={t.id} value={t.id}>
                  {t.display_name || t.table_name}
                  <span className="text-muted-foreground ml-1">({t.row_count} rows)</span>
                </SelectItem>
              ))}
              {available.length === 0 && (
                <div className="px-3 py-2 text-sm text-muted-foreground">
                  No additional source tables available
                </div>
              )}
            </SelectContent>
          </Select>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button
            onClick={() => addMutation.mutate()}
            disabled={!selectedId || addMutation.isPending}
          >
            {addMutation.isPending ? 'Adding...' : 'Add Source'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ─── Add Reference Table Dialog ───────────────────────────────

function AddReferenceTableDialog({
  projectId, mappingId, existingRefIds, open, onClose,
}: {
  projectId: string
  mappingId: string
  existingRefIds: string[]
  open: boolean
  onClose: () => void
}) {
  const [selectedId, setSelectedId] = useState('')
  const qc = useQueryClient()

  // Fetch all reference tables for this project
  const { data: allRefTables = [] } = useQuery({
    queryKey: ['reference-tables', 'list', projectId],
    queryFn: () => mappingApi.listReferenceTables(projectId),
    enabled: !!projectId,
  })

  // Filter out already-associated tables
  const excludeIds = new Set(existingRefIds)
  const available = allRefTables.filter((t: any) => !excludeIds.has(t.id))

  const addMutation = useMutation({
    mutationFn: () => mappingApi.addMappingReferenceTable(mappingId, selectedId),
    onSuccess: () => {
      toast.success('Reference table added to mapping')
      void qc.invalidateQueries({ queryKey: ['mapping-ref-tables', mappingId] })
      onClose()
    },
    onError: (e: Error) => toast.error(e.message),
  })

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[400px]">
        <DialogHeader>
          <DialogTitle>Add Reference Table</DialogTitle>
        </DialogHeader>
        <div className="py-2">
          <Select value={selectedId} onValueChange={setSelectedId}>
            <SelectTrigger>
              <SelectValue placeholder="Select reference table..." />
            </SelectTrigger>
            <SelectContent>
              {available.map((t: any) => (
                <SelectItem key={t.id} value={t.id}>
                  {t.display_name || t.table_name}
                  <span className="text-muted-foreground ml-1">({t.reference_type})</span>
                </SelectItem>
              ))}
              {available.length === 0 && (
                <div className="px-3 py-2 text-sm text-muted-foreground">
                  No additional reference tables available
                </div>
              )}
            </SelectContent>
          </Select>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button
            onClick={() => addMutation.mutate()}
            disabled={!selectedId || addMutation.isPending}
          >
            {addMutation.isPending ? 'Adding...' : 'Add Reference'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
