// ═══════════════════════════════════════════════════════════
// Replace Config Dialog — String replace / transform setup
// ═══════════════════════════════════════════════════════════

import { useState, useMemo } from 'react'
import { Replace, Search } from 'lucide-react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'

interface ReplaceConfigDialogProps {
  open: boolean
  onClose: () => void
  sourceFieldName: string
  sampleValue?: string
  currentRule?: {
    type: string
    find: string
    replace: string
    regex?: boolean
    case_sensitive?: boolean
  }
  onSave: (rule: {
    type: string
    find: string
    replace: string
    regex?: boolean
    case_sensitive?: boolean
  }) => void
}

export default function ReplaceConfigDialog({
  open, onClose, sourceFieldName, sampleValue, currentRule, onSave,
}: ReplaceConfigDialogProps) {
  const [find, setFind] = useState(currentRule?.find ?? '')
  const [replaceWith, setReplaceWith] = useState(currentRule?.replace ?? '')
  const [isRegex, setIsRegex] = useState(currentRule?.regex ?? false)
  const [caseSensitive, setCaseSensitive] = useState(currentRule?.case_sensitive ?? true)

  const preview = useMemo(() => {
    if (!sampleValue || !find) return { before: sampleValue ?? '', after: sampleValue ?? '' }

    try {
      let after: string
      if (isRegex) {
        const flags = caseSensitive ? 'g' : 'gi'
        const re = new RegExp(find, flags)
        after = sampleValue.replace(re, replaceWith)
      } else {
        if (caseSensitive) {
          after = sampleValue.split(find).join(replaceWith)
        } else {
          const re = new RegExp(find.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')
          after = sampleValue.replace(re, replaceWith)
        }
      }
      return { before: sampleValue, after }
    } catch {
      return { before: sampleValue, after: '(invalid pattern)' }
    }
  }, [sampleValue, find, replaceWith, isRegex, caseSensitive])

  const isValid = find.length > 0

  const handleSave = () => {
    if (!isValid) return
    onSave({
      type: 'replace',
      find,
      replace: replaceWith,
      regex: isRegex || undefined,
      case_sensitive: caseSensitive,
    })
    onClose()
  }

  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Replace className="h-5 w-5" />
            Configure Replace
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4">
          {/* Source field (read-only) */}
          <div>
            <Label className="mb-1.5 block">Source Field</Label>
            <div className="flex items-center gap-2 rounded-md border bg-muted/30 px-3 py-1.5">
              <Search className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="text-sm font-medium">{sourceFieldName}</span>
              {sampleValue && (
                <Badge variant="outline" className="ml-auto text-xs font-normal truncate max-w-[160px]">
                  {sampleValue}
                </Badge>
              )}
            </div>
          </div>

          {/* Find pattern */}
          <div>
            <Label className="mb-1.5 block">Find</Label>
            <Input
              className="h-8 text-sm font-mono"
              value={find}
              onChange={e => setFind(e.target.value)}
              placeholder={isRegex ? 'Regex pattern, e.g. \\d+' : 'Text to find'}
            />
          </div>

          {/* Replace with */}
          <div>
            <Label className="mb-1.5 block">Replace With</Label>
            <Input
              className="h-8 text-sm font-mono"
              value={replaceWith}
              onChange={e => setReplaceWith(e.target.value)}
              placeholder="Replacement text (empty to remove)"
            />
          </div>

          {/* Toggles */}
          <div className="flex items-center gap-6">
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <Checkbox
                checked={isRegex}
                onCheckedChange={v => setIsRegex(v === true)}
              />
              Regex
            </label>
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <Checkbox
                checked={caseSensitive}
                onCheckedChange={v => setCaseSensitive(v === true)}
              />
              Case-sensitive
            </label>
          </div>

          {/* Live preview */}
          {sampleValue && (
            <div>
              <Label className="mb-1.5 block">Preview</Label>
              <div className="rounded-md border bg-muted/30 px-3 py-2 space-y-1 text-sm font-mono">
                <div className="flex items-center gap-2">
                  <span className="text-muted-foreground text-xs w-12 shrink-0">Before</span>
                  <span className="break-all">{preview.before}</span>
                </div>
                <div className="border-t my-1" />
                <div className="flex items-center gap-2">
                  <span className="text-muted-foreground text-xs w-12 shrink-0">After</span>
                  <span className={`break-all ${preview.after !== preview.before ? 'text-green-600 dark:text-green-400' : ''}`}>
                    {preview.after}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid}>
            Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
