import { Calendar, Clock, User, Tag, Eye } from 'lucide-react'
import type { IssueResponse, IssueStatus, IssueSeverity } from '../../../lib/governance-types'
import { ISSUE_STATUS_CONFIG, SEVERITY_CONFIG, ISSUE_TYPE_CONFIG } from '../../../lib/governance-types'
import AssigneeAvatar from '../shared/AssigneeAvatar'

const SOURCE_LABELS: Record<string, string> = {
  manual: 'Manual',
  auto_rule: 'Auto Rule',
  auto_profiling: 'Auto Profiling',
  auto_validation: 'Auto Validation',
  auto_reconciliation: 'Auto Reconciliation',
}

interface Props {
  issue: IssueResponse
  onStatusChange: (status: IssueStatus) => void
  onSeverityChange: (severity: IssueSeverity) => void
  onPriorityChange: (priority: number) => void
  onAssigneeChange: (assignee: string) => void
}

function formatDate(s?: string | null) {
  if (!s) return '--'
  return new Date(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

export default function IssueSidebar({ issue, onStatusChange, onSeverityChange, onPriorityChange, onAssigneeChange }: Props) {
  return (
    <div className="w-[280px] flex-shrink-0 border-l border-border bg-muted/5 p-4 space-y-5 overflow-y-auto">
      {/* Status */}
      <Field label="Status">
        <select
          value={issue.status}
          onChange={e => onStatusChange(e.target.value as IssueStatus)}
          className="w-full px-2 py-1 text-xs rounded border border-border bg-background text-foreground"
        >
          {Object.entries(ISSUE_STATUS_CONFIG).map(([k, v]) => (
            <option key={k} value={k}>{v.label}</option>
          ))}
        </select>
      </Field>

      {/* Severity */}
      <Field label="Severity">
        <select
          value={issue.severity}
          onChange={e => onSeverityChange(e.target.value as IssueSeverity)}
          className="w-full px-2 py-1 text-xs rounded border border-border bg-background text-foreground"
        >
          {Object.entries(SEVERITY_CONFIG).map(([k, v]) => (
            <option key={k} value={k}>{v.label}</option>
          ))}
        </select>
      </Field>

      {/* Priority */}
      <Field label="Priority">
        <select
          value={issue.priority ?? 3}
          onChange={e => onPriorityChange(Number(e.target.value))}
          className="w-full px-2 py-1 text-xs rounded border border-border bg-background text-foreground"
        >
          {[1, 2, 3, 4, 5].map(p => (
            <option key={p} value={p}>P{p}</option>
          ))}
        </select>
      </Field>

      {/* Assignee */}
      <Field label="Assignee">
        <div className="flex items-center gap-2">
          <AssigneeAvatar name={issue.assigned_to} />
          <input
            defaultValue={issue.assigned_to ?? ''}
            onBlur={e => {
              if (e.target.value !== (issue.assigned_to ?? '')) {
                onAssigneeChange(e.target.value)
              }
            }}
            placeholder="Assign..."
            className="flex-1 px-2 py-1 text-xs rounded border border-border bg-background text-foreground placeholder:text-muted-foreground"
          />
        </div>
      </Field>

      {/* Reporter */}
      <Field label="Reporter">
        <div className="flex items-center gap-1.5">
          <User className="w-3 h-3 text-muted-foreground" />
          <span className="text-xs text-foreground">{issue.raised_by}</span>
        </div>
      </Field>

      {/* Source */}
      <Field label="Source">
        <span className={`text-xs px-2 py-0.5 rounded-full ${
          issue.is_auto_generated ? 'bg-cyan-500/15 text-cyan-400' : 'bg-slate-500/15 text-slate-400'
        }`}>
          {SOURCE_LABELS[issue.source] ?? issue.source}
        </span>
      </Field>

      {/* Type */}
      <Field label="Type">
        <span className="text-xs">
          {ISSUE_TYPE_CONFIG[issue.issue_type]?.icon ?? ''} {ISSUE_TYPE_CONFIG[issue.issue_type]?.label ?? issue.issue_type}
        </span>
      </Field>

      {/* Due Date */}
      <Field label="Due Date">
        <div className="flex items-center gap-1.5">
          <Calendar className="w-3 h-3 text-muted-foreground" />
          <span className="text-xs">{formatDate(issue.due_date)}</span>
        </div>
      </Field>

      {/* Estimated Hours */}
      <Field label="Est. Hours">
        <div className="flex items-center gap-1.5">
          <Clock className="w-3 h-3 text-muted-foreground" />
          <span className="text-xs">{issue.estimated_hours ?? '--'}</span>
        </div>
      </Field>

      {/* Tags */}
      <Field label="Tags">
        <div className="flex flex-wrap gap-1">
          {(issue.tags?.length ?? 0) > 0 ? issue.tags!.map(t => (
            <span key={t} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-muted/50 text-[10px] text-muted-foreground">
              <Tag className="w-2.5 h-2.5" />{t}
            </span>
          )) : <span className="text-xs text-muted-foreground italic">None</span>}
        </div>
      </Field>

      {/* Watchers */}
      <Field label="Watchers">
        <div className="flex flex-wrap gap-1">
          {(issue.watchers?.length ?? 0) > 0 ? issue.watchers!.map(w => (
            <span key={w} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-muted/50 text-[10px] text-muted-foreground">
              <Eye className="w-2.5 h-2.5" />{w}
            </span>
          )) : <span className="text-xs text-muted-foreground italic">None</span>}
        </div>
      </Field>

      {/* Dates */}
      <div className="pt-3 border-t border-border space-y-2">
        <h4 className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">Dates</h4>
        <div className="space-y-1.5 text-xs">
          <div className="flex justify-between"><span className="text-muted-foreground">Created</span><span>{formatDate(issue.created_at)}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Updated</span><span>{formatDate(issue.updated_at)}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Resolved</span><span>{formatDate(issue.resolved_at)}</span></div>
        </div>
      </div>

      {/* Counts */}
      <div className="pt-3 border-t border-border space-y-2">
        <h4 className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">Related</h4>
        <div className="space-y-1.5 text-xs">
          <div className="flex justify-between"><span className="text-muted-foreground">Sub-Issues</span><span>{issue.sub_issue_count ?? 0}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Decisions</span><span>{issue.linked_decision_count ?? 0}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Comments</span><span>{issue.comment_count ?? 0}</span></div>
        </div>
      </div>
    </div>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1">
      <label className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">{label}</label>
      <div>{children}</div>
    </div>
  )
}
