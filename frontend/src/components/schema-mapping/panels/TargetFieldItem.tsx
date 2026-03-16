// ═══════════════════════════════════════════════════════════
// TargetFieldItem — Drop-target field with mapping indicator
// ═══════════════════════════════════════════════════════════

import { useCallback } from 'react'
import {
  ArrowRight, Combine, BookOpen, Type, Minus, Pencil, Trash2,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import type { DragFieldRef, MappingType, FieldMappingBulkItem } from '@/lib/schema-mapping-types'
import { Badge } from '@/components/ui/badge'
import {
  ContextMenu, ContextMenuContent, ContextMenuItem,
  ContextMenuTrigger, ContextMenuSeparator,
} from '@/components/ui/context-menu'

interface TargetFieldItemProps {
  field: FieldMappingBulkItem
  fieldIndex: number
  description?: string
  isRequiredOverride?: boolean
  isSelected: boolean
  isHovered: boolean
  isDragOver: boolean
  onSelect: (fieldId: string) => void
  onHover: (fieldId: string | null) => void
  onDrop: (target: FieldMappingBulkItem, targetIndex: number, source: DragFieldRef) => void
  onClickMap: (targetIndex: number) => void
  onEdit: (fieldIndex: number) => void
  onClear: (fieldIndex: number) => void
  onChangeType: (fieldIndex: number, type: MappingType) => void
}

const MAPPING_TYPE_ICONS: Record<string, React.ReactNode> = {
  direct: <ArrowRight className="h-3 w-3 text-emerald-500" />,
  concatenate: <Combine className="h-3 w-3 text-purple-500" />,
  lookup: <BookOpen className="h-3 w-3 text-blue-500" />,
  transform: <Pencil className="h-3 w-3 text-amber-500" />,
  constant: <Type className="h-3 w-3 text-gray-500" />,
  default: <Type className="h-3 w-3 text-gray-400" />,
  unmapped: <Minus className="h-3 w-3 text-red-400" />,
}

const STATUS_DOT: Record<string, string> = {
  mapped: 'bg-emerald-500',
  'ai-suggested': 'bg-yellow-400',
  'required-unmapped': 'bg-red-500',
  'optional-unmapped': 'bg-gray-300',
}

function getStatusKey(field: FieldMappingBulkItem, isRequired: boolean): string {
  if (field.mapping_type !== 'unmapped' && field.source_field_name) return 'mapped'
  if (field.mapping_type === 'constant' && field.constant_value) return 'mapped'
  if (isRequired) return 'required-unmapped'
  return 'optional-unmapped'
}

export default function TargetFieldItem({
  field, fieldIndex, description, isRequiredOverride, isSelected, isHovered, isDragOver,
  onSelect, onHover, onDrop, onClickMap, onEdit, onClear, onChangeType,
}: TargetFieldItemProps) {
  const fieldId = `target::${field.target_field_name}`
  const isRequired = isRequiredOverride ?? field.is_required
  const statusKey = getStatusKey(field, isRequired)
  const isMapped = statusKey === 'mapped'

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.dataTransfer.dropEffect = 'link'
  }, [])

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      try {
        const data = JSON.parse(e.dataTransfer.getData('application/json')) as DragFieldRef
        onDrop(field, fieldIndex, data)
      } catch { /* ignore invalid drops */ }
    },
    [field, fieldIndex, onDrop]
  )

  return (
    <ContextMenu>
      <ContextMenuTrigger>
        <div
          data-field-id={fieldId}
          data-field-side="right"
          onDragOver={handleDragOver}
          onDrop={handleDrop}
          onClick={() => {
            onSelect(field.target_field_name)
            onClickMap(fieldIndex)
          }}
          onMouseEnter={() => onHover(fieldId)}
          onMouseLeave={() => onHover(null)}
          className={cn(
            'group flex items-center gap-2 px-2 py-1.5 rounded-md text-sm cursor-pointer select-none',
            'transition-colors duration-100',
            'hover:bg-accent/70',
            isSelected && 'bg-blue-100 dark:bg-blue-900/40 ring-1 ring-blue-400',
            isHovered && !isSelected && 'bg-accent',
            isDragOver && 'bg-blue-50 dark:bg-blue-900/20 ring-2 ring-blue-400 ring-dashed',
          )}
        >
          {/* Status dot */}
          <span className={cn('h-2 w-2 rounded-full shrink-0', STATUS_DOT[statusKey])} />

          {/* Field name + description */}
          <div className="flex-1 min-w-0">
            <span className="truncate font-mono text-xs block">{field.target_field_name}</span>
            {description && (
              <span className="truncate text-[10px] text-muted-foreground block">{description}</span>
            )}
          </div>

          {/* Required badge */}
          {isRequired && (
            <Badge variant="destructive" className="text-[9px] px-1 py-0 h-4 shrink-0">
              REQ
            </Badge>
          )}

          {/* Mapping type icon + source field */}
          {isMapped && (
            <div className="flex items-center gap-1 text-[11px] text-muted-foreground shrink-0 max-w-[120px]">
              {MAPPING_TYPE_ICONS[field.mapping_type] || MAPPING_TYPE_ICONS['direct']}
              <span className="truncate font-mono">
                {field.source_field_name || field.constant_value || field.mapping_type}
              </span>
            </div>
          )}

          {/* Mapping type badge */}
          {isMapped && field.mapping_type !== 'direct' && (
            <Badge variant="outline" className="text-[9px] px-1 py-0 h-4 shrink-0">
              {field.mapping_type}
            </Badge>
          )}
        </div>
      </ContextMenuTrigger>

      <ContextMenuContent>
        <ContextMenuItem onClick={() => onEdit(fieldIndex)}>
          <Pencil className="h-3.5 w-3.5 mr-2" />
          Edit Mapping
        </ContextMenuItem>
        <ContextMenuSeparator />
        <ContextMenuItem onClick={() => onChangeType(fieldIndex, 'direct')}>
          <ArrowRight className="h-3.5 w-3.5 mr-2 text-emerald-500" />
          Direct Mapping
        </ContextMenuItem>
        <ContextMenuItem onClick={() => onChangeType(fieldIndex, 'concatenate')}>
          <Combine className="h-3.5 w-3.5 mr-2 text-purple-500" />
          Concatenate
        </ContextMenuItem>
        <ContextMenuItem onClick={() => onChangeType(fieldIndex, 'lookup')}>
          <BookOpen className="h-3.5 w-3.5 mr-2 text-blue-500" />
          Lookup
        </ContextMenuItem>
        <ContextMenuItem onClick={() => onChangeType(fieldIndex, 'constant')}>
          <Type className="h-3.5 w-3.5 mr-2 text-gray-500" />
          Constant Value
        </ContextMenuItem>
        <ContextMenuSeparator />
        <ContextMenuItem
          onClick={() => onClear(fieldIndex)}
          className="text-destructive"
          disabled={!isMapped}
        >
          <Trash2 className="h-3.5 w-3.5 mr-2" />
          Clear Mapping
        </ContextMenuItem>
      </ContextMenuContent>
    </ContextMenu>
  )
}
