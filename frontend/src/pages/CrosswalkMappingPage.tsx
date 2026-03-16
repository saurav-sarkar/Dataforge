/**
 * CrosswalkMappingPage — Manage source-to-Fusion crosswalk mappings.
 *
 * Two-level navigation:
 *   1. Set list — cards showing crosswalk sets for the selected project with stats
 *   2. Rule grid — OracleDataGrid with approval workflow, filtering, bulk approve
 */
import { useState, useCallback } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  ArrowLeft, ArrowRightLeft, CheckCircle2, Lock, Plus, Search,
  Trash2,
} from 'lucide-react'
import OracleDataGrid from '@/components/OracleDataGrid'
import { useGlobalProject } from '@/hooks/useGlobalProject'
import {
  useCrosswalkSets,
  useCrosswalkSetStats,
  useCrosswalkRules,
  useCreateCrosswalkSet,
  useCreateCrosswalkRule,
  useDeleteCrosswalkSet,
  useBulkApproveCrosswalkRules,
} from '@/hooks/useCrosswalks'
import type {
  CrosswalkSetResponse,
  CrosswalkRuleResponse,
} from '@/lib/crosswalks-api'

// ─── Status helpers ────────────────────────────────────────────────────────

// ─── Main Page ─────────────────────────────────────────────────────────────

