import { useState, useMemo } from 'react'
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import type { IssueResponse, IssueStatus } from '../../../lib/governance-types'
import { ISSUE_TYPE_CONFIG } from '../../../lib/governance-types'
import StatusBadge from '../shared/StatusBadge'
import SeverityBadge from '../shared/SeverityBadge'
import PriorityIcon from '../shared/PriorityIcon'
import AssigneeAvatar from '../shared/AssigneeAvatar'

function timeAgo(dateStr: string): string {
  const d = new Date(dateStr)
  const now = new Date()
  const secs = Math.floor((now.getTime() - d.getTime()) / 1000)
  if (secs < 60) return 'just now'
  const mins = Math.floor(secs / 60)
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  const days = Math.floor(hrs / 24)
  if (days < 30) return `${days}d ago`
  return d.toLocaleDateString()
}

const SOURCE_LABELS: Record<string, string> = {
  manual: 'Manual',
  auto_rule: 'Auto Rule',
  auto_profiling: 'Auto Profile',
  auto_validation: 'Auto Valid.',
  auto_reconciliation: 'Auto Recon.',
  api: 'API',
  import: 'Import',
}

type SortField = 'issue_number' | 'title' | 'status' | 'severity' | 'priority' | 'assigned_to' | 'source' | 'created_at' | 'updated_at'
type SortDir = 'asc' | 'desc'

interface Props {
  issues: IssueResponse[]
  selectedIds: Set<string>
  onToggleSelect: (id: string) => void
  onToggleAll: () => void
  onRowClick: (issue: IssueResponse) => void
  onStatusChange?: (id: string, status: IssueStatus) => void
  page: number
  pageSize: number
  total: number
  onPageChange: (page: number) => void
  onPageSizeChange: (size: number) => void
}

export default function IssueTableView({
  issues, selectedIds, onToggleSelect, onToggleAll,
  onRowClick, page, pageSize, total,
  onPageChange, onPageSizeChange,
}: Props) {
  const [sortField, setSortField] = useState<SortField>('created_at')
  const [sortDir, setSortDir] = useState<SortDir>('desc')

  function toggleSort(field: SortField) {
    if (sortField === field) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortDir('asc')
    }
  }

  const sorted = useMemo(() => {
    const arr = [...issues]
    arr.sort((a, b) => {
      let cmp = 0
      const av = a[sortField] ?? ''
      const bv = b[sortField] ?? ''
      if (typeof av === 'number' && typeof bv === 'number') {
        cmp = av - bv
      } else {
        cmp = String(av).localeCompare(String(bv))
      }
      return sortDir === 'asc' ? cmp : -cmp
    })
    return arr
  }, [issues, sortField, sortDir])

  const totalPages = Math.ceil(total / pageSize)
  const allSelected = issues.length > 0 && issues.every(i => selectedIds.has(i.id))

  function SortHeader({ field, children, className = '' }: { field: SortField; children: React.ReactNode; className?: string }) {
    const active = sortField === field
    return (
      <th
        onClick={() => toggleSort(field)}
        className={`px-3 py-2 text-left text-xs font-medium text-muted-foreground cursor-pointer select-none hover:text-foreground transition-colors ${className}`}
      >
        <span className="inline-flex items-center gap-1">
          {children}
          {active ? (
            sortDir === 'asc' ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />
          ) : (
            <ChevronsUpDown className="w-3 h-3 opacity-30" />
          )}
        </span>
      </th>
    )
  }

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-muted/30 border-b border-border">
            <tr>
              <th className="w-10 px-3 py-2">
                <input
                  type="checkbox"
                  checked={allSelected}
                  onChange={onToggleAll}
                  className="rounded border-border"
                />
              </th>
              <th className="w-10 px-1 py-2 text-left text-xs font-medium text-muted-foreground">Type</th>
              <SortHeader field="issue_number" className="w-[100px]">Key</SortHeader>
              <SortHeader field="title" className="min-w-[200px]">Summary</SortHeader>
              <SortHeader field="status" className="w-[130px]">Status</SortHeader>
              <SortHeader field="severity" className="w-[110px]">Severity</SortHeader>
              <SortHeader field="priority" className="w-[60px]">P</SortHeader>
              <SortHeader field="assigned_to" className="w-[150px]">Assignee</SortHeader>
              <SortHeader field="source" className="w-[100px]">Source</SortHeader>
              <SortHeader field="created_at" className="w-[100px]">Created</SortHeader>
              <SortHeader field="updated_at" className="w-[100px]">Updated</SortHeader>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {sorted.length === 0 ? (
              <tr>
                <td colSpan={11} className="text-center py-12 text-muted-foreground">
                  No issues found matching your filters.
                </td>
              </tr>
            ) : sorted.map(issue => {
              const typeCfg = ISSUE_TYPE_CONFIG[issue.issue_type] ?? ISSUE_TYPE_CONFIG.other
              return (
                <tr
                  key={issue.id}
                  className="hover:bg-muted/20 cursor-pointer transition-colors group"
                  onClick={() => onRowClick(issue)}
                >
                  <td className="px-3 py-2" onClick={e => e.stopPropagation()}>
                    <input
                      type="checkbox"
                      checked={selectedIds.has(issue.id)}
                      onChange={() => onToggleSelect(issue.id)}
                      className="rounded border-border"
                    />
                  </td>
                  <td className="px-1 py-2 text-base" title={typeCfg.label}>{typeCfg.icon}</td>
                  <td className="px-3 py-2 font-mono text-xs text-primary group-hover:underline">
                    {issue.issue_number}
                  </td>
                  <td className="px-3 py-2">
                    <span className="text-foreground font-medium line-clamp-1">{issue.title}</span>
                    {(issue.tags?.length ?? 0) > 0 && (
                      <span className="ml-2 text-[10px] text-muted-foreground">
                        {issue.tags!.slice(0, 2).map(t => (
                          <span key={t} className="inline-block px-1.5 py-0 rounded bg-muted/50 mr-1">{t}</span>
                        ))}
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2"><StatusBadge status={issue.status} /></td>
                  <td className="px-3 py-2"><SeverityBadge severity={issue.severity} /></td>
                  <td className="px-3 py-2"><PriorityIcon priority={issue.priority ?? 3} /></td>
                  <td className="px-3 py-2"><AssigneeAvatar name={issue.assigned_to} /></td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">
                    {SOURCE_LABELS[issue.source] ?? issue.source}
                  </td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">{timeAgo(issue.created_at)}</td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">{timeAgo(issue.updated_at)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between px-4 py-2 border-t border-border bg-muted/10 text-xs text-muted-foreground">
        <span>
          Showing {((page - 1) * pageSize) + 1}-{Math.min(page * pageSize, total)} of {total}
        </span>
        <div className="flex items-center gap-3">
          <select
            value={pageSize}
            onChange={e => onPageSizeChange(Number(e.target.value))}
            className="px-2 py-1 rounded border border-border bg-background text-foreground"
          >
            {[25, 50, 100].map(n => <option key={n} value={n}>{n} / page</option>)}
          </select>
          <div className="flex items-center gap-1">
            <button
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="px-2 py-1 rounded border border-border hover:bg-muted/50 disabled:opacity-30 disabled:cursor-not-allowed"
            >
              Prev
            </button>
            <span className="px-2">{page} / {totalPages || 1}</span>
            <button
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="px-2 py-1 rounded border border-border hover:bg-muted/50 disabled:opacity-30 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
