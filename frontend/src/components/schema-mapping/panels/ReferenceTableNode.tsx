// ═══════════════════════════════════════════════════════════
// ReferenceTableNode — Expandable reference/crosswalk table
// ═══════════════════════════════════════════════════════════

import { useState } from 'react'
import { ChevronRight, BookOpen } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { DragFieldRef, ColumnDef } from '@/lib/schema-mapping-types'
import { Badge } from '@/components/ui/badge'
import FieldItem from './FieldItem'

interface ReferenceTableNodeProps {
  tableId: string
  tableName: string
  displayName: string | null
  referenceType?: string
  columns: ColumnDef[]
  hoveredFieldId: string | null
  onFieldClick: (source: DragFieldRef, ctrlKey: boolean) => void
  onFieldHover: (fieldId: string | null) => void
  onDragStart: (source: DragFieldRef) => void
  onDragEnd: () => void
}

export default function ReferenceTableNode({
  tableId, tableName, displayName, referenceType, columns,
  hoveredFieldId, onFieldClick, onFieldHover, onDragStart, onDragEnd,
}: ReferenceTableNodeProps) {
  const [expanded, setExpanded] = useState(false)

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
        <BookOpen className="h-3.5 w-3.5 text-blue-500 shrink-0" />
        <span className="truncate">{displayName || tableName}</span>
        {referenceType && (
          <Badge variant="outline" className="ml-auto text-[10px] px-1.5 shrink-0">
            {referenceType}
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
                tableType="reference"
                isHovered={hoveredFieldId === fieldId}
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
