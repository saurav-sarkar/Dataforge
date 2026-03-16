// ============================================================================
// DataForge AI — Rule Field Mapping Dialog
//
// Lets users explicitly select which source table columns each rule targets.
// Shows thesaurus suggestions but requires user confirmation.
// ============================================================================

import { useState, useEffect, useMemo } from 'react'
import { X, Loader2, CheckCircle2, AlertTriangle, Info } from 'lucide-react'
import {
  useRequiredFields,
  useFieldSuggestions,
  useSourceColumns,
  useUpsertFieldSelection,
} from '../../hooks/useRuleFieldSelections'
import type { RuleFieldSelection } from '../../lib/rule-field-selection-api'

interface RuleFieldMappingDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  ruleId: string
  ruleCode: string
  ruleName: string
  projectId: string
  sourceTableId: string
  existingSelection?: RuleFieldSelection | null
}

export default function RuleFieldMappingDialog({
  open,
  onOpenChange,
  ruleId,
  ruleCode,
  ruleName,
  projectId,
  sourceTableId,
  existingSelection,
}: RuleFieldMappingDialogProps) {
  const { data: requiredFields, isLoading: loadingFields } = useRequiredFields(open ? ruleId : null)
  const { data: suggestions, isLoading: loadingSuggestions } = useFieldSuggestions(
    open ? ruleId : null,
    open ? sourceTableId : null,
  )
  const { data: sourceColumns } = useSourceColumns(open ? sourceTableId : null)
  const upsertMut = useUpsertFieldSelection()

  // Field mappings state: { field_key: selected_column }
  const [mappings, setMappings] = useState<Record<string, string | string[]>>({})
  // Multi-select state for apply_to_fields
  const [multiMappings, setMultiMappings] = useState<Record<string, string[]>>({})

  const columnNames = useMemo(
    () => sourceColumns?.map(c => c.name) ?? [],
    [sourceColumns],
  )

  // Initialize mappings from existing selection or suggestions
  useEffect(() => {
    if (!requiredFields?.required_fields) return

    const initial: Record<string, string | string[]> = {}
    const initialMulti: Record<string, string[]> = {}

    for (const field of requiredFields.required_fields) {
      // Check existing selection first
      const existing = existingSelection?.field_mappings?.[field.field_key]
      if (existing) {
        if (field.is_multi && Array.isArray(existing)) {
          initialMulti[field.field_key] = existing
        } else {
          initial[field.field_key] = String(existing)
        }
        continue
      }

      // Fall back to suggestions
      const suggestion = suggestions?.suggestions?.find(s => s.field_key === field.field_key)
      if (suggestion?.suggested_column) {
        if (field.is_multi) {
          initialMulti[field.field_key] = suggestion.all_candidates
        } else {
          initial[field.field_key] = suggestion.suggested_column
        }
      }
    }

    setMappings(initial)
    setMultiMappings(initialMulti)
  }, [requiredFields, suggestions, existingSelection])

  const handleSave = () => {
    // Build field_mappings from both single and multi mappings
    const fieldMappings: Record<string, unknown> = {}
    for (const [key, val] of Object.entries(mappings)) {
      if (val) fieldMappings[key] = val
    }
    for (const [key, val] of Object.entries(multiMappings)) {
      if (val.length > 0) fieldMappings[key] = val
    }

    upsertMut.mutate(
      {
        project_id: projectId,
        rule_id: ruleId,
        source_table_id: sourceTableId,
        field_mappings: fieldMappings,
        is_confirmed: true,
      },
      {
        onSuccess: () => onOpenChange(false),
      },
    )
  }

  const handleMultiToggle = (fieldKey: string, col: string) => {
    setMultiMappings(prev => {
      const current = prev[fieldKey] ?? []
      const next = current.includes(col)
        ? current.filter(c => c !== col)
        : [...current, col]
      return { ...prev, [fieldKey]: next }
    })
  }

  if (!open) return null

  const isLoading = loadingFields || loadingSuggestions
  const fields = requiredFields?.required_fields ?? []
  const hasFields = fields.length > 0

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card border border-border rounded-lg shadow-xl w-full max-w-lg max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-3 border-b border-border">
          <div>
            <h3 className="text-sm font-semibold text-foreground">Configure Fields</h3>
            <p className="text-xs text-muted-foreground mt-0.5">
              <span className="font-mono text-primary">{ruleCode}</span> — {ruleName}
            </p>
          </div>
          <button
            onClick={() => onOpenChange(false)}
            className="p-1 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
            </div>
          ) : !hasFields ? (
            <div className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
              <Info className="w-4 h-4 shrink-0" />
              <span>This rule does not reference any configurable fields.</span>
            </div>
          ) : (
            <>
              <p className="text-xs text-muted-foreground">
                Select which source table columns this rule should read from and write to.
                Suggestions are based on the column alias thesaurus.
              </p>

              {fields.map(field => {
                const suggestion = suggestions?.suggestions?.find(s => s.field_key === field.field_key)
                const isSuggested = suggestion?.confidence === 'high' || suggestion?.confidence === 'medium'

                return (
                  <div key={field.field_key} className="space-y-1.5">
                    <label className="flex items-center gap-2 text-xs font-medium text-foreground">
                      {field.field_label}
                      {field.current_value && (
                        <span className="text-[10px] text-muted-foreground font-normal">
                          (default: {Array.isArray(field.current_value) ? field.current_value.join(', ') : field.current_value})
                        </span>
                      )}
                    </label>

                    {field.is_multi ? (
                      /* Multi-select for apply_to_fields */
                      <div className="border border-border rounded-md p-2 max-h-32 overflow-y-auto space-y-1">
                        {columnNames.length === 0 ? (
                          <span className="text-xs text-muted-foreground">No columns found</span>
                        ) : (
                          columnNames.map(col => {
                            const selected = (multiMappings[field.field_key] ?? []).includes(col)
                            const suggested = suggestion?.all_candidates?.includes(col)
                            return (
                              <label key={col} className="flex items-center gap-2 text-xs cursor-pointer hover:bg-muted/30 px-1 py-0.5 rounded">
                                <input
                                  type="checkbox"
                                  checked={selected}
                                  onChange={() => handleMultiToggle(field.field_key, col)}
                                  className="rounded border-border"
                                />
                                <span className={selected ? 'text-foreground font-medium' : 'text-muted-foreground'}>
                                  {col}
                                </span>
                                {suggested && (
                                  <span className="text-[10px] px-1 py-0.5 rounded bg-amber-500/10 text-amber-600">
                                    suggested
                                  </span>
                                )}
                              </label>
                            )
                          })
                        )}
                      </div>
                    ) : (
                      /* Single select dropdown */
                      <div className="relative">
                        <select
                          value={String(mappings[field.field_key] ?? '')}
                          onChange={e => setMappings(prev => ({ ...prev, [field.field_key]: e.target.value }))}
                          className="w-full px-3 py-2 rounded-md border border-border bg-background text-sm text-foreground appearance-none cursor-pointer focus:outline-none focus:ring-1 focus:ring-primary"
                        >
                          <option value="">Select column...</option>
                          {columnNames.map(col => (
                            <option key={col} value={col}>{col}</option>
                          ))}
                        </select>
                        {isSuggested && mappings[field.field_key] === suggestion?.suggested_column && (
                          <span className="absolute right-8 top-1/2 -translate-y-1/2 text-[10px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-600">
                            suggested
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                )
              })}

              {/* Info about suggestions */}
              {suggestions?.suggestions?.some(s => s.confidence !== 'low') && (
                <div className="flex items-start gap-2 text-[11px] text-muted-foreground bg-muted/20 rounded-md px-3 py-2">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>
                    Suggestions are based on the column alias thesaurus.
                    Review and adjust before confirming.
                  </span>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-5 py-3 border-t border-border">
          {existingSelection?.is_confirmed && (
            <span className="flex items-center gap-1 text-xs text-emerald-500">
              <CheckCircle2 className="w-3.5 h-3.5" />
              Confirmed
            </span>
          )}
          {!existingSelection?.is_confirmed && hasFields && (
            <span className="flex items-center gap-1 text-xs text-amber-500">
              <AlertTriangle className="w-3.5 h-3.5" />
              Not yet confirmed
            </span>
          )}
          {!hasFields && <div />}

          <div className="flex items-center gap-2">
            <button
              onClick={() => onOpenChange(false)}
              className="px-3 py-1.5 rounded-md text-xs font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
            >
              Cancel
            </button>
            {hasFields && (
              <button
                onClick={handleSave}
                disabled={upsertMut.isPending}
                className="flex items-center gap-1.5 px-4 py-1.5 rounded-md text-xs font-medium bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
              >
                {upsertMut.isPending && <Loader2 className="w-3 h-3 animate-spin" />}
                Save & Confirm
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
