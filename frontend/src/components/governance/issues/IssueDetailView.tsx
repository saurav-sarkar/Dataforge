import { ArrowLeft, Pencil } from 'lucide-react'
import type { IssueResponse, IssueStatus, IssueSeverity } from '../../../lib/governance-types'
import IssueSidebar from './IssueSidebar'
import IssueComments from './IssueComments'
import StatusBadge from '../shared/StatusBadge'
import SeverityBadge from '../shared/SeverityBadge'

interface Props {
  issue: IssueResponse
  onBack: () => void
  onEdit: () => void
  onStatusChange: (status: IssueStatus) => void
  onSeverityChange: (severity: IssueSeverity) => void
  onPriorityChange: (priority: number) => void
  onAssigneeChange: (assignee: string) => void
  currentUser: string
}

export default function IssueDetailView({
  issue, onBack, onEdit,
  onStatusChange, onSeverityChange, onPriorityChange, onAssigneeChange,
  currentUser,
}: Props) {
  const ctx = issue.validation_context as Record<string, unknown> | undefined

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 border-b border-border bg-muted/10">
        <button onClick={onBack} className="p-1.5 rounded-lg hover:bg-muted/50 text-muted-foreground hover:text-foreground transition-colors">
          <ArrowLeft className="w-4 h-4" />
        </button>
        <span className="font-mono text-sm text-primary">{issue.issue_number}</span>
        <StatusBadge status={issue.status} />
        <SeverityBadge severity={issue.severity} />
        <div className="flex-1" />
        <button onClick={onEdit} className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md border border-border hover:bg-muted/50 transition-colors">
          <Pencil className="w-3 h-3" /> Edit
        </button>
      </div>

      {/* Body: Main + Sidebar */}
      <div className="flex flex-1 min-h-0">
        {/* Main content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {/* Title */}
          <h1 className="text-xl font-semibold text-foreground leading-tight">{issue.title}</h1>

          {/* Description */}
          <section>
            <h3 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">Description</h3>
            <div className="text-sm text-foreground/80 whitespace-pre-wrap leading-relaxed bg-muted/10 rounded-lg p-4 border border-border/50">
              {issue.description || <span className="italic text-muted-foreground">No description</span>}
            </div>
          </section>

          {/* Affected Data */}
          {(issue.affected_records || issue.affected_fields?.length) && (
            <section>
              <h3 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">Affected Data</h3>
              <div className="bg-muted/10 rounded-lg p-4 border border-border/50 space-y-2 text-sm">
                {issue.affected_fields?.length && (
                  <div>
                    <span className="text-muted-foreground">Column: </span>
                    <span className="font-mono text-foreground">{issue.affected_fields.join(', ')}</span>
                  </div>
                )}
                {(issue.affected_records ?? 0) > 0 && (
                  <div>
                    <span className="text-muted-foreground">Records affected: </span>
                    <span className="text-foreground font-medium">{issue.affected_records?.toLocaleString()}</span>
                  </div>
                )}
              </div>
            </section>
          )}

          {/* Validation Context (for auto-generated issues) */}
          {ctx && (
            <section>
              <h3 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">Rule Execution Context</h3>
              <div className="bg-muted/10 rounded-lg p-4 border border-border/50 text-sm space-y-4">
                {/* Summary metrics */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {ctx.pass_rate !== undefined && (
                    <div className="bg-card rounded-md p-2.5 border border-border/30">
                      <div className="text-[10px] text-muted-foreground uppercase">Pass Rate</div>
                      <div className="text-lg font-semibold">{String(ctx.pass_rate)}%</div>
                    </div>
                  )}
                  {ctx.failed_count !== undefined && (
                    <div className="bg-card rounded-md p-2.5 border border-border/30">
                      <div className="text-[10px] text-muted-foreground uppercase">Failed Records</div>
                      <div className="text-lg font-semibold text-red-400">{Number(ctx.failed_count).toLocaleString()}</div>
                    </div>
                  )}
                  {ctx.passed_count !== undefined && (
                    <div className="bg-card rounded-md p-2.5 border border-border/30">
                      <div className="text-[10px] text-muted-foreground uppercase">Passed Records</div>
                      <div className="text-lg font-semibold text-green-400">{Number(ctx.passed_count).toLocaleString()}</div>
                    </div>
                  )}
                  {ctx.rules_with_failures !== undefined && (
                    <div className="bg-card rounded-md p-2.5 border border-border/30">
                      <div className="text-[10px] text-muted-foreground uppercase">Failing Rules</div>
                      <div className="text-lg font-semibold text-amber-400">{String(ctx.rules_with_failures)} / {String(ctx.rules_applied ?? '?')}</div>
                    </div>
                  )}
                </div>

                {/* Per-rule breakdown table */}
                {Array.isArray(ctx.failing_rules) && (ctx.failing_rules as Array<Record<string, unknown>>).length > 0 && (
                  <div>
                    <h4 className="text-xs font-medium text-foreground mb-2">Failing Rules Breakdown</h4>
                    <div className="border border-border/50 rounded-md overflow-hidden">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="bg-muted/30 text-muted-foreground">
                            <th className="text-left py-1.5 px-2 font-medium">Rule</th>
                            <th className="text-left py-1.5 px-2 font-medium">Type</th>
                            <th className="text-right py-1.5 px-2 font-medium">Failed</th>
                            <th className="text-right py-1.5 px-2 font-medium">Total</th>
                            <th className="text-left py-1.5 px-2 font-medium">Why It Matters</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(ctx.failing_rules as Array<Record<string, unknown>>).map((rule, idx) => (
                            <tr key={idx} className="border-t border-border/30 hover:bg-muted/10">
                              <td className="py-1.5 px-2">
                                <div className="font-medium text-foreground">{String(rule.rule_name ?? '')}</div>
                                <div className="font-mono text-[10px] text-muted-foreground">{String(rule.rule_code ?? '')}</div>
                              </td>
                              <td className="py-1.5 px-2 text-muted-foreground">{String(rule.rule_type ?? '')}</td>
                              <td className="py-1.5 px-2 text-right text-red-400 font-medium">{Number(rule.failed ?? 0).toLocaleString()}</td>
                              <td className="py-1.5 px-2 text-right">{Number(rule.total ?? 0).toLocaleString()}</td>
                              <td className="py-1.5 px-2 text-muted-foreground max-w-[200px] truncate" title={String(rule.reason ?? rule.description ?? '')}>
                                {String(rule.reason || rule.description || '—')}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Sample failures table */}
                {Array.isArray(ctx.sample_failures) && (ctx.sample_failures as Array<Record<string, unknown>>).length > 0 && (
                  <div>
                    <h4 className="text-xs font-medium text-foreground mb-2">Sample Failing Records</h4>
                    <div className="border border-border/50 rounded-md overflow-hidden">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="bg-muted/30 text-muted-foreground">
                            <th className="text-left py-1.5 px-2 font-medium">Record</th>
                            <th className="text-left py-1.5 px-2 font-medium">Value</th>
                            <th className="text-left py-1.5 px-2 font-medium">Rule</th>
                            <th className="text-left py-1.5 px-2 font-medium">Validation Message</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(ctx.sample_failures as Array<Record<string, unknown>>).map((sf, idx) => (
                            <tr key={idx} className="border-t border-border/30 hover:bg-muted/10">
                              <td className="py-1.5 px-2 font-mono">{String(sf.record_id ?? '—')}</td>
                              <td className="py-1.5 px-2 font-mono text-amber-300 max-w-[120px] truncate" title={String(sf.value ?? '')}>
                                {String(sf.value ?? '(empty)')}
                              </td>
                              <td className="py-1.5 px-2 text-muted-foreground">{String(sf.rule ?? '')}</td>
                              <td className="py-1.5 px-2 text-muted-foreground max-w-[200px] truncate" title={String(sf.message ?? '')}>
                                {String(sf.message ?? '—')}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {!!ctx.run_id && (
                  <div className="text-[10px] text-muted-foreground pt-1 border-t border-border/30">
                    Run ID: <span className="font-mono">{String(ctx.run_id).slice(0, 8)}...</span>
                    {!!ctx.source_table_id && (
                      <span className="ml-3">Source Table: <span className="font-mono">{String(ctx.source_table_id).slice(0, 8)}...</span></span>
                    )}
                  </div>
                )}
              </div>
            </section>
          )}

          {/* Comments & Activity */}
          <section>
            <h3 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-3">Activity</h3>
            <IssueComments issueId={issue.id} currentUser={currentUser} />
          </section>
        </div>

        {/* Right Sidebar */}
        <IssueSidebar
          issue={issue}
          onStatusChange={onStatusChange}
          onSeverityChange={onSeverityChange}
          onPriorityChange={onPriorityChange}
          onAssigneeChange={onAssigneeChange}
        />
      </div>
    </div>
  )
}