export default function CrosswalkMappingPage() {
  const { projectId, project } = useGlobalProject()

  const [selectedSet, setSelectedSet] = useState<CrosswalkSetResponse | null>(null)
  const [searchFilter, setSearchFilter] = useState('')
  const [approvalFilter, setApprovalFilter] = useState<string>('__all__')
  const [showCreateSet, setShowCreateSet] = useState(false)
  const [showCreateRule, setShowCreateRule] = useState(false)
  const [selectedRuleIds, setSelectedRuleIds] = useState<Set<string>>(new Set())

  // Queries
  const { data: setsData, isLoading: setsLoading } = useCrosswalkSets(projectId, {
    search: searchFilter || undefined,
  })
  const sets = setsData?.items ?? []

  const { data: stats } = useCrosswalkSetStats(selectedSet?.id)

  const { data: rulesData, isLoading: rulesLoading } = useCrosswalkRules(selectedSet?.id, {
    approval_status: approvalFilter !== '__all__' ? approvalFilter : undefined,
    limit: 1000,
  })
  const rules = rulesData?.items ?? []

  // Mutations
  const deleteSet = useDeleteCrosswalkSet()
  const bulkApprove = useBulkApproveCrosswalkRules()

  const navigateBack = useCallback(() => {
    setSelectedSet(null)
    setApprovalFilter('__all__')
    setSelectedRuleIds(new Set())
  }, [])

  const handleBulkApprove = useCallback(() => {
    if (!selectedSet || selectedRuleIds.size === 0) return
    bulkApprove.mutate(
      {
        data: {
          rule_ids: Array.from(selectedRuleIds),
          approval_status: 'APPROVED',
        },
        setId: selectedSet.id,
      },
      { onSuccess: () => setSelectedRuleIds(new Set()) },
    )
  }, [selectedSet, selectedRuleIds, bulkApprove])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {selectedSet && (
            <Button variant="ghost" size="icon" onClick={navigateBack}>
              <ArrowLeft className="w-4 h-4" />
            </Button>
          )}
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              {selectedSet
                ? selectedSet.display_name || selectedSet.crosswalk_key
                : 'Crosswalk Mapping'}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              {selectedSet
                ? `${selectedSet.source_system} → ${selectedSet.target_system} · ${selectedSet.object_name} · ${rules.length} rules`
                : `${sets.length} crosswalk set${sets.length !== 1 ? 's' : ''} for ${project?.project_name ?? 'project'}`}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {!selectedSet && (
            <>
              <div className="relative">
                <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
                <Input
                  placeholder="Search sets..."
                  value={searchFilter}
                  onChange={(e) => setSearchFilter(e.target.value)}
                  className="pl-8 h-8 w-48 text-xs"
                />
              </div>
              <Button size="sm" className="text-xs h-8" onClick={() => setShowCreateSet(true)}>
                <Plus className="w-3.5 h-3.5 mr-1" /> New Set
              </Button>
            </>
          )}
          {selectedSet && (
            <>
              <Select value={approvalFilter} onValueChange={setApprovalFilter}>
                <SelectTrigger className="h-8 w-36 text-xs">
                  <SelectValue placeholder="All statuses" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__all__" className="text-xs">All Statuses</SelectItem>
                  <SelectItem value="PENDING" className="text-xs">Pending</SelectItem>
                  <SelectItem value="APPROVED" className="text-xs">Approved</SelectItem>
                  <SelectItem value="REJECTED" className="text-xs">Rejected</SelectItem>
                </SelectContent>
              </Select>
              {selectedRuleIds.size > 0 && (
                <Button
                  size="sm"
                  className="text-xs h-8"
                  onClick={handleBulkApprove}
                  disabled={bulkApprove.isPending}
                >
                  <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                  Approve {selectedRuleIds.size}
                </Button>
              )}
              {!selectedSet.is_locked && (
                <Button size="sm" className="text-xs h-8" onClick={() => setShowCreateRule(true)}>
                  <Plus className="w-3.5 h-3.5 mr-1" /> Add Rule
                </Button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Stats bar */}
      {selectedSet && stats && <StatsBar stats={stats} />}

      {/* Set list */}
      {!selectedSet && (
        <SetListView
          sets={sets}
          isLoading={setsLoading}
          onSelect={setSelectedSet}
          onDelete={(s) =>
            deleteSet.mutate({ id: s.id, projectId })
          }
        />
      )}

      {/* Rule grid */}
      {selectedSet && (
        <RuleGridView
          rules={rules}
          isLoading={rulesLoading}
          isLocked={selectedSet.is_locked}
          onToggleSelect={(id) => {
            setSelectedRuleIds((prev) => {
              const next = new Set(prev)
              if (next.has(id)) next.delete(id)
              else next.add(id)
              return next
            })
          }}
        />
      )}

      {/* Create Set Dialog */}
      <CreateSetDialog
        open={showCreateSet}
        onOpenChange={setShowCreateSet}
        projectId={projectId}
      />

      {/* Create Rule Dialog */}
      {selectedSet && (
        <CreateRuleDialog
          open={showCreateRule}
          onOpenChange={setShowCreateRule}
          setId={selectedSet.id}
        />
      )}
    </div>
  )
}


// ─── Stats Bar ─────────────────────────────────────────────────────────────

function StatsBar({ stats }: { stats: { total_rules: number; completion_pct: number; approval_pct: number; mapped_count: number; unmapped_count: number; approved_count: number; pending_count: number; rejected_count: number; ai_suggested_count: number } }) {
  return (
    <div className="border rounded-lg p-4 space-y-2">
      <div className="flex items-center gap-6 text-xs">
        <span className="text-muted-foreground">{stats.total_rules} total rules</span>
        <span className="text-emerald-400">{stats.mapped_count} mapped</span>
        <span className="text-amber-400">{stats.unmapped_count} unmapped</span>
        <span className="text-emerald-400">{stats.approved_count} approved</span>
        <span className="text-amber-400">{stats.pending_count} pending</span>
        {stats.rejected_count > 0 && (
          <span className="text-red-400">{stats.rejected_count} rejected</span>
        )}
        {stats.ai_suggested_count > 0 && (
          <span className="text-violet-400">{stats.ai_suggested_count} AI-suggested</span>
        )}
      </div>
      <div className="flex items-center gap-4">
        <div className="flex-1 space-y-1">
          <div className="flex justify-between text-[10px] text-muted-foreground">
            <span>Completion</span>
            <span>{stats.completion_pct.toFixed(0)}%</span>
          </div>
          <Progress value={stats.completion_pct} className="h-1.5" />
        </div>
        <div className="flex-1 space-y-1">
          <div className="flex justify-between text-[10px] text-muted-foreground">
            <span>Approval</span>
            <span>{stats.approval_pct.toFixed(0)}%</span>
          </div>
          <Progress value={stats.approval_pct} className="h-1.5" />
        </div>
      </div>
    </div>
  )
}


// ─── Set List ──────────────────────────────────────────────────────────────

function SetListView({
  sets,
  isLoading,
  onSelect,
  onDelete,
}: {
  sets: CrosswalkSetResponse[]
  isLoading: boolean
  onSelect: (s: CrosswalkSetResponse) => void
  onDelete: (s: CrosswalkSetResponse) => void
}) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-36 rounded-lg" />)}
      </div>
    )
  }

  if (sets.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
        <ArrowRightLeft className="w-10 h-10 mb-3 opacity-40" />
        <p className="text-sm">No crosswalk sets</p>
        <p className="text-xs mt-1">Create a crosswalk set to start mapping source values to Fusion targets</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      {sets.map(set => {
        const completionPct = set.rule_count > 0
          ? ((set.rule_count - set.unmapped_count) / set.rule_count * 100)
          : 0

        return (
          <div
            key={set.id}
            className="border rounded-lg p-4 hover:bg-muted/30 transition-colors cursor-pointer group relative"
            onClick={() => onSelect(set)}
          >
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-md bg-muted/60 text-cyan-400">
                <ArrowRightLeft className="w-4 h-4" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm group-hover:text-primary transition-colors truncate">
                  {set.display_name || set.crosswalk_key}
                </div>
                <div className="text-[11px] text-muted-foreground mt-0.5 truncate">
                  {set.source_system} → {set.target_system} · {set.object_name}
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <Badge variant="outline" className="text-[10px]">
                    {set.rule_count} rules
                  </Badge>
                  {set.pending_count > 0 && (
                    <Badge variant="outline" className="text-[10px] text-amber-400">
                      {set.pending_count} pending
                    </Badge>
                  )}
                  {set.is_locked && (
                    <Lock className="w-3 h-3 text-muted-foreground" />
                  )}
                </div>
                {/* Mini progress bars */}
                <div className="flex items-center gap-3 mt-2">
                  <div className="flex-1">
                    <Progress value={completionPct} className="h-1" />
                  </div>
                  <span className="text-[10px] text-muted-foreground w-8 text-right">
                    {completionPct.toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>

            {/* Delete button (only unlocked) */}
            {!set.is_locked && (
              <Button
                variant="ghost"
                size="icon"
                className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-red-400 h-7 w-7"
                onClick={(e) => { e.stopPropagation(); onDelete(set) }}
              >
                <Trash2 className="w-3 h-3" />
              </Button>
            )}
          </div>
        )
      })}
    </div>
  )
}


