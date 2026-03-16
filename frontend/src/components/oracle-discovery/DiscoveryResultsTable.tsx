import { useState } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Plus, RefreshCw, Minus, Equal, CheckCircle2, XCircle, Clock, AlertTriangle
} from 'lucide-react'
import type { DiscoveryResult, DiscoveryRunSummary } from '../../lib/oracle-discovery-api'

const actionIcons: Record<string, { icon: React.ElementType; color: string }> = {
  new: { icon: Plus, color: 'text-emerald-400' },
  updated: { icon: RefreshCw, color: 'text-blue-400' },
  unchanged: { icon: Equal, color: 'text-muted-foreground' },
  deprecated: { icon: Minus, color: 'text-amber-400' },
}

const reviewColors: Record<string, string> = {
  pending: 'bg-amber-500/15 text-amber-400 border-amber-500/20',
  approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20',
  rejected: 'bg-red-500/15 text-red-400 border-red-500/20',
  deferred: 'bg-muted text-muted-foreground border-border',
}

const reviewIcons: Record<string, React.ElementType> = {
  pending: Clock,
  approved: CheckCircle2,
  rejected: XCircle,
  deferred: AlertTriangle,
}

interface Props {
  results: DiscoveryResult[]
  summary: DiscoveryRunSummary | undefined
  isLoading: boolean
  actionFilter: string
  reviewFilter: string
  onActionFilterChange: (v: string) => void
  onReviewFilterChange: (v: string) => void
  selectedIds: string[]
  onSelectionChange: (ids: string[]) => void
  onReviewSingle: (resultId: string) => void
}

