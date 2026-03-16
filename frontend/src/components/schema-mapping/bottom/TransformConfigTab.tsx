// ===============================================================
// TransformConfigTab -- Inline editor for the selected field mapping
// ===============================================================

import { useMemo } from 'react'
import type { FieldMappingBulkItem, ColumnDef } from '@/lib/schema-mapping-types'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'

const MAPPING_TYPES = [
  { value: 'direct',      label: 'Direct',      color: 'bg-emerald-500' },
  { value: 'concatenate', label: 'Concatenate',  color: 'bg-purple-500' },
  { value: 'lookup',      label: 'Lookup',       color: 'bg-blue-500' },
  { value: 'transform',   label: 'Transform',    color: 'bg-amber-500' },
  { value: 'constant',    label: 'Constant',     color: 'bg-gray-500' },
  { value: 'unmapped',    label: 'Unmapped',     color: 'bg-red-500' },
] as const

interface TransformConfigTabProps {
  selectedFieldId: string | null
  localFields: FieldMappingBulkItem[] | null
  sourceColumns: ColumnDef[]
  onUpdateField: (index: number, changes: Partial<FieldMappingBulkItem>) => void
  onOpenDialog: (type: 'concatenate' | 'lookup' | 'replace', fieldIndex: number) => void
}

export default function TransformConfigTab({
  selectedFieldId,
  localFields,
  sourceColumns,
  onUpdateField,
  onOpenDialog,
}: TransformConfigTabProps) {
  const { field, fieldIndex } = useMemo(() => {
    if (!selectedFieldId || !localFields) return { field: null, fieldIndex: -1 }
    const idx = localFields.findIndex(f => f.target_field_name === selectedFieldId)
    return { field: idx >= 0 ? localFields[idx] : null, fieldIndex: idx }
  }, [selectedFieldId, localFields])

  if (!field) {
    return (
      <div className="flex items-center justify-center h-full text-muted-foreground text-sm">
        Select a target field to configure its mapping.
      </div>
    )
  }

  const mappingType = field.mapping_type || 'unmapped'
  const matchedType = MAPPING_TYPES.find(t => t.value === mappingType)

  return (
    <div className="flex flex-col gap-4 p-4 overflow-y-auto h-full">
      {/* Header */}
      <div className="flex items-center gap-3">
        <h3 className="font-semibold text-sm truncate">{field.target_field_name}</h3>
        <Badge variant="outline" className="text-[10px] shrink-0">
          {field.target_field_type}
        </Badge>
        {field.is_required && (
          <Badge variant="destructive" className="text-[10px] shrink-0">REQUIRED</Badge>
        )}
        {matchedType && (
          <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <span className={`h-2 w-2 rounded-full ${matchedType.color}`} />
            {matchedType.label}
          </span>
        )}
      </div>

      {/* Config grid */}
      <div className="grid grid-cols-2 gap-4">
        {/* Mapping Type */}
        <div className="space-y-1.5">
          <Label className="text-xs">Mapping Type</Label>
          <Select
            value={mappingType}
            onValueChange={(val) =>
              onUpdateField(fieldIndex, {
                mapping_type: val,
                // Clear irrelevant fields on type change
                ...(val === 'unmapped' ? { source_field_name: null, constant_value: null } : {}),
                ...(val === 'constant' ? { source_field_name: null } : {}),
                ...(val === 'direct' ? { constant_value: null, transformation_rule: null } : {}),
              })
            }
          >
            <SelectTrigger className="h-8 text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {MAPPING_TYPES.map(mt => (
                <SelectItem key={mt.value} value={mt.value} className="text-xs">
                  <span className="flex items-center gap-2">
                    <span className={`h-2 w-2 rounded-full ${mt.color}`} />
                    {mt.label}
                  </span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Source Field — for direct mapping */}
        {(mappingType === 'direct' || mappingType === 'transform') && (
          <div className="space-y-1.5">
            <Label className="text-xs">Source Field</Label>
            <Select
              value={field.source_field_name ?? ''}
              onValueChange={(val) =>
                onUpdateField(fieldIndex, { source_field_name: val || null })
              }
            >
              <SelectTrigger className="h-8 text-xs">
                <SelectValue placeholder="Select source..." />
              </SelectTrigger>
              <SelectContent>
                {sourceColumns.map(col => (
                  <SelectItem key={col.name} value={col.name} className="text-xs font-mono">
                    {col.name}
                    {col.data_type && (
                      <span className="text-muted-foreground ml-1">({col.data_type})</span>
                    )}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}

        {/* Constant Value — for constant mapping */}
        {mappingType === 'constant' && (
          <div className="space-y-1.5">
            <Label className="text-xs">Constant Value</Label>
            <Input
              className="h-8 text-xs"
              value={field.constant_value ?? ''}
              placeholder="Enter constant value..."
              onChange={(e) =>
                onUpdateField(fieldIndex, { constant_value: e.target.value || null })
              }
            />
          </div>
        )}

        {/* Default Value — available for all types except unmapped */}
        {mappingType !== 'unmapped' && (
          <div className="space-y-1.5">
            <Label className="text-xs">Default Value</Label>
            <Input
              className="h-8 text-xs"
              value={field.default_value ?? ''}
              placeholder="Fallback when source is empty..."
              onChange={(e) =>
                onUpdateField(fieldIndex, { default_value: e.target.value || null })
              }
            />
          </div>
        )}

        {/* Transformation Rule JSON — for transform type */}
        {mappingType === 'transform' && (
          <div className="col-span-2 space-y-1.5">
            <Label className="text-xs">Transformation Rule (JSON)</Label>
            <textarea
              className="w-full h-20 rounded-md border bg-background px-3 py-2 text-xs font-mono resize-y focus:outline-none focus:ring-1 focus:ring-ring"
              value={
                field.transformation_rule
                  ? JSON.stringify(field.transformation_rule, null, 2)
                  : ''
              }
              placeholder='{"type": "uppercase"}'
              onChange={(e) => {
                try {
                  const parsed = e.target.value.trim()
                    ? JSON.parse(e.target.value)
                    : null
                  onUpdateField(fieldIndex, { transformation_rule: parsed })
                } catch {
                  // Don't update on invalid JSON — user is still typing
                }
              }}
            />
          </div>
        )}
      </div>

      {/* Complex type dialog buttons */}
      {(mappingType === 'concatenate' || mappingType === 'lookup') && (
        <div className="flex items-center gap-2 pt-1">
          {mappingType === 'concatenate' && (
            <Button
              variant="outline"
              size="sm"
              className="text-xs h-7"
              onClick={() => onOpenDialog('concatenate', fieldIndex)}
            >
              Configure Concatenation...
            </Button>
          )}
          {mappingType === 'lookup' && (
            <Button
              variant="outline"
              size="sm"
              className="text-xs h-7"
              onClick={() => onOpenDialog('lookup', fieldIndex)}
            >
              Configure Lookup...
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            className="text-xs h-7"
            onClick={() => onOpenDialog('replace', fieldIndex)}
          >
            Find & Replace...
          </Button>
        </div>
      )}

      {/* Summary line */}
      <div className="mt-auto pt-2 border-t text-[11px] text-muted-foreground">
        {field.source_field_name && (
          <span>Source: <span className="font-mono">{field.source_field_name}</span></span>
        )}
        {field.constant_value && (
          <span>Constant: <span className="font-mono">"{field.constant_value}"</span></span>
        )}
        {!field.source_field_name && !field.constant_value && mappingType === 'unmapped' && (
          <span>No mapping configured. Drag a source field or select a mapping type above.</span>
        )}
      </div>
    </div>
  )
}