// ─── Rule Grid ─────────────────────────────────────────────────────────────

function RuleGridView({
  rules,
  isLoading,
  isLocked,
  onToggleSelect,
}: {
  rules: CrosswalkRuleResponse[]
  isLoading: boolean
  isLocked: boolean
  onToggleSelect: (id: string) => void
}) {
  const rows = rules.map(rule => ({
    _id: rule.id,
    _rule: rule,
    source_code: rule.source_code,
    source_label: rule.source_label ?? '',
    target_code: rule.target_code ?? '',
    target_label: rule.target_label ?? '',
    approval_status: rule.approval_status,
    confidence: rule.confidence_score != null ? `${(rule.confidence_score * 100).toFixed(0)}%` : '',
    suggested_by: rule.suggested_by,
    approved_by: rule.approved_by ?? '',
  }))

  const toolbar = !isLocked ? (
    <div className="flex items-center gap-1">
      {rules.filter(r => r.approval_status === 'PENDING').length > 0 && (
        <Button
          variant="ghost"
          size="sm"
          className="text-[11px] h-7"
          onClick={() => {
            rules
              .filter(r => r.approval_status === 'PENDING')
              .forEach(r => onToggleSelect(r.id))
          }}
        >
          Select All Pending
        </Button>
      )}
    </div>
  ) : undefined

  return (
    <div className="border rounded-lg overflow-hidden" style={{ height: 'calc(100vh - var(--pipeline-chrome-offset, 0px) - 260px)' }}>
      <OracleDataGrid
        rows={rows}
        columns={['source_code', 'source_label', 'target_code', 'target_label', 'approval_status', 'confidence', 'suggested_by', 'approved_by']}
        totalRows={rows.length}
        isLoading={isLoading}
        showRowNumbers
        toolbarExtra={toolbar}
      />
    </div>
  )
}


