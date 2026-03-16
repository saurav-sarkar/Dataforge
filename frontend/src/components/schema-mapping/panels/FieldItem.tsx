// ═══════════════════════════════════════════════════════════
// FieldItem — Draggable/clickable source or reference field chip
// ═══════════════════════════════════════════════════════════

import { useCallback } from 'react'
import { GripVertical } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { DragFieldRef } from '@/lib/schema-mapping-types'

interface FieldItemProps {
  tableId: string
  tableName: string
  fieldName: string
  fieldType?: string
  tableType: 'source' | 'reference'
  isSelected?: boolean
  isHovered?: boolean
  isMappedElsewhere?: boolean
  onClick: (source: DragFieldRef, ctrlKey: boolean) => void
  onHover: (fieldId: string | null) => void
  onDragStart: (source: DragFieldRef) => void
  onDragEnd: () => void
}

export default function FieldItem({
  tableId, tableName, fieldName, fieldType, tableType,
  isSelected, isHovered, isMappedElsewhere,
  onClick, onHover, onDragStart, onDragEnd,
}: FieldItemProps) {
  const fieldId = `${tableId}::${fieldName}`

  const handleDragStart = useCallback(
    (e: React.DragEvent) => {
      const ref: DragFieldRef = { tableId, tableName, fieldName, fieldType, tableType }
      e.dataTransfer.setData('application/json', JSON.stringify(ref))
      e.dataTransfer.effectAllowed = 'link'
      onDragStart(ref)
    },
    [tableId, tableName, fieldName, fieldType, tableType, onDragStart]
  )

  const handleClick = useCallback(
    (e: React.MouseEvent) => {
      onClick({ tableId, tableName, fieldName, fieldType, tableType }, e.ctrlKey || e.metaKey)
    },
    [tableId, tableName, fieldName, fieldType, tableType, onClick]
  )

  return (
    <div
      data-field-id={fieldId}
      data-field-side="left"
      draggable
      onDragStart={handleDragStart}
      onDragEnd={onDragEnd}
      onClick={handleClick}
      onMouseEnter={() => onHover(fieldId)}
      onMouseLeave={() => onHover(null)}
      className={cn(
        'group flex items-center gap-1.5 px-2 py-1 rounded-md text-sm cursor-pointer select-none',
        'transition-colors duration-100',
        'hover:bg-accent/70',
        isSelected && 'bg-blue-100 dark:bg-blue-900/40 ring-1 ring-blue-400',
        isHovered && !isSelected && 'bg-accent',
        isMappedElsewhere && 'opacity-50',
      )}
    >
      <GripVertical className="h-3 w-3 text-muted-foreground/40 group-hover:text-muted-foreground shrink-0" />
      <span className="truncate font-mono text-xs">{fieldName}</span>
      {fieldType && (
        <span className="ml-auto text-[10px] text-muted-foreground/60 font-mono shrink-0 uppercase">
          {fieldType}
        </span>
      )}
    </div>
  )
}
