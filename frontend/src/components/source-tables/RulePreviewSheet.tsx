// ============================================================================
// DataForge AI — Rule Preview Dialog (Full Page)
//
// Full-screen dialog showing before/after values from a Preview (QUALIFICATION)
// run. User reviews changes, then clicks "Apply Changes" to commit via
// TRANSFORMATION mode.
// ============================================================================

import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '../ui/dialog'
import {
  Loader2, CheckCircle2, XCircle, ArrowRight, Pencil, Eye,
} from 'lucide-react'
import { useMemo } from 'react'
import { useExecutionDetails } from '../../hooks/useSourceTableRules'
import type { ExecutionDetailRecord } from '../../lib/source-table-rules-api'

interface RulePreviewSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  executionId: string | null
  ruleCode: string | null
  ruleName: string | null
  canApply: boolean
  isApplying: boolean
  onApply: () => void
}

export default function RulePreviewSheet({
  open,
  onOpenChange,
  executionId,
  ruleCode,
  ruleName,
  canApply,
  isApplying,
  onApply,
}: RulePreviewSheetProps) {
  const { data, isLoading } = useExecutionDetails(open ? executionId : null)

  const details = data?.details ?? []

  // Separate into modifications (value changed) and failures (no change but failed)
  const { modifications, failures } = useMemo(() => {
    const mods: ExecutionDetailRecord[] = []
    const fails: ExecutionDetailRecord[] = []
    for (const d of details) {
      if (d.value_before !== d.value_after && d.value_after != null) {
        mods.push(d)
      } else if (!d.passed) {
        fails.push(d)
      }
    }
    return { modifications: mods, failures: fails }
  }, [details])

  const totalChanges = modifications.length
  const totalFailures = failures.length

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[90vw] w-[90vw] h-[85vh] flex flex-col p-0 gap-0">
        {/* Fixed Header */}
        <DialogHeader className="px-6 pt-5 pb-4 border-b border-border shrink-0">
          <DialogTitle className="flex items-center gap-2 text-base">
            <Eye className="w-5 h-5 text-blue-500" />
            Preview Results
            {ruleCode && (
              <span className="font-mono text-sm text-primary bg-primary/10 px-2 py-0.5 rounded">
                {ruleCode}
              </span>
            )}
            {ruleName && (
              <span className="text-sm font-normal text-muted-foreground">{ruleName}</span>
            )}
          </DialogTitle>
        </DialogHeader>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6">
          {isLoading ? (
            <div className="flex items-center justify-center py-24">
              <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
            </div>
          ) : details.length === 0 ? (
            <div className="text-center py-24 text-muted-foreground">
              <CheckCircle2 className="w-10 h-10 mx-auto mb-3 text-emerald-500 opacity-60" />
              <p className="text-sm font-medium">All records passed</p>
              <p className="text-xs mt-1">No changes or issues detected by this rule.</p>
            </div>
          ) : (
            <>
              {/* Summary Bar */}
              <div className="flex items-center gap-4 px-4 py-3 rounded-lg bg-muted/30 border border-border text-sm">
                {totalChanges > 0 && (
                  <span className="flex items-center gap-1.5 text-blue-500 font-medium">
                    <Pencil className="w-3.5 h-3.5" />
                    {totalChanges} proposed {totalChanges === 1 ? 'change' : 'changes'}
                  </span>
                )}
                {totalFailures > 0 && (
                  <span className="flex items-center gap-1.5 text-red-500 font-medium">
                    <XCircle className="w-3.5 h-3.5" />
                    {totalFailures} {totalFailures === 1 ? 'issue' : 'issues'} detected
                  </span>
                )}
                <span className="text-muted-foreground text-xs ml-auto">
                  {data?.total ?? details.length} total records
                </span>
              </div>

              {/* Proposed Changes Section */}
              {totalChanges > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-foreground mb-2 flex items-center gap-2">
                    <Pencil className="w-4 h-4 text-blue-500" />
                    Proposed Changes
                  </h3>
                  <p className="text-xs text-muted-foreground mb-3">
                    These values will be updated when you click &ldquo;Apply Changes&rdquo;.
                  </p>
                  <div className="rounded-lg border border-border overflow-hidden">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="bg-muted/40 border-b border-border">
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground w-[70px]">Row</th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground w-[140px]">Column</th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground">Current Value</th>
                          <th className="text-center px-1 py-2 w-[32px]"></th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground">Proposed Value</th>
                        </tr>
                      </thead>
                      <tbody>
                        {modifications.slice(0, 200).map((d, i) => (
                          <tr key={d.id ?? i} className="border-b border-border/30 hover:bg-muted/10">
                            <td className="px-3 py-2.5 font-mono text-muted-foreground align-top">
                              {formatRowId(d.record_id)}
                            </td>
                            <td className="px-3 py-2.5 font-mono text-primary/80 align-top">
                              {formatColumnName(d.field_name)}
                            </td>
                            <td className="px-3 py-2.5 align-top">
                              <span className="inline-block bg-red-500/5 text-red-600 px-2 py-1 rounded border border-red-500/10 break-all whitespace-pre-wrap">
                                {safeString(d.value_before)}
                              </span>
                            </td>
                            <td className="px-1 py-2.5 text-center align-top">
                              <ArrowRight className="w-3.5 h-3.5 text-muted-foreground inline mt-1" />
                            </td>
                            <td className="px-3 py-2.5 align-top">
                              <span className="inline-block bg-emerald-500/5 text-emerald-600 px-2 py-1 rounded border border-emerald-500/10 break-all whitespace-pre-wrap">
                                {safeString(d.value_after)}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {totalChanges > 200 && (
                      <div className="px-3 py-2 bg-muted/20 text-[11px] text-muted-foreground text-center">
                        Showing 200 of {totalChanges} changes
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Failures Section (no value change, just flagged) */}
              {totalFailures > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-foreground mb-2 flex items-center gap-2">
                    <XCircle className="w-4 h-4 text-red-500" />
                    Issues Detected
                  </h3>
                  <p className="text-xs text-muted-foreground mb-3">
                    These records failed validation but have no automatic fix.
                  </p>
                  <div className="rounded-lg border border-border overflow-hidden">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="bg-muted/40 border-b border-border">
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground w-[70px]">Row</th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground w-[140px]">Column</th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground">Value</th>
                          <th className="text-left px-3 py-2 font-medium text-muted-foreground">Issue</th>
                        </tr>
                      </thead>
                      <tbody>
                        {failures.slice(0, 100).map((d, i) => (
                          <tr key={d.id ?? i} className="border-b border-border/30 hover:bg-muted/10">
                            <td className="px-3 py-2.5 font-mono text-muted-foreground align-top">
                              {formatRowId(d.record_id)}
                            </td>
                            <td className="px-3 py-2.5 font-mono text-primary/80 align-top">
                              {formatColumnName(d.field_name)}
                            </td>
                            <td className="px-3 py-2.5 break-all whitespace-pre-wrap align-top">
                              {safeString(d.value_before)}
                            </td>
                            <td className="px-3 py-2.5 text-red-500 break-all whitespace-pre-wrap align-top">
                              {safeString(d.validation_message) || 'Failed validation'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {totalFailures > 100 && (
                      <div className="px-3 py-2 bg-muted/20 text-[11px] text-muted-foreground text-center">
                        Showing 100 of {totalFailures} issues
                      </div>
                    )}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Fixed Footer — Apply Changes */}
        {canApply && totalChanges > 0 && (
          <div className="px-6 py-4 border-t border-border shrink-0 bg-background flex items-center gap-4">
            <button
              onClick={onApply}
              disabled={isApplying}
              className="flex items-center justify-center gap-2 px-6 py-2.5 rounded-lg text-sm font-medium bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
            >
              {isApplying ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Applying changes...
                </>
              ) : (
                <>
                  <Pencil className="w-4 h-4" />
                  Apply {totalChanges} {totalChanges === 1 ? 'Change' : 'Changes'} to Table
                </>
              )}
            </button>
            <p className="text-[11px] text-muted-foreground">
              This will modify the transformation table permanently.
            </p>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

/** Safely convert any value to a renderable string */
function safeString(val: unknown): string {
  if (val === null || val === undefined) return '(empty)'
  return String(val)
}

/** Format row ID for display — show row number or short UUID */
function formatRowId(id: string | null): string {
  if (!id) return '—'
  // Numeric row number — show as "Row N"
  if (/^\d+$/.test(id)) return `Row ${id}`
  // UUID — truncate to 8 chars
  if (id.length > 12 && id.includes('-')) return id.slice(0, 8)
  return id
}

/** Format column name for display — title case, strip internal suffixes */
function formatColumnName(name: string | null): string {
  if (!name) return '—'
  // The backend now stores actual DB column names (e.g., address1)
  // Title-case for display: address1 → Address1, supplier_name → Supplier Name
  return name
    .replace(/_/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase())
    .trim()
}
