import type { IssueResponse } from '../../../lib/governance-types'
import { ISSUE_TYPE_CONFIG } from '../../../lib/governance-types'
import SeverityBadge from '../shared/SeverityBadge'
import PriorityIcon from '../shared/PriorityIcon'
import AssigneeAvatar from '../shared/AssigneeAvatar'

interface Props {
  issue: IssueResponse
  onClick: () => void
  isDragging?: boolean
}

export default function IssueCard({ issue, onClick, isDragging }: Props) {
  const typeCfg = ISSUE_TYPE_CONFIG[issue.issue_type] ?? ISSUE_TYPE_CONFIG.other
  return (
    <div
      onClick={onClick}
      className={`rounded-lg border border-border bg-card p-3 space-y-2 cursor-pointer hover:border-primary/30 transition-all ${
        isDragging ? 'shadow-lg ring-2 ring-primary/30 rotate-2' : ''
      }`}
    >
      {/* Top: Key + Type icon */}
      <div className="flex items-center justify-between">
        <span className="font-mono text-[11px] text-primary">{issue.issue_number}</span>
        <span title={typeCfg.label}>{typeCfg.icon}</span>
      </div>

      {/* Title */}
      <p className="text-sm text-foreground font-medium line-clamp-2 leading-snug">{issue.title}</p>

      {/* Bottom: Severity + Priority + Assignee */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <SeverityBadge severity={issue.severity} size="sm" />
          <PriorityIcon priority={issue.priority ?? 3} />
        </div>
        <AssigneeAvatar name={issue.assigned_to} size="sm" />
      </div>

      {/* Tags */}
      {(issue.tags?.length ?? 0) > 0 && (
        <div className="flex flex-wrap gap-1">
          {issue.tags!.slice(0, 2).map(t => (
            <span key={t} className="text-[9px] px-1.5 py-0 rounded bg-muted/50 text-muted-foreground">{t}</span>
          ))}
        </div>
      )}
    </div>
  )
}