export default function DiscoveryResultsTable({
  results, summary, isLoading,
  actionFilter, reviewFilter,
  onActionFilterChange, onReviewFilterChange,
  selectedIds, onSelectionChange, onReviewSingle,
}: Props) {
  const [sortField] = useState<'resource_name' | 'action' | 'review_status'>('resource_name')

  const allSelected = results.length > 0 && selectedIds.length === results.length
  const someSelected = selectedIds.length > 0 && selectedIds.length < results.length

  function toggleAll() {
    if (allSelected) {
      onSelectionChange([])
    } else {
      onSelectionChange(results.map(r => r.id))
    }
  }

  function toggleOne(id: string) {
    if (selectedIds.includes(id)) {
      onSelectionChange(selectedIds.filter(x => x !== id))
    } else {
      onSelectionChange([...selectedIds, id])
    }
  }

  const sorted = [...results].sort((a, b) => {
    if (sortField === 'resource_name') return a.resource_name.localeCompare(b.resource_name)
    if (sortField === 'action') return a.action.localeCompare(b.action)
    return a.review_status.localeCompare(b.review_status)
  })

  return (
    <div className="space-y-3">
      {/* Summary badges */}
      {summary && (
        <div className="flex items-center gap-2 flex-wrap">
          <Badge variant="outline" className="text-[11px] gap-1">
            Total: {summary.total_resources_found}
          </Badge>
          <Badge variant="outline" className="text-[11px] gap-1 text-emerald-400 border-emerald-500/20">
            <Plus className="w-3 h-3" /> {summary.new_resources} new
          </Badge>
          <Badge variant="outline" className="text-[11px] gap-1 text-blue-400 border-blue-500/20">
            <RefreshCw className="w-3 h-3" /> {summary.updated_resources} updated
          </Badge>
          <Badge variant="outline" className="text-[11px] gap-1 text-amber-400 border-amber-500/20">
            <Minus className="w-3 h-3" /> {summary.deprecated_resources} deprecated
          </Badge>
          <div className="ml-auto flex items-center gap-2">
            <Badge variant="outline" className="text-[11px] gap-1 text-amber-400">
              <Clock className="w-3 h-3" /> {summary.pending_review} pending
            </Badge>
            <Badge variant="outline" className="text-[11px] gap-1 text-emerald-400">
              <CheckCircle2 className="w-3 h-3" /> {summary.approved} approved
            </Badge>
            {summary.committed > 0 && (
              <Badge variant="outline" className="text-[11px] gap-1 text-primary">
                {summary.committed} committed
              </Badge>
            )}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex items-center gap-2">
        <Select value={actionFilter} onValueChange={onActionFilterChange}>
          <SelectTrigger className="w-36 h-8 text-xs">
            <SelectValue placeholder="All actions" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All actions</SelectItem>
            <SelectItem value="new">New</SelectItem>
            <SelectItem value="updated">Updated</SelectItem>
            <SelectItem value="unchanged">Unchanged</SelectItem>
            <SelectItem value="deprecated">Deprecated</SelectItem>
          </SelectContent>
        </Select>
        <Select value={reviewFilter} onValueChange={onReviewFilterChange}>
          <SelectTrigger className="w-36 h-8 text-xs">
            <SelectValue placeholder="All statuses" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All statuses</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="approved">Approved</SelectItem>
            <SelectItem value="rejected">Rejected</SelectItem>
            <SelectItem value="deferred">Deferred</SelectItem>
          </SelectContent>
        </Select>
        {selectedIds.length > 0 && (
          <span className="text-xs text-muted-foreground ml-2">{selectedIds.length} selected</span>
        )}
      </div>

      {/* Table */}
      <Card className="bg-card border-border">
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-4 space-y-3">
              {[1, 2, 3, 4, 5].map(i => <Skeleton key={i} className="h-10 w-full" />)}
            </div>
          ) : sorted.length === 0 ? (
            <div className="p-8 text-center text-sm text-muted-foreground">
              No results match the current filters.
            </div>
          ) : (
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="w-10 px-3 py-2.5">
                    <Checkbox checked={allSelected} onCheckedChange={toggleAll}
                      className={someSelected ? 'data-[state=checked]:bg-primary' : ''} />
                  </th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Resource</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Protocol</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Action</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Entity Code</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Module</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Confidence</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left">Review</th>
                  <th className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-3 py-2.5 text-left w-20"></th>
                </tr>
              </thead>
              <tbody>
                {sorted.map(r => {
                  const actionCfg = actionIcons[r.action] || actionIcons.new
                  const ActionIcon = actionCfg.icon
                  const ReviewIcon = reviewIcons[r.review_status] || Clock
                  const revColor = reviewColors[r.review_status] || reviewColors.pending
                  const confidence = r.classification_confidence != null
                    ? `${Math.round(r.classification_confidence * 100)}%`
                    : '—'

                  return (
                    <tr key={r.id} className="border-b border-border/50 hover:bg-muted/20">
                      <td className="px-3 py-2.5">
                        <Checkbox checked={selectedIds.includes(r.id)} onCheckedChange={() => toggleOne(r.id)} />
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="text-xs font-mono font-medium text-foreground">{r.resource_name}</div>
                        {r.resource_url && (
                          <div className="text-[10px] text-muted-foreground truncate max-w-[300px]">{r.resource_url}</div>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        <Badge variant="outline" className="text-[10px]">{r.protocol}</Badge>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className={`flex items-center gap-1 text-xs ${actionCfg.color}`}>
                          <ActionIcon className="w-3 h-3" />
                          {r.action}
                          {r.is_breaking_change && (
                            <AlertTriangle className="w-3 h-3 text-red-400 ml-1" />
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-2.5 text-xs font-mono text-muted-foreground">
                        {r.suggested_entity_code || '—'}
                      </td>
                      <td className="px-3 py-2.5 text-xs text-muted-foreground">
                        {r.suggested_module_code || '—'}
                      </td>
                      <td className="px-3 py-2.5 text-xs text-muted-foreground">
                        {confidence}
                      </td>
                      <td className="px-3 py-2.5">
                        <Badge variant="outline" className={`text-[10px] gap-1 ${revColor}`}>
                          <ReviewIcon className="w-3 h-3" /> {r.review_status}
                        </Badge>
                      </td>
                      <td className="px-3 py-2.5">
                        <Button variant="ghost" size="sm" className="text-xs h-7"
                          onClick={() => onReviewSingle(r.id)}>
                          Review
                        </Button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
