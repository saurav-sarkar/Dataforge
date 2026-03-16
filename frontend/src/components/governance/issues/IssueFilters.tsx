import { Search, X, Filter } from 'lucide-react'
import type { IssueStatus, IssueSeverity, IssueType, IssueSource } from '../../../lib/governance-types'
import { ISSUE_STATUS_CONFIG, SEVERITY_CONFIG, ISSUE_TYPE_CONFIG } from '../../../lib/governance-types'

export interface IssueFilterState {
  search: string
  statuses: IssueStatus[]
  severities: IssueSeverity[]
  type: IssueType | ''
  source: IssueSource | ''
  assignee: string
}

export const EMPTY_FILTERS: IssueFilterState = {
  search: '',
  statuses: [],
  severities: [],
  type: '',
  source: '',
  assignee: '',
}

const SOURCE_OPTIONS: { value: IssueSource; label: string }[] = [
  { value: 'manual',             label: 'Manual' },
  { value: 'auto_rule',          label: 'Auto Rule' },
  { value: 'auto_profiling',     label: 'Auto Profiling' },
  { value: 'auto_validation',    label: 'Auto Validation' },
  { value: 'auto_reconciliation', label: 'Auto Reconciliation' },
]

interface Props {
  filters: IssueFilterState
  onChange: (f: IssueFilterState) => void
}

export default function IssueFilters({ filters, onChange }: Props) {
  const hasFilters = filters.search || filters.statuses.length || filters.severities.length
    || filters.type || filters.source || filters.assignee

  function toggleStatus(s: IssueStatus) {
    const next = filters.statuses.includes(s)
      ? filters.statuses.filter(x => x !== s)
      : [...filters.statuses, s]
    onChange({ ...filters, statuses: next })
  }

  function toggleSeverity(s: IssueSeverity) {
    const next = filters.severities.includes(s)
      ? filters.severities.filter(x => x !== s)
      : [...filters.severities, s]
    onChange({ ...filters, severities: next })
  }

  return (
    <div className="space-y-2">
      {/* Row 1: Search + dropdowns */}
      <div className="flex items-center gap-2 flex-wrap">
        <div className="relative flex-1 min-w-[200px] max-w-xs">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <input
            value={filters.search}
            onChange={e => onChange({ ...filters, search: e.target.value })}
            placeholder="Search issues..."
            className="w-full pl-8 pr-3 py-1.5 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>

        <select
          value={filters.type}
          onChange={e => onChange({ ...filters, type: e.target.value as IssueType | '' })}
          className="px-2.5 py-1.5 text-sm rounded-md border border-border bg-background text-foreground"
        >
          <option value="">All Types</option>
          {Object.entries(ISSUE_TYPE_CONFIG).map(([k, v]) => (
            <option key={k} value={k}>{v.icon} {v.label}</option>
          ))}
        </select>

        <select
          value={filters.source}
          onChange={e => onChange({ ...filters, source: e.target.value as IssueSource | '' })}
          className="px-2.5 py-1.5 text-sm rounded-md border border-border bg-background text-foreground"
        >
          <option value="">All Sources</option>
          {SOURCE_OPTIONS.map(o => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>

        <input
          value={filters.assignee}
          onChange={e => onChange({ ...filters, assignee: e.target.value })}
          placeholder="Assignee..."
          className="px-2.5 py-1.5 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground w-32"
        />

        {hasFilters && (
          <button
            onClick={() => onChange(EMPTY_FILTERS)}
            className="inline-flex items-center gap-1 px-2 py-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
          >
            <X className="w-3 h-3" /> Clear
          </button>
        )}
      </div>

      {/* Row 2: Status chips */}
      <div className="flex items-center gap-1.5 flex-wrap">
        <Filter className="w-3 h-3 text-muted-foreground mr-1" />
        {(Object.entries(ISSUE_STATUS_CONFIG) as [IssueStatus, { label: string; color: string; bg: string }][]).map(([key, cfg]) => {
          const active = filters.statuses.includes(key)
          return (
            <button
              key={key}
              onClick={() => toggleStatus(key)}
              className={`px-2 py-0.5 rounded-full text-[11px] font-medium transition-colors border ${
                active
                  ? `${cfg.color} ${cfg.bg} border-current`
                  : 'text-muted-foreground bg-muted/30 border-transparent hover:bg-muted/50'
              }`}
            >
              {cfg.label}
            </button>
          )
        })}
        <span className="mx-1 text-border">|</span>
        {(Object.entries(SEVERITY_CONFIG) as [IssueSeverity, { label: string; color: string; bg: string }][]).map(([key, cfg]) => {
          const active = filters.severities.includes(key)
          return (
            <button
              key={key}
              onClick={() => toggleSeverity(key)}
              className={`px-2 py-0.5 rounded-full text-[11px] font-medium transition-colors border ${
                active
                  ? `${cfg.color} ${cfg.bg} border-current`
                  : 'text-muted-foreground bg-muted/30 border-transparent hover:bg-muted/50'
              }`}
            >
              {cfg.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}
