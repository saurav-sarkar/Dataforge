// ═══════════════════════════════════════════════════════════
// SourceTableNode — Expandable source table with field list
// ═══════════════════════════════════════════════════════════

import { useState } from 'react'
import { ChevronRight, Table2 } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { DragFieldRef, ColumnDef } from '@/lib/schema-mapping-types'
import { Badge } from '@/components/ui/badge'
import FieldItem from './FieldItem'

interface SourceTableNodeProps {
  tableId: string
  tableName: string
  displayName: string | null
  rowCount?: number
  columns: ColumnDef[]
  selectedFieldIds: Set<string>
  hoveredFieldId: string | null
  mappedSourceFields: Set<string>
  onFieldClick: (source: DragFieldRef, ctrlKey: boolean) => void
  onFieldHover: (fieldId: string | null) => void
  onDragStart: (source: DragFieldRef) => void
  onDragEnd: () => void
  defaultExpanded?: boolean
}

export default function SourceTableNode({
  tableId, tableName, displayName, rowCount, columns,
  selectedFieldIds, hoveredFieldId, mappedSourceFields,
  onFieldClick, onFieldHover, onDragStart, onDragEnd,
  defaultExpanded = false,
}: SourceTableNodeProps) {
  const [expanded, setExpanded] = useState(defaultExpanded)

  return (
    <div className="border-b border-border/40 last:border-0">
      <button
        onClick={() => setExpanded(!expanded)}
        className={cn(
          'w-full flex items-center gap-2 px-3 py-2 text-sm font-medium',
          'hover:bg-accent/50 transition-colors',
        )}
      >
        <ChevronRight
          className={cn('h-3.5 w-3.5 text-muted-foreground transition-transform', expanded && 'rotate-90')}
        />
        <Table2 className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
        <span className="truncate">{displayName || tableName}</span>
        <Badge variant="secondary" className="ml-auto text-[10px] px-1.5 shrink-0">
          {columns.length} cols
        </Badge>
        {rowCount != null && (
          <Badge variant="outline" className="text-[10px] px-1.5 shrink-0">
            {rowCount.toLocaleString()} rows
          </Badge>
        )}
      </button>

      {expanded && (
        <div className="pl-3 pr-1 pb-2 space-y-0.5">
          {columns.map((col) => {
            const fieldId = `${tableId}::${col.name}`
            return (
              <FieldItem
                key={col.name}
                tableId={tableId}
                tableName={tableName}
                fieldName={col.name}
                fieldType={col.data_type || col.type}
                tableType="source"
                isSelected={selectedFieldIds.has(fieldId)}
                isHovered={hoveredFieldId === fieldId}
                isMappedElsewhere={mappedSourceFields.has(col.name)}
                onClick={onFieldClick}
                onHover={onFieldHover}
                onDragStart={onDragStart}
                onDragEnd={onDragEnd}
              />
            )
          })}
        </div>
      )}
    </div>
  )
}
