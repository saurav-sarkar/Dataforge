// ============================================================================
// DFMiner — HDL Export Dialog
// Exports query results as Oracle HCM Data Loader (HDL) format (.dat)
// ============================================================================

import { useState } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Download } from 'lucide-react'

interface HDLExportDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  columns: string[]
  rows: unknown[][]
}

const HDL_ACTIONS = ['MERGE', 'UPDATE', 'DELETE'] as const

function exportHDL(
  columns: string[],
  rows: unknown[][],
  businessObject: string,
  action: string,
  includeHeader: boolean,
): string {
  const lines: string[] = []
  if (includeHeader) {
    lines.push(`METADATA|${businessObject}|${columns.join('|')}`)
  }
  for (const row of rows) {
    lines.push(`${action}|${row.map(v => v ?? '').join('|')}`)
  }
  return lines.join('\n')
}

export default function HDLExportDialog({ open, onOpenChange, columns, rows }: HDLExportDialogProps) {
  const [businessObject, setBusinessObject] = useState('')
  const [action, setAction] = useState<string>('MERGE')
  const [includeHeader, setIncludeHeader] = useState(true)

  const handleExport = () => {
    const content = exportHDL(columns, rows, businessObject.trim(), action, includeHeader)
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${businessObject.trim() || 'export'}.dat`
    a.click()
    URL.revokeObjectURL(url)
    onOpenChange(false)
  }

  // Preview first 3 data rows
  const previewLines: string[] = []
  if (includeHeader) {
    previewLines.push(`METADATA|${businessObject || '<BusinessObject>'}|${columns.join('|')}`)
  }
  const previewRows = rows.slice(0, 3)
  for (const row of previewRows) {
    previewLines.push(`${action}|${row.map(v => v ?? '').join('|')}`)
  }
  if (rows.length > 3) {
    previewLines.push(`... (${rows.length - 3} more rows)`)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[560px]">
        <DialogHeader>
          <DialogTitle className="text-sm">Export as HDL (HCM Data Loader)</DialogTitle>
          <p className="text-xs text-muted-foreground">
            Configure the Oracle HCM Data Loader export format.
          </p>
        </DialogHeader>

        <div className="space-y-3 py-2">
          <div>
            <Label className="text-xs">Business Object Name <span className="text-destructive">*</span></Label>
            <Input
              className="h-8 text-xs mt-1"
              placeholder="e.g. Worker, Position, Job"
              value={businessObject}
              onChange={e => setBusinessObject(e.target.value)}
              autoFocus
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Action</Label>
              <Select value={action} onValueChange={setAction}>
                <SelectTrigger className="h-8 text-xs mt-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {HDL_ACTIONS.map(a => (
                    <SelectItem key={a} value={a}>{a}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end">
              <label className="flex items-center gap-2 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeHeader}
                  onChange={e => setIncludeHeader(e.target.checked)}
                  className="rounded"
                />
                Include METADATA header
              </label>
            </div>
          </div>

          {/* Preview */}
          <div>
            <Label className="text-[10px] text-muted-foreground">Preview</Label>
            <pre className="mt-1 p-2 bg-muted/50 rounded text-[10px] font-mono overflow-x-auto max-h-[140px] leading-relaxed">
              {previewLines.join('\n')}
            </pre>
          </div>
        </div>

        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button
            size="sm"
            className="gap-1.5"
            onClick={handleExport}
            disabled={!businessObject.trim()}
          >
            <Download className="w-3 h-3" />
            Download .dat
          </Button>
        </DialogFooter>

        <p className="text-[10px] text-muted-foreground">
          {rows.length.toLocaleString()} rows &middot; {columns.length} columns
        </p>
      </DialogContent>
    </Dialog>
  )
}
