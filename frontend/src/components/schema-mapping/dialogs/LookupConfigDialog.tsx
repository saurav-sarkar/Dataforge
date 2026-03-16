// Lookup Config Dialog — Configure reference table lookup
import { useState, useMemo } from 'react'
import { BookOpen, Search } from 'lucide-react'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useReferenceTables, useReferenceTableColumns } from '@/hooks/useReferenceTables'

interface LookupConfigDialogProps {
  open: boolean
  onClose: () => void
  projectId: string
  sourceColumns: { name: string; type?: string }[]
  currentConfig?: {
    reference_table_id?: string
    source_key_field?: string
    reference_key_column?: string
    reference_value_column?: string
    fallback_value?: string
  }
  onSave: (config: {
    reference_table_id: string
    source_key_field: string
    reference_key_column: string
    reference_value_column: string
    fallback_value?: string
  }) => void
}

export default function LookupConfigDialog({
  open, onClose, projectId, sourceColumns, currentConfig, onSave,
}: LookupConfigDialogProps) {
  const [refTableId, setRefTableId] = useState(currentConfig?.reference_table_id ?? '')
  const [sourceKey, setSourceKey] = useState(currentConfig?.source_key_field ?? '')
  const [refKey, setRefKey] = useState(currentConfig?.reference_key_column ?? '')
  const [refValue, setRefValue] = useState(currentConfig?.reference_value_column ?? '')
  const [fallback, setFallback] = useState(currentConfig?.fallback_value ?? '')

  const { data: refTables, isLoading: loadingTables } = useReferenceTables(projectId)
  const { data: refColumns, isLoading: loadingCols } = useReferenceTableColumns(refTableId || null)

  const handleRefTableChange = (id: string) => { setRefTableId(id); setRefKey(''); setRefValue('') }

  const tableName = useMemo(() => {
    if (!refTables || !refTableId) return null
    const t = refTables.find(r => r.id === refTableId)
    return t?.display_name || t?.table_name || null
  }, [refTables, refTableId])

  const isValid = refTableId && sourceKey && refKey && refValue

  const preview = useMemo(() => {
    if (!isValid) return null
    return {
      desc: `Match "${sourceKey}" against "${tableName}.${refKey}", return "${refValue}"`,
      fallbackText: fallback ? `Fallback: "${fallback}"` : 'No fallback (NULL on miss)',
    }
  }, [isValid, sourceKey, tableName, refKey, refValue, fallback])

  const handleSave = () => {
    if (!isValid) return
    onSave({
      reference_table_id: refTableId,
      source_key_field: sourceKey,
      reference_key_column: refKey,
      reference_value_column: refValue,
      fallback_value: fallback || undefined,
    })
    onClose()
  }

  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <BookOpen className="h-5 w-5" />
            Configure Lookup
          </DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          {/* Reference table */}
          <div>
            <Label className="mb-1.5 block">Reference Table</Label>
            <Select value={refTableId} onValueChange={handleRefTableChange}>
              <SelectTrigger className="h-8 text-sm">
                <SelectValue placeholder={loadingTables ? 'Loading...' : 'Select reference table'} />
              </SelectTrigger>
              <SelectContent>
                {(refTables ?? []).map(t => (
                  <SelectItem key={t.id} value={t.id}>
                    {t.display_name || t.table_name}
                    {t.row_count != null && <span className="ml-1 text-muted-foreground">({t.row_count} rows)</span>}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {/* Source key field */}
          <div>
            <Label className="mb-1.5 block">Source Key Field</Label>
            <Select value={sourceKey} onValueChange={setSourceKey}>
              <SelectTrigger className="h-8 text-sm">
                <SelectValue placeholder="Select source column" />
              </SelectTrigger>
              <SelectContent>
                {sourceColumns.map(c => (
                  <SelectItem key={c.name} value={c.name}>
                    {c.name}{c.type && <span className="ml-1 text-muted-foreground text-xs">({c.type})</span>}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {/* Reference key column */}
          <div>
            <Label className="mb-1.5 block">Reference Key Column (match against)</Label>
            <Select value={refKey} onValueChange={setRefKey} disabled={!refTableId || loadingCols}>
              <SelectTrigger className="h-8 text-sm">
                <SelectValue placeholder={loadingCols ? 'Loading columns...' : 'Select key column'} />
              </SelectTrigger>
              <SelectContent>
                {(refColumns ?? []).map(c => (
                  <SelectItem key={c.name} value={c.name}>
                    {c.name}{c.type && <span className="ml-1 text-muted-foreground text-xs">({c.type})</span>}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {/* Reference value column */}
          <div>
            <Label className="mb-1.5 block">Reference Value Column (return value)</Label>
            <Select value={refValue} onValueChange={setRefValue} disabled={!refTableId || loadingCols}>
              <SelectTrigger className="h-8 text-sm">
                <SelectValue placeholder={loadingCols ? 'Loading columns...' : 'Select value column'} />
              </SelectTrigger>
              <SelectContent>
                {(refColumns ?? []).map(c => (
                  <SelectItem key={c.name} value={c.name}>
                    {c.name}{c.type && <span className="ml-1 text-muted-foreground text-xs">({c.type})</span>}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {/* Fallback */}
          <div>
            <Label className="mb-1.5 block">Fallback Value (when no match)</Label>
            <Input className="h-8 text-sm" value={fallback} onChange={e => setFallback(e.target.value)} placeholder="Leave empty for NULL" />
          </div>
          {/* Preview */}
          {preview && (
            <div className="rounded-md border bg-muted/30 px-3 py-2 space-y-1">
              <div className="flex items-center gap-1.5 text-sm font-medium">
                <Search className="h-3.5 w-3.5" />Lookup Preview
              </div>
              <p className="text-sm text-muted-foreground">{preview.desc}</p>
              <p className="text-xs text-muted-foreground">{preview.fallbackText}</p>
            </div>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid}>Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
