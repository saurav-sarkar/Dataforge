// ============================================================================
// DFMiner — Bind Variable Dialog
// Prompts user for :param values before executing a parameterized query.
// Values are remembered per connection in localStorage.
// ============================================================================

import { useState, useEffect, useCallback } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Play } from 'lucide-react'

type ParamType = 'string' | 'number' | 'date'

interface ParamEntry {
  value: string
  type: ParamType
}

interface BindVariableDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  paramNames: string[]
  connectionId: string
  onSubmit: (values: Record<string, ParamEntry>) => void
}

function getStorageKey(connectionId: string) {
  return `dfminer-bind-vars-${connectionId}`
}

function loadSavedValues(connectionId: string): Record<string, ParamEntry> {
  try {
    const raw = localStorage.getItem(getStorageKey(connectionId))
    return raw ? JSON.parse(raw) : {}
  } catch {
    return {}
  }
}

function saveValues(connectionId: string, values: Record<string, ParamEntry>) {
  try {
    localStorage.setItem(getStorageKey(connectionId), JSON.stringify(values))
  } catch {
    // localStorage quota exceeded — ignore
  }
}

export default function BindVariableDialog({
  open, onOpenChange, paramNames, connectionId, onSubmit,
}: BindVariableDialogProps) {
  const [values, setValues] = useState<Record<string, ParamEntry>>({})

  // Initialize with saved values when dialog opens
  useEffect(() => {
    if (open && paramNames.length > 0) {
      const saved = loadSavedValues(connectionId)
      const initial: Record<string, ParamEntry> = {}
      for (const name of paramNames) {
        initial[name] = saved[name] ?? { value: '', type: 'string' }
      }
      setValues(initial)
    }
  }, [open, paramNames, connectionId])

  const updateParam = useCallback((name: string, field: 'value' | 'type', val: string) => {
    setValues(prev => ({
      ...prev,
      [name]: { ...prev[name], [field]: val },
    }))
  }, [])

  const handleSubmit = () => {
    saveValues(connectionId, values)
    onSubmit(values)
  }

  const allFilled = paramNames.every(n => values[n]?.value.trim() !== '')

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle className="text-sm">Bind Variables</DialogTitle>
          <p className="text-xs text-muted-foreground">
            Enter values for the bind parameters in your query.
          </p>
        </DialogHeader>

        <div className="space-y-3 max-h-[400px] overflow-y-auto py-2">
          {paramNames.map(name => (
            <div key={name} className="grid grid-cols-[1fr_100px] gap-2 items-end">
              <div>
                <Label className="text-xs font-mono text-muted-foreground">:{name}</Label>
                <Input
                  className="h-8 text-xs font-mono mt-1"
                  placeholder={values[name]?.type === 'date' ? 'YYYY-MM-DD' : `Value for :${name}`}
                  value={values[name]?.value ?? ''}
                  onChange={e => updateParam(name, 'value', e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && allFilled) handleSubmit() }}
                  autoFocus={name === paramNames[0]}
                />
              </div>
              <div>
                <Label className="text-[10px] text-muted-foreground">Type</Label>
                <Select value={values[name]?.type ?? 'string'} onValueChange={v => updateParam(name, 'type', v)}>
                  <SelectTrigger className="h-8 text-xs mt-1">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="string">String</SelectItem>
                    <SelectItem value="number">Number</SelectItem>
                    <SelectItem value="date">Date</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          ))}
        </div>

        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button size="sm" className="gap-1.5" onClick={handleSubmit} disabled={!allFilled}>
            <Play className="w-3 h-3" />
            Execute
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
