// VersionHistoryTab — Version list with create, compare, rollback, baseline
import { useState } from 'react'
import {
  useMappingVersions, useCreateVersion, useBaselineVersion,
  useRollbackMapping, useCompareVersions,
} from '@/hooks/useMappingGovernance'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { GitBranch, Plus, RotateCcw, Shield, GitCompare, Loader2 } from 'lucide-react'
import type { MappingVersionInfo, VersionCompareResult } from '@/lib/schema-mapping-types'

interface VersionHistoryTabProps {
  mappingId: string | null
}

type BaselineStatus = MappingVersionInfo['baseline_status']

const STATUS_BADGE: Record<BaselineStatus, { label: string; className: string }> = {
  draft:             { label: 'Draft',      className: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300' },
  pending_approval:  { label: 'Pending',    className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300' },
  approved:          { label: 'Approved',   className: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300' },
  baselined:         { label: 'Baselined',  className: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300' },
  superseded:        { label: 'Superseded', className: 'bg-gray-100 text-gray-500 dark:bg-gray-800 dark:text-gray-500' },
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

export default function VersionHistoryTab({ mappingId }: VersionHistoryTabProps) {
  const [compareSelection, setCompareSelection] = useState<string[]>([])
  const [compareResult, setCompareResult] = useState<VersionCompareResult | null>(null)

  // Queries
  const { data: versions, isLoading } = useMappingVersions(mappingId)

  // Mutations
  const createMut = useCreateVersion(mappingId ?? '')
  const baselineMut = useBaselineVersion(mappingId ?? '')
  const rollbackMut = useRollbackMapping(mappingId ?? '')
  const compareMut = useCompareVersions()

  if (!mappingId) {
    return (
      <div className="flex flex-col items-center justify-center h-32 text-muted-foreground text-sm">
        <GitBranch className="h-8 w-8 mb-2 opacity-40" />
        Select a mapping to view version history
      </div>
    )
  }

  const toggleCompare = (versionId: string) => {
    setCompareResult(null)
    setCompareSelection((prev) => {
      if (prev.includes(versionId)) return prev.filter((id) => id !== versionId)
      if (prev.length >= 2) return [prev[1], versionId]
      return [...prev, versionId]
    })
  }

  const runCompare = () => {
    if (compareSelection.length !== 2) return
    compareMut.mutate(
      { v1: compareSelection[0], v2: compareSelection[1] },
      { onSuccess: (data) => setCompareResult(data) },
    )
  }

  return (
    <div className="flex flex-col gap-3 h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 flex-wrap">
        <Button
          size="sm"
          variant="outline"
          disabled={createMut.isPending}
          onClick={() => createMut.mutate(undefined)}
        >
          {createMut.isPending
            ? <Loader2 className="h-3.5 w-3.5 mr-1.5 animate-spin" />
            : <Plus className="h-3.5 w-3.5 mr-1.5" />}
          Create Version
        </Button>

        {compareSelection.length === 2 && (
          <Button
            size="sm"
            variant="outline"
            disabled={compareMut.isPending}
            onClick={runCompare}
          >
            {compareMut.isPending
              ? <Loader2 className="h-3.5 w-3.5 mr-1.5 animate-spin" />
              : <GitCompare className="h-3.5 w-3.5 mr-1.5" />}
            Compare Selected
          </Button>
        )}

        {compareSelection.length > 0 && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => { setCompareSelection([]); setCompareResult(null) }}
          >
            Clear Selection
          </Button>
        )}

        <span className="ml-auto text-xs text-muted-foreground">
          {versions?.length ?? 0} version{(versions?.length ?? 0) !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Compare diff result */}
      {compareResult && (
        <div className="rounded-lg border bg-muted/30 p-3 text-xs">
          <div className="font-medium mb-2 flex items-center gap-1.5">
            <GitCompare className="h-3.5 w-3.5" />
            Comparison: v{compareResult.version_1.version_number} vs v{compareResult.version_2.version_number}
          </div>
          <p className="text-muted-foreground mb-2">{compareResult.summary}</p>
          <div className="flex gap-4">
            {compareResult.added_fields.length > 0 && (
              <div>
                <span className="text-green-600 font-medium">+{compareResult.added_fields.length} added</span>
                <div className="text-muted-foreground mt-0.5">
                  {compareResult.added_fields.join(', ')}
                </div>
              </div>
            )}
            {compareResult.removed_fields.length > 0 && (
              <div>
                <span className="text-red-600 font-medium">-{compareResult.removed_fields.length} removed</span>
                <div className="text-muted-foreground mt-0.5">
                  {compareResult.removed_fields.join(', ')}
                </div>
              </div>
            )}
            {compareResult.modified_fields.length > 0 && (
              <div>
                <span className="text-amber-600 font-medium">~{compareResult.modified_fields.length} modified</span>
                <div className="text-muted-foreground mt-0.5">
                  {compareResult.modified_fields.map((f) => f.field_name).join(', ')}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Version list */}
      {isLoading ? (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
        </div>
      ) : !versions || versions.length === 0 ? (
        <div className="text-center text-sm text-muted-foreground py-8">
          No versions yet. Click "Create Version" to snapshot the current mapping.
        </div>
      ) : (
        <ScrollArea className="flex-1 -mx-1">
          <div className="flex flex-col gap-2 px-1">
            {versions.map((v) => {
              const badge = STATUS_BADGE[v.baseline_status]
              const isSelected = compareSelection.includes(v.id)
              const pct = v.total_field_count > 0
                ? Number(v.mapping_percentage).toFixed(0)
                : '0'

              return (
                <div
                  key={v.id}
                  className={`flex items-center gap-3 p-3 rounded-lg border transition-colors ${
                    isSelected ? 'border-primary bg-primary/5' : 'bg-card hover:bg-accent/30'
                  }`}
                >
                  {/* Compare checkbox */}
                  <button
                    onClick={() => toggleCompare(v.id)}
                    className={`shrink-0 h-5 w-5 rounded border-2 flex items-center justify-center text-xs transition-colors ${
                      isSelected
                        ? 'border-primary bg-primary text-primary-foreground'
                        : 'border-muted-foreground/40 hover:border-primary'
                    }`}
                    title="Select for comparison"
                  >
                    {isSelected && <GitCompare className="h-3 w-3" />}
                  </button>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-0.5">
                      <span className="text-sm font-medium">v{v.version_number}</span>
                      {v.version_label && <span className="text-xs text-muted-foreground truncate">{v.version_label}</span>}
                      <Badge className={`text-[10px] px-1.5 py-0 ${badge.className}`}>{badge.label}</Badge>
                      {v.breaking_changes && <Badge variant="destructive" className="text-[10px] px-1.5 py-0">Breaking</Badge>}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                      <span>{pct}% mapped ({v.mapped_field_count}/{v.total_field_count})</span>
                      <span>{formatDate(v.created_at)}</span>
                    </div>
                    {v.change_summary && <p className="text-xs text-muted-foreground mt-1 line-clamp-1">{v.change_summary}</p>}
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {v.baseline_status === 'approved' && (
                      <Button size="sm" variant="outline" className="h-7 text-xs text-green-700 border-green-300 hover:bg-green-50" disabled={baselineMut.isPending} onClick={() => baselineMut.mutate({ versionId: v.id })} title="Baseline this version">
                        {baselineMut.isPending ? <Loader2 className="h-3 w-3 mr-1 animate-spin" /> : <Shield className="h-3 w-3 mr-1" />}
                        Baseline
                      </Button>
                    )}
                    {(v.baseline_status === 'baselined' || v.baseline_status === 'approved') && (
                      <Button size="sm" variant="ghost" className="h-7 text-xs" disabled={rollbackMut.isPending} onClick={() => rollbackMut.mutate({ targetVersionId: v.id })} title="Rollback to this version">
                        {rollbackMut.isPending ? <Loader2 className="h-3 w-3 mr-1 animate-spin" /> : <RotateCcw className="h-3 w-3 mr-1" />}
                        Rollback
                      </Button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </ScrollArea>
      )}
    </div>
  )
}
