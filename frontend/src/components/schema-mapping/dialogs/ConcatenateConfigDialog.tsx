// Concatenate Config Dialog — Configure field concatenation
import { useState, useMemo } from 'react'
import { GripVertical, Plus, X, ArrowUp, ArrowDown } from 'lucide-react'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

interface ConcatenateConfigDialogProps {
  open: boolean
  onClose: () => void
  sourceColumns: { name: string; type?: string }[]
  currentFields?: string[]
  currentSeparator?: string
  onSave: (config: { fields: string[]; separator: string; prefix?: string; suffix?: string }) => void
}

const SEP_OPTIONS = [
  { label: 'Space', value: ' ' },
  { label: 'Comma', value: ',' },
  { label: 'Dash', value: '-' },
  { label: 'Pipe', value: '|' },
  { label: 'Custom', value: '__custom__' },
]

export default function ConcatenateConfigDialog({
  open, onClose, sourceColumns, currentFields, currentSeparator, onSave,
}: ConcatenateConfigDialogProps) {
  const [fields, setFields] = useState<string[]>(currentFields ?? [])
  const [sepChoice, setSepChoice] = useState(() => {
    if (!currentSeparator) return ' '
    return SEP_OPTIONS.find(o => o.value === currentSeparator) ? currentSeparator : '__custom__'
  })
  const [customSep, setCustomSep] = useState(
    currentSeparator && !SEP_OPTIONS.some(o => o.value === currentSeparator) ? currentSeparator : ''
  )
  const [prefix, setPrefix] = useState('')
  const [suffix, setSuffix] = useState('')
  const separator = sepChoice === '__custom__' ? customSep : sepChoice
  const available = useMemo(() => sourceColumns.filter(c => !fields.includes(c.name)), [sourceColumns, fields])

  const addField = (name: string) => { if (name && !fields.includes(name)) setFields(p => [...p, name]) }
  const removeField = (i: number) => setFields(p => p.filter((_, j) => j !== i))
  const moveField = (i: number, dir: -1 | 1) => {
    const t = i + dir
    if (t < 0 || t >= fields.length) return
    setFields(p => { const n = [...p]; [n[i], n[t]] = [n[t], n[i]]; return n })
  }

  const preview = useMemo(() => {
    if (!fields.length) return '(no fields selected)'
    return `${prefix}${fields.map(f => `<${f}>`).join(separator)}${suffix}`
  }, [fields, separator, prefix, suffix])

  const handleSave = () => {
    if (!fields.length) return
    onSave({ fields, separator, prefix: prefix || undefined, suffix: suffix || undefined })
    onClose()
  }

  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Configure Concatenation</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          {/* Field list */}
          <div>
            <Label className="mb-1.5 block">Fields (reorder with arrows)</Label>
            <div className="space-y-1 rounded-md border p-2 min-h-[60px]">
              {!fields.length && (
                <p className="text-xs text-muted-foreground py-2 text-center">No fields added yet</p>
              )}
              {fields.map((f, i) => (
                <div key={f} className="flex items-center gap-1 rounded bg-muted/50 px-2 py-1 text-sm">
                  <GripVertical className="h-3.5 w-3.5 text-muted-foreground shrink-0" />
                  <Badge variant="secondary" className="text-xs font-normal">{i + 1}</Badge>
                  <span className="flex-1 truncate">{f}</span>
                  <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => moveField(i, -1)} disabled={i === 0}>
                    <ArrowUp className="h-3 w-3" />
                  </Button>
                  <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => moveField(i, 1)} disabled={i === fields.length - 1}>
                    <ArrowDown className="h-3 w-3" />
                  </Button>
                  <Button variant="ghost" size="icon" className="h-6 w-6 text-destructive" onClick={() => removeField(i)}>
                    <X className="h-3 w-3" />
                  </Button>
                </div>
              ))}
            </div>
            {available.length > 0 && (
              <div className="mt-2">
                <Select onValueChange={addField}>
                  <SelectTrigger className="h-8 text-sm">
                    <div className="flex items-center gap-1 text-muted-foreground">
                      <Plus className="h-3.5 w-3.5" />
                      <SelectValue placeholder="Add field..." />
                    </div>
                  </SelectTrigger>
                  <SelectContent>
                    {available.map(c => <SelectItem key={c.name} value={c.name}>{c.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            )}
          </div>
          {/* Separator */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="mb-1.5 block">Separator</Label>
              <Select value={sepChoice} onValueChange={setSepChoice}>
                <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {SEP_OPTIONS.map(o => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            {sepChoice === '__custom__' && (
              <div>
                <Label className="mb-1.5 block">Custom separator</Label>
                <Input className="h-8 text-sm" value={customSep} onChange={e => setCustomSep(e.target.value)} placeholder="e.g. ::" />
              </div>
            )}
          </div>
          {/* Prefix / Suffix */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="mb-1.5 block">Prefix (optional)</Label>
              <Input className="h-8 text-sm" value={prefix} onChange={e => setPrefix(e.target.value)} placeholder='e.g. "' />
            </div>
            <div>
              <Label className="mb-1.5 block">Suffix (optional)</Label>
              <Input className="h-8 text-sm" value={suffix} onChange={e => setSuffix(e.target.value)} placeholder='e.g. "' />
            </div>
          </div>
          {/* Preview */}
          <div>
            <Label className="mb-1.5 block">Preview</Label>
            <div className="rounded-md border bg-muted/30 px-3 py-2 text-sm font-mono break-all">{preview}</div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!fields.length}>Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
