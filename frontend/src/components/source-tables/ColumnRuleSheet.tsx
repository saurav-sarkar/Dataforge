// ============================================================================
// DataForge AI — Column Rule Detail Sheet
// Right-side slide-out showing per-rule breakdown when clicking column header.
// ============================================================================

import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '../ui/sheet'
import {
  Loader2, CheckCircle2, XCircle, ChevronDown, ChevronUp,
} from 'lucide-react'
import { useState } from 'react'
import { useColumnRules } from '../../hooks/useSourceTableRules'
import type { ColumnRuleSummary } from '../../lib/source-table-rules-api'

interface ColumnRuleSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  runId: string | null
  fieldName: string | null
  columnSummary: ColumnRuleSummary | null
}

function getHealthColor(passRate: number) {
  if (passRate >= 95) return { bg: 'bg-emerald-500', text: 'text-emerald-500', label: 'Healthy' }
  if (passRate >= 80) return { bg: 'bg-amber-500', text: 'text-amber-500', label: 'Warning' }
  return { bg: 'bg-red-500', text: 'text-red-500', label: 'Critical' }
}

export default function ColumnRuleSheet({
  open,
  onOpenChange,
  runId,
  fieldName,
  columnSummary,
}: ColumnRuleSheetProps) {
  const { data, isLoading } = useColumnRules(
    open ? runId : null,
    open ? fieldName : null,
  )

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-[480px] sm:max-w-[480px] overflow-y-auto" aria-describedby="column-rule-desc">
        <SheetHeader className="mb-4">
          <SheetTitle className="font-mono text-base">{fieldName ?? 'Column'}</SheetTitle>
          <SheetDescription id="column-rule-desc">
            Rule execution results for this column
          </SheetDescription>
        </SheetHeader>

        {/* Summary Bar */}
        {columnSummary && (
          <ColumnSummaryBar summary={columnSummary} />
        )}

        {/* Rule Cards */}
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        ) : !data || data.rules.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground text-sm">
            No rules executed for this column.
          </div>
        ) : (
          <div className="space-y-3 mt-4">
            {data.rules.map(rule => (
              <RuleCard key={rule.execution_id} rule={rule} />
            ))}
          </div>
        )}
      </SheetContent>
    </Sheet>
  )
}

// ─── Summary Bar ────────────────────────────────────────────────────────────

function ColumnSummaryBar({ summary }: { summary: ColumnRuleSummary }) {
  const health = getHealthColor(summary.pass_rate)

  return (
    <div className="rounded-lg border border-border bg-muted/20 p-3 space-y-2">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className={`w-2.5 h-2.5 rounded-full ${health.bg}`} />
          <span className={`text-sm font-medium ${health.text}`}>{health.label}</span>
        </div>
        <span className="text-sm font-semibold">{summary.pass_rate.toFixed(1)}% pass rate</span>
      </div>
      {/* Pass rate bar */}
      <div className="w-full h-2 rounded-full bg-muted overflow-hidden">
        <div
          className={`h-full rounded-full ${health.bg} transition-all`}
          style={{ width: `${Math.min(summary.pass_rate, 100)}%` }}
        />
      </div>
      <div className="flex items-center gap-4 text-xs text-muted-foreground">
        <span>{summary.rules_applied} rules applied</span>
        <span>{summary.passed_count.toLocaleString()} passed</span>
        <span>{summary.failed_count.toLocaleString()} failed</span>
      </div>
    </div>
  )
}

// ─── Rule Card ──────────────────────────────────────────────────────────────

function RuleCard({ rule }: { rule: ColumnRuleItem }) {
  const [expanded, setExpanded] = useState(false)
  const hasFailed = rule.records_failed > 0
  const statusColor = rule.execution_status === 'COMPLETED'
    ? 'bg-emerald-500/10 text-emerald-500'
    : rule.execution_status === 'FAILED'
      ? 'bg-red-500/10 text-red-500'
      : 'bg-muted text-muted-foreground'

  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <div className="px-3 py-2.5 space-y-1">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs text-primary font-medium">{rule.rule_code}</span>
          <span className={`inline-flex px-1.5 py-0.5 rounded text-[10px] font-medium ${statusColor}`}>
            {rule.execution_status}
          </span>
          {rule.category_name && (
            <span className="text-[10px] text-muted-foreground bg-muted px-1.5 py-0.5 rounded">
              {rule.category_name}
            </span>
          )}
        </div>
        <p className="text-sm text-foreground">{rule.rule_name}</p>
        {rule.rule_description && (
          <p className="text-xs text-muted-foreground line-clamp-2">{rule.rule_description}</p>
        )}

        {/* Counts */}
        <div className="flex items-center gap-3 pt-1 text-xs">
          <span className="flex items-center gap-1 text-emerald-500">
            <CheckCircle2 className="w-3 h-3" />
            {rule.records_passed.toLocaleString()} passed
          </span>
          <span className={`flex items-center gap-1 ${hasFailed ? 'text-red-500' : 'text-muted-foreground'}`}>
            <XCircle className="w-3 h-3" />
            {rule.records_failed.toLocaleString()} failed
          </span>
          {rule.records_modified > 0 && (
            <span className="text-blue-500">{rule.records_modified} modified</span>
          )}
        </div>
      </div>

      {/* Expandable Failure Details */}
      {hasFailed && rule.failure_details.length > 0 && (
        <>
          <button
            onClick={() => setExpanded(!expanded)}
            className="w-full flex items-center gap-1 px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground border-t border-border/50 bg-muted/20 hover:bg-muted/40 transition-colors"
          >
            {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            {expanded ? 'Hide' : 'Show'} failure details ({rule.failure_details.length})
          </button>
          {expanded && (
            <div className="border-t border-border/50 max-h-60 overflow-y-auto">
              <table className="w-full text-[11px]">
                <thead>
                  <tr className="bg-muted/30">
                    <th className="text-left px-2 py-1 font-medium text-muted-foreground">Row</th>
                    <th className="text-left px-2 py-1 font-medium text-muted-foreground">Before</th>
                    <th className="text-left px-2 py-1 font-medium text-muted-foreground">After</th>
                    <th className="text-left px-2 py-1 font-medium text-muted-foreground">Message</th>
                  </tr>
                </thead>
                <tbody>
                  {rule.failure_details.map((f, i) => (
                    <tr key={i} className="border-t border-border/30">
                      <td className="px-2 py-1 font-mono">{f.record_id != null ? String(f.record_id) : '—'}</td>
                      <td className="px-2 py-1 max-w-[100px] truncate">{f.value_before != null ? String(f.value_before) : '—'}</td>
                      <td className="px-2 py-1 max-w-[100px] truncate">{f.value_after != null ? String(f.value_after) : '—'}</td>
                      <td className="px-2 py-1 text-red-400 max-w-[150px] truncate">{f.validation_message != null ? String(f.validation_message) : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  )
}

// Re-export type for use in the component
type ColumnRuleItem = NonNullable<ReturnType<typeof useColumnRules>['data']>['rules'][number]
