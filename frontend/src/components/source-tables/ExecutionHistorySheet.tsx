// ============================================================================
// DataForge AI — Execution History Dialog (Full Screen)
//
// Full-screen dialog listing all past execution runs for a source table.
// Serves as the audit trail for rule enforcement: who ran what, when, results.
// Expandable rows show per-rule execution breakdown.
// ============================================================================

import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '../ui/dialog'
import {
  Loader2, RefreshCw, Eye, Clock, ChevronDown, ChevronRight,
  CheckCircle2, XCircle, Pencil, ShieldCheck, User, Timer,
  AlertTriangle,
} from 'lucide-react'
import { useState } from 'react'
import {
  useRuleExecutionRuns, useRetryRun, useRuleRunDetail,
} from '../../hooks/useSourceTableRules'
import type { ExecutionRun, RunExecution } from '../../lib/source-table-rules-api'

interface ExecutionHistorySheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  sourceTableId: string | null
  onSelectRun: (runId: string) => void
}

const STATUS_STYLES: Record<string, { badge: string; dot: string; label: string }> = {
  COMPLETED: { badge: 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20', dot: 'bg-emerald-500', label: 'Completed' },
  RUNNING:   { badge: 'bg-blue-500/10 text-blue-600 border-blue-500/20', dot: 'bg-blue-500 animate-pulse', label: 'Running' },
  FAILED:    { badge: 'bg-red-500/10 text-red-600 border-red-500/20', dot: 'bg-red-500', label: 'Failed' },
  PARTIAL:   { badge: 'bg-amber-500/10 text-amber-600 border-amber-500/20', dot: 'bg-amber-500', label: 'Partial' },
}

function formatDuration(ms: number | null | undefined): string {
  if (!ms) return '\u2014'
  if (ms < 1000) return `${ms}ms`
  const secs = Math.round(ms / 1000)
  if (secs < 60) return `${secs}s`
  return `${Math.floor(secs / 60)}m ${secs % 60}s`
}

function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return '\u2014'
  const d = new Date(iso)
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
    + ' ' + d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function formatShortTime(iso: string | null | undefined): string {
  if (!iso) return '\u2014'
  return new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
}

export default function ExecutionHistorySheet({
  open,
  onOpenChange,
  sourceTableId,
  onSelectRun,
}: ExecutionHistorySheetProps) {
  const { data, isLoading } = useRuleExecutionRuns(open ? sourceTableId : null)
  const retryMut = useRetryRun()
  const [expandedRunId, setExpandedRunId] = useState<string | null>(null)

  const runs = data?.runs ?? []

  // Summary stats
  const totalRuns = runs.length
  const completedRuns = runs.filter(r => r.status === 'COMPLETED').length
  const failedRuns = runs.filter(r => r.status === 'FAILED' || r.status === 'PARTIAL').length

  function handleRetry(runId: string) {
    retryMut.mutate(runId)
  }

  function handleViewResults(runId: string) {
    onSelectRun(runId)
    onOpenChange(false)
  }

  function toggleExpand(runId: string) {
    setExpandedRunId(prev => prev === runId ? null : runId)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[92vw] w-[92vw] h-[88vh] flex flex-col p-0 gap-0">
        {/* Fixed Header */}
        <DialogHeader className="px-6 pt-5 pb-4 border-b border-border shrink-0">
          <DialogTitle className="flex items-center gap-2.5 text-base">
            <Clock className="w-5 h-5 text-primary" />
            Rule Execution Audit Log
          </DialogTitle>
          <p className="text-xs text-muted-foreground mt-1">
            Complete history of all rule executions for this source table.
            Every qualification and transformation run is recorded for audit purposes.
          </p>
        </DialogHeader>

        {/* Summary Stats Bar */}
        {totalRuns > 0 && (
          <div className="px-6 py-3 border-b border-border bg-muted/20 flex items-center gap-6 text-sm shrink-0">
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <ShieldCheck className="w-4 h-4" />
              <strong className="text-foreground">{totalRuns}</strong> total runs
            </span>
            <span className="flex items-center gap-1.5 text-emerald-600">
              <CheckCircle2 className="w-3.5 h-3.5" />
              {completedRuns} completed
            </span>
            {failedRuns > 0 && (
              <span className="flex items-center gap-1.5 text-red-500">
                <XCircle className="w-3.5 h-3.5" />
                {failedRuns} failed
              </span>
            )}
          </div>
        )}

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto">
          {isLoading ? (
            <div className="flex items-center justify-center py-24">
              <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
            </div>
          ) : runs.length === 0 ? (
            <div className="text-center py-24 text-muted-foreground">
              <Clock className="w-10 h-10 mx-auto mb-3 opacity-40" />
              <p className="text-sm font-medium">No execution runs yet</p>
              <p className="text-xs mt-1">Run rules from the execution panel to see history here.</p>
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead className="sticky top-0 z-10">
                <tr className="bg-muted/60 border-b border-border text-xs">
                  <th className="w-[32px] px-2 py-2.5" />
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Status</th>
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Run ID</th>
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Executed By</th>
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Scope</th>
                  <th className="text-right px-3 py-2.5 font-medium text-muted-foreground">Rules</th>
                  <th className="text-right px-3 py-2.5 font-medium text-muted-foreground">Rows</th>
                  <th className="text-right px-3 py-2.5 font-medium text-muted-foreground">Duration</th>
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Started</th>
                  <th className="text-left px-3 py-2.5 font-medium text-muted-foreground">Completed</th>
                  <th className="text-right px-3 py-2.5 font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => {
                  const style = STATUS_STYLES[run.status] ?? STATUS_STYLES.FAILED
                  const isExpanded = expandedRunId === run.id
                  const scope = run.rule_codes && run.rule_codes.length > 0
                    ? run.rule_codes.length === 1
                      ? run.rule_codes[0]
                      : `${run.rule_codes.length} rules`
                    : 'All Rules'

                  return (
                    <RunRow
                      key={run.id}
                      run={run}
                      style={style}
                      scope={scope}
                      isExpanded={isExpanded}
                      onToggle={() => toggleExpand(run.id)}
                      onViewResults={() => handleViewResults(run.id)}
                      onRetry={() => handleRetry(run.id)}
                      retrying={retryMut.isPending}
                    />
                  )
                })}
              </tbody>
            </table>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}

// ─── Run Row (main + expandable detail) ──────────────────────────────────────

function RunRow({
  run,
  style,
  scope,
  isExpanded,
  onToggle,
  onViewResults,
  onRetry,
  retrying,
}: {
  run: ExecutionRun
  style: { badge: string; dot: string; label: string }
  scope: string
  isExpanded: boolean
  onToggle: () => void
  onViewResults: () => void
  onRetry: () => void
  retrying: boolean
}) {
  return (
    <>
      <tr
        className={`border-b border-border/40 transition-colors cursor-pointer ${
          isExpanded ? 'bg-primary/5' : 'hover:bg-muted/20'
        }`}
        onClick={onToggle}
      >
        {/* Expand chevron */}
        <td className="px-2 py-3 text-center">
          {isExpanded
            ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground inline" />
            : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground inline" />
          }
        </td>

        {/* Status */}
        <td className="px-3 py-3">
          <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium border ${style.badge}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${style.dot}`} />
            {style.label}
          </span>
        </td>

        {/* Run ID */}
        <td className="px-3 py-3 font-mono text-xs text-muted-foreground">
          {run.id.slice(0, 8)}
          {run.retry_count > 0 && (
            <span className="ml-1 text-[10px] text-amber-500" title={`${run.retry_count} retries`}>
              R{run.retry_count}
            </span>
          )}
        </td>

        {/* Executed By */}
        <td className="px-3 py-3">
          <span className="flex items-center gap-1 text-xs text-foreground">
            <User className="w-3 h-3 text-muted-foreground" />
            {run.executed_by ?? 'system'}
          </span>
        </td>

        {/* Scope */}
        <td className="px-3 py-3">
          <span className={`text-xs px-1.5 py-0.5 rounded font-medium ${
            scope === 'All Rules'
              ? 'bg-primary/10 text-primary'
              : 'bg-muted text-muted-foreground font-mono'
          }`}>
            {scope}
          </span>
        </td>

        {/* Rules */}
        <td className="px-3 py-3 text-right font-mono text-xs">
          {run.total_rules}
        </td>

        {/* Rows */}
        <td className="px-3 py-3 text-right font-mono text-xs">
          {run.total_rows?.toLocaleString() ?? '\u2014'}
        </td>

        {/* Duration */}
        <td className="px-3 py-3 text-right">
          <span className="flex items-center justify-end gap-1 text-xs text-muted-foreground">
            <Timer className="w-3 h-3" />
            {formatDuration(run.duration_ms)}
          </span>
        </td>

        {/* Started */}
        <td className="px-3 py-3 text-xs text-muted-foreground">
          {formatTimestamp(run.started_at ?? run.created_at)}
        </td>

        {/* Completed */}
        <td className="px-3 py-3 text-xs text-muted-foreground">
          {run.completed_at ? formatShortTime(run.completed_at) : '\u2014'}
        </td>

        {/* Actions */}
        <td className="px-3 py-3 text-right" onClick={e => e.stopPropagation()}>
          <div className="flex items-center justify-end gap-1">
            {run.status === 'COMPLETED' && (
              <button
                onClick={onViewResults}
                className="flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-primary hover:bg-primary/10 transition-colors"
              >
                <Eye className="w-3 h-3" /> View Results
              </button>
            )}
            {(run.status === 'FAILED' || run.status === 'PARTIAL') && (
              <button
                onClick={onRetry}
                disabled={retrying}
                className="flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-amber-500 hover:bg-amber-500/10 disabled:opacity-50 transition-colors"
              >
                {retrying
                  ? <Loader2 className="w-3 h-3 animate-spin" />
                  : <RefreshCw className="w-3 h-3" />
                }
                Retry
              </button>
            )}
          </div>
        </td>
      </tr>

      {/* Expanded Detail Row */}
      {isExpanded && (
        <tr className="border-b border-border/40">
          <td colSpan={11} className="p-0">
            <RunDetailPanel run={run} />
          </td>
        </tr>
      )}

      {/* Error message row */}
      {run.error_message && !isExpanded && (
        <tr className="border-b border-border/40 bg-red-500/3">
          <td />
          <td colSpan={10} className="px-3 py-1.5">
            <span className="flex items-center gap-1.5 text-xs text-red-400">
              <AlertTriangle className="w-3 h-3 shrink-0" />
              <span className="truncate">{run.error_message}</span>
            </span>
          </td>
        </tr>
      )}
    </>
  )
}

// ─── Run Detail Panel (per-rule breakdown, fetched on expand) ────────────────

function RunDetailPanel({ run }: { run: ExecutionRun }) {
  const { data, isLoading } = useRuleRunDetail(run.id)

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-6 bg-muted/10">
        <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
        <span className="ml-2 text-xs text-muted-foreground">Loading execution details...</span>
      </div>
    )
  }

  const executions = data?.executions ?? []
  if (executions.length === 0) {
    return (
      <div className="text-center py-6 text-xs text-muted-foreground bg-muted/10">
        No per-rule execution records found.
      </div>
    )
  }

  // Compute totals
  const totalPassed = executions.reduce((s, e) => s + e.records_passed, 0)
  const totalFailed = executions.reduce((s, e) => s + e.records_failed, 0)
  const totalModified = executions.reduce((s, e) => s + e.records_modified, 0)

  return (
    <div className="bg-muted/10 border-t border-border/30">
      {/* Run summary bar */}
      <div className="px-6 py-2.5 flex items-center gap-6 text-xs border-b border-border/30 bg-muted/20">
        <span className="text-muted-foreground">
          Entity: <strong className="text-foreground">{run.entity_type}</strong>
        </span>
        <span className="text-muted-foreground">
          Groups: <strong className="text-foreground">{run.groups_completed}/{run.total_groups}</strong>
        </span>
        <span className="flex items-center gap-1 text-emerald-600">
          <CheckCircle2 className="w-3 h-3" /> {totalPassed.toLocaleString()} passed
        </span>
        {totalFailed > 0 && (
          <span className="flex items-center gap-1 text-red-500">
            <XCircle className="w-3 h-3" /> {totalFailed.toLocaleString()} failed
          </span>
        )}
        {totalModified > 0 && (
          <span className="flex items-center gap-1 text-blue-500">
            <Pencil className="w-3 h-3" /> {totalModified.toLocaleString()} modified
          </span>
        )}
        {run.error_message && (
          <span className="flex items-center gap-1 text-red-400 ml-auto">
            <AlertTriangle className="w-3 h-3" />
            <span className="truncate max-w-[300px]">{run.error_message}</span>
          </span>
        )}
      </div>

      {/* Per-rule table */}
      <div className="px-4 py-2">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-[11px] text-muted-foreground">
              <th className="text-left px-2 py-1.5 font-medium">Rule Code</th>
              <th className="text-left px-2 py-1.5 font-medium">Rule Name</th>
              <th className="text-left px-2 py-1.5 font-medium">Group</th>
              <th className="text-left px-2 py-1.5 font-medium">Status</th>
              <th className="text-right px-2 py-1.5 font-medium">Processed</th>
              <th className="text-right px-2 py-1.5 font-medium">Passed</th>
              <th className="text-right px-2 py-1.5 font-medium">Failed</th>
              <th className="text-right px-2 py-1.5 font-medium">Modified</th>
              <th className="text-right px-2 py-1.5 font-medium">Duration</th>
            </tr>
          </thead>
          <tbody>
            {executions.map((exec) => (
              <ExecutionRow key={exec.id} exec={exec} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ─── Per-Rule Execution Row ──────────────────────────────────────────────────

function ExecutionRow({ exec }: { exec: RunExecution }) {
  const isCompleted = exec.execution_status === 'COMPLETED'
  const isFailed = exec.execution_status === 'FAILED'
  const hasFailed = exec.records_failed > 0

  return (
    <tr className={`border-t border-border/20 ${isFailed ? 'bg-red-500/5' : 'hover:bg-muted/20'}`}>
      <td className="px-2 py-2 font-mono text-primary font-medium">
        {exec.rule_code ?? '\u2014'}
      </td>
      <td className="px-2 py-2 text-foreground">
        {exec.rule_name ?? '\u2014'}
      </td>
      <td className="px-2 py-2 text-muted-foreground">
        {exec.group_code ?? '\u2014'}
      </td>
      <td className="px-2 py-2">
        <span className={`inline-flex px-1.5 py-0.5 rounded text-[10px] font-medium ${
          isCompleted ? 'bg-emerald-500/10 text-emerald-600'
            : isFailed ? 'bg-red-500/10 text-red-500'
            : 'bg-muted text-muted-foreground'
        }`}>
          {exec.execution_status ?? 'UNKNOWN'}
        </span>
      </td>
      <td className="px-2 py-2 text-right font-mono text-muted-foreground">
        {exec.records_processed.toLocaleString()}
      </td>
      <td className="px-2 py-2 text-right font-mono text-emerald-600">
        {exec.records_passed.toLocaleString()}
      </td>
      <td className={`px-2 py-2 text-right font-mono ${hasFailed ? 'text-red-500 font-medium' : 'text-muted-foreground'}`}>
        {exec.records_failed.toLocaleString()}
      </td>
      <td className={`px-2 py-2 text-right font-mono ${exec.records_modified > 0 ? 'text-blue-500' : 'text-muted-foreground'}`}>
        {exec.records_modified.toLocaleString()}
      </td>
      <td className="px-2 py-2 text-right text-muted-foreground">
        {formatDuration(exec.execution_duration_ms)}
      </td>
    </tr>
  )
}
