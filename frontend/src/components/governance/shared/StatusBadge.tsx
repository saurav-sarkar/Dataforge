import { ISSUE_STATUS_CONFIG } from '../../../lib/governance-types'
import type { IssueStatus } from '../../../lib/governance-types'

interface Props {
  status: IssueStatus
  size?: 'sm' | 'md'
}

export default function StatusBadge({ status, size = 'sm' }: Props) {
  const cfg = ISSUE_STATUS_CONFIG[status] ?? ISSUE_STATUS_CONFIG.open
  const px = size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs'
  return (
    <span className={`inline-flex items-center rounded-full font-medium ${cfg.color} ${cfg.bg} ${px}`}>
      {cfg.label}
    </span>
  )
}
