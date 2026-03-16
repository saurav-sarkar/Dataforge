// ═══════════════════════════════════════════════════════════
// LoadTablePanel — Right panel: Target/load table fields
// Shows mapping status, drop targets for drag-and-drop
// ═══════════════════════════════════════════════════════════

import { useMemo, useState } from 'react'
import { Search, Target } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { MappingDetail, FieldMappingBulkItem, ColumnDef } from '@/lib/mapping-api'
import type { DragFieldRef, MappingType } from '@/lib/schema-mapping-types'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import TargetFieldItem from './TargetFieldItem'

interface LoadTablePanelProps {
  mappingDetail: MappingDetail | null
  loadColumns: ColumnDef[]
  localFields: FieldMappingBulkItem[] | null
  selectedFieldId: string | null
  hoveredFieldId: string | null
  dragOverTargetIndex: number | null
  onSelectField: (fieldId: string | null) => void
  onHoverField: (fieldId: string | null) => void
  onDrop: (target: FieldMappingBulkItem, targetIndex: number, source: DragFieldRef) => void
  onClickMap: (targetIndex: number) => void
  onEditField: (fieldIndex: number) => void
  onClearField: (fieldIndex: number) => void
  onChangeFieldType: (fieldIndex: number, type: MappingType) => void
  onSetDragOverIndex: (index: number | null) => void
}

type FilterMode = 'all' | 'mapped' | 'unmapped' | 'required'

export default function LoadTablePanel({
  loadColumns, localFields,
  selectedFieldId, hoveredFieldId, dragOverTargetIndex,
  onSelectField, onHoverField,
  onDrop, onClickMap, onEditField, onClearField, onChangeFieldType,
}: LoadTablePanelProps) {
  const [searchText, setSearchText] = useState('')
  const [filterMode, setFilterMode] = useState<FilterMode>('all')

  // Build field metadata map from load table columns (description, is_required)
  const fieldMeta = useMemo(() => {
    const map: Record<string, { description?: string; is_required?: boolean }> = {}
    for (const col of loadColumns) {
      const name = (col.name || '').toLowerCase()
      map[name] = {
        description: col.description,
        is_required: col.is_required_by_api ?? col.is_required ?? (col.nullable === false),
      }
    }
    return map
  }, [loadColumns])

  // Helper: check if field is required using DB flag + load column metadata override
  const isFieldRequired = (f: FieldMappingBulkItem): boolean => {
    const meta = fieldMeta[f.target_field_name.toLowerCase()]
    if (meta?.is_required != null) return meta.is_required
    return f.is_required
  }

  // Compute stats
  const stats = useMemo(() => {
    if (!localFields) return { total: 0, mapped: 0, required: 0, unmappedRequired: 0 }
    let mapped = 0
    let required = 0
    let unmappedRequired = 0
    for (const f of localFields) {
      const isMapped = f.mapping_type !== 'unmapped' && (!!f.source_field_name || !!f.constant_value)
      if (isMapped) mapped++
      if (isFieldRequired(f)) {
        required++
        if (!isMapped) unmappedRequired++
      }
    }
    return { total: localFields.length, mapped, required, unmappedRequired }
  }, [localFields, fieldMeta])

  // Filter and search
  const visibleFields = useMemo(() => {
    if (!localFields) return []
    return localFields
      .map((f, i) => ({ field: f, index: i }))
      .filter(({ field }) => {
        // Search filter
        if (searchText) {
          const q = searchText.toLowerCase()
          if (!field.target_field_name.toLowerCase().includes(q)) return false
        }
        // Category filter
        const isMapped = field.mapping_type !== 'unmapped' && (!!field.source_field_name || !!field.constant_value)
        if (filterMode === 'mapped' && !isMapped) return false
        if (filterMode === 'unmapped' && isMapped) return false
        if (filterMode === 'required' && !isFieldRequired(field)) return false
        return true
      })
  }, [localFields, searchText, filterMode])

  const pct = stats.total > 0 ? Math.round((stats.mapped / stats.total) * 100) : 0

  return (
    <div className="flex flex-col h-full bg-card">
      {/* Header */}
      <div className="px-3 py-2 border-b bg-muted/30">
        <div className="flex items-center gap-2 mb-1.5">
          <Target className="h-4 w-4 text-blue-500" />
          <span className="text-sm font-semibold">Target Fields</span>
          <Badge variant={pct === 100 ? 'default' : 'secondary'} className="ml-auto text-xs">
            {stats.mapped}/{stats.total} ({pct}%)
          </Badge>
        </div>

        {/* Progress bar */}
        <div className="h-1.5 bg-muted rounded-full overflow-hidden mb-2">
          <div
            className={cn(
              'h-full rounded-full transition-all',
              pct === 100 ? 'bg-emerald-500' : pct > 50 ? 'bg-blue-500' : 'bg-amber-500'
            )}
            style={{ width: `${pct}%` }}
          />
        </div>

        {/* Search */}
        <div className="relative mb-1.5">
          <Search className="absolute left-2 top-2 h-3.5 w-3.5 text-muted-foreground" />
          <Input
            placeholder="Filter target fields..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            className="pl-8 h-7 text-xs"
          />
        </div>

        {/* Filter chips */}
        <div className="flex gap-1">
          {(['all', 'mapped', 'unmapped', 'required'] as FilterMode[]).map((mode) => (
            <Button
              key={mode}
              variant={filterMode === mode ? 'default' : 'ghost'}
              size="sm"
              className="h-5 text-[10px] px-2"
              onClick={() => setFilterMode(mode)}
            >
              {mode === 'all' && `All (${stats.total})`}
              {mode === 'mapped' && `Mapped (${stats.mapped})`}
              {mode === 'unmapped' && `Unmapped (${stats.total - stats.mapped})`}
              {mode === 'required' && `Required (${stats.required})`}
            </Button>
          ))}
        </div>
      </div>

      {/* Scrollable field list */}
      <ScrollArea className="flex-1">
        <div className="p-1 space-y-0.5">
          {visibleFields.map(({ field, index }) => {
            const meta = fieldMeta[field.target_field_name.toLowerCase()]
            return (
            <TargetFieldItem
              key={field.target_field_name}
              field={field}
              fieldIndex={index}
              description={meta?.description}
              isRequiredOverride={meta?.is_required}
              isSelected={selectedFieldId === field.target_field_name}
              isHovered={hoveredFieldId === `target::${field.target_field_name}`}
              isDragOver={dragOverTargetIndex === index}
              onSelect={onSelectField}
              onHover={onHoverField}
              onDrop={onDrop}
              onClickMap={onClickMap}
              onEdit={onEditField}
              onClear={onClearField}
              onChangeType={onChangeFieldType}
            />
            )
          })}

          {visibleFields.length === 0 && localFields && (
            <div className="flex items-center justify-center h-20 text-xs text-muted-foreground">
              No matching fields
            </div>
          )}

          {!localFields && (
            <div className="flex items-center justify-center h-32 text-sm text-muted-foreground">
              Select a mapping to view target fields
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Stats footer */}
      {stats.unmappedRequired > 0 && (
        <div className="px-3 py-1.5 border-t bg-red-50 dark:bg-red-900/10 text-xs text-red-600 dark:text-red-400">
          {stats.unmappedRequired} required field{stats.unmappedRequired > 1 ? 's' : ''} unmapped
        </div>
      )}
    </div>
  )
}