// ─── Create Set Dialog ─────────────────────────────────────────────────────

function CreateSetDialog({
  open,
  onOpenChange,
  projectId,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  projectId: string
}) {
  const [key, setKey] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [sourceSystem, setSourceSystem] = useState('')
  const [objectName, setObjectName] = useState('')

  const createSet = useCreateCrosswalkSet()

  const handleSubmit = () => {
    if (!key.trim() || !sourceSystem.trim() || !objectName.trim()) return
    createSet.mutate(
      {
        project_id: projectId,
        crosswalk_key: key.trim(),
        display_name: displayName.trim() || undefined,
        source_system: sourceSystem.trim(),
        object_name: objectName.trim(),
      },
      {
        onSuccess: () => {
          onOpenChange(false)
          setKey('')
          setDisplayName('')
          setSourceSystem('')
          setObjectName('')
        },
      },
    )
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>New Crosswalk Set</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Crosswalk Key</label>
            <Input
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="e.g. SUPPLIER_PAYMENT_TERMS"
              className="h-8 text-xs"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Display Name (optional)</label>
            <Input
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="e.g. Supplier Payment Terms"
              className="h-8 text-xs"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Source System</label>
              <Input
                value={sourceSystem}
                onChange={(e) => setSourceSystem(e.target.value)}
                placeholder="e.g. SAP, JDE"
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Object Name</label>
              <Input
                value={objectName}
                onChange={(e) => setObjectName(e.target.value)}
                placeholder="e.g. PAYMENT_TERM"
                className="h-8 text-xs"
              />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" className="text-xs" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            size="sm"
            className="text-xs"
            onClick={handleSubmit}
            disabled={!key.trim() || !sourceSystem.trim() || !objectName.trim() || createSet.isPending}
          >
            {createSet.isPending ? 'Creating...' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ─── Create Rule Dialog ────────────────────────────────────────────────────

function CreateRuleDialog({
  open,
  onOpenChange,
  setId,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  setId: string
}) {
  const [sourceCode, setSourceCode] = useState('')
  const [sourceLabel, setSourceLabel] = useState('')
  const [targetCode, setTargetCode] = useState('')
  const [targetLabel, setTargetLabel] = useState('')

  const createRule = useCreateCrosswalkRule()

  const handleSubmit = () => {
    if (!sourceCode.trim()) return
    createRule.mutate(
      {
        setId,
        data: {
          source_code: sourceCode.trim(),
          source_label: sourceLabel.trim() || undefined,
          target_code: targetCode.trim() || undefined,
          target_label: targetLabel.trim() || undefined,
        },
      },
      {
        onSuccess: () => {
          onOpenChange(false)
          setSourceCode('')
          setSourceLabel('')
          setTargetCode('')
          setTargetLabel('')
        },
      },
    )
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Add Mapping Rule</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Source Code</label>
              <Input
                value={sourceCode}
                onChange={(e) => setSourceCode(e.target.value)}
                placeholder="e.g. NET30"
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Source Label (optional)</label>
              <Input
                value={sourceLabel}
                onChange={(e) => setSourceLabel(e.target.value)}
                placeholder="e.g. Net 30 Days"
                className="h-8 text-xs"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Target Code (optional)</label>
              <Input
                value={targetCode}
                onChange={(e) => setTargetCode(e.target.value)}
                placeholder="e.g. 30 Net"
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Target Label (optional)</label>
              <Input
                value={targetLabel}
                onChange={(e) => setTargetLabel(e.target.value)}
                placeholder="e.g. Net 30"
                className="h-8 text-xs"
              />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" className="text-xs" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            size="sm"
            className="text-xs"
            onClick={handleSubmit}
            disabled={!sourceCode.trim() || createRule.isPending}
          >
            {createRule.isPending ? 'Adding...' : 'Add Rule'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
