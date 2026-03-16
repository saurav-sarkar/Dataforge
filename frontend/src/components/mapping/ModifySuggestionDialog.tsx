// ═══════════════════════════════════════════════════════════
// ModifySuggestionDialog — Edit suggestion fields before accepting
// ═══════════════════════════════════════════════════════════

import { useState } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Loader2 } from 'lucide-react'
import { MAPPING_TYPES } from '@/lib/mapping-constants'
import type { MappingAISuggestion, SuggestionModifyRequest } from '@/lib/ai-mapping-types'

interface ModifySuggestionDialogProps {
  suggestion: MappingAISuggestion | null
  sourceColumns: string[]
  onModify: (suggestionId: string, modifications: SuggestionModifyRequest) => void
  onClose: () => void
  isPending?: boolean
}

export default function ModifySuggestionDialog({
  suggestion,
  sourceColumns,
  onModify,
  onClose,
  isPending,
}: ModifySuggestionDialogProps) {
  const [sourceField, setSourceField] = useState(suggestion?.suggested_source_field ?? '')
  const [mappingType, setMappingType] = useState(suggestion?.mapping_type ?? 'direct')
  const [constantValue, setConstantValue] = useState(suggestion?.constant_value ?? '')
  const [transformRule, setTransformRule] = useState(
    suggestion?.transformation_rule ? JSON.stringify(suggestion.transformation_rule, null, 2) : '',
  )
  const [lookupConfig, setLookupConfig] = useState(
    suggestion?.lookup_config ? JSON.stringify(suggestion.lookup_config, null, 2) : '',
  )

  if (!suggestion) return null

  const handleSubmit = () => {
    const mods: SuggestionModifyRequest = {}
    if (sourceField !== (suggestion.suggested_source_field ?? '')) {
      mods.source_field_name = sourceField || undefined
    }
    if (mappingType !== suggestion.mapping_type) {
      mods.mapping_type = mappingType
    }
    if (constantValue !== (suggestion.constant_value ?? '')) {
      mods.constant_value = constantValue || undefined
    }
    if (transformRule) {
      try {
        mods.transformation_rule = JSON.parse(transformRule)
      } catch { /* keep existing */ }
    }
    if (lookupConfig) {
      try {
        mods.lookup_config = JSON.parse(lookupConfig)
      } catch { /* keep existing */ }
    }
    onModify(suggestion.id, mods)
  }

  return (
    <Dialog open onOpenChange={() => onClose()}>
      <DialogContent className="sm:max-w-[520px]">
        <DialogHeader>
          <DialogTitle className="text-sm">
            Modify Suggestion: {suggestion.target_field_name}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Source field dropdown */}
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Source Field</label>
            <Select value={sourceField || '__none__'} onValueChange={v => setSourceField(v === '__none__' ? '' : v)}>
              <SelectTrigger className="h-8 text-xs font-mono">
                <SelectValue placeholder="Select source field..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__none__">
                  <span className="text-muted-foreground">-- none --</span>
                </SelectItem>
                {sourceColumns.map(col => (
                  <SelectItem key={col} value={col}>{col}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Mapping type */}
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Mapping Type</label>
            <Select value={mappingType} onValueChange={setMappingType}>
              <SelectTrigger className="h-8 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {MAPPING_TYPES.map(t => (
                  <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Constant value */}
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Constant Value</label>
            <Input
              className="h-8 text-xs font-mono"
              placeholder="Enter constant value..."
              value={constantValue}
              onChange={e => setConstantValue(e.target.value)}
            />
          </div>

          {/* Transformation rule */}
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">
              Transformation Rule (JSON)
            </label>
            <Textarea
              className="text-xs font-mono min-h-[80px]"
              placeholder='{"type": "format", ...}'
              value={transformRule}
              onChange={e => setTransformRule(e.target.value)}
            />
          </div>

          {/* Lookup config */}
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">
              Lookup Config (JSON)
            </label>
            <Textarea
              className="text-xs font-mono min-h-[80px]"
              placeholder='{"reference_table": "...", ...}'
              value={lookupConfig}
              onChange={e => setLookupConfig(e.target.value)}
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            disabled={isPending}
            onClick={handleSubmit}
          >
            {isPending && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            Modify & Accept
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
