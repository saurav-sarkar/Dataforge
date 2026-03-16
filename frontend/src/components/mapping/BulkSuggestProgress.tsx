// ═══════════════════════════════════════════════════════════
// BulkSuggestProgress — Inline progress for async Celery bulk-suggest task
// ═══════════════════════════════════════════════════════════

import { useEffect } from 'react'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Loader2, CheckCircle2, AlertTriangle } from 'lucide-react'
import { useBulkSuggestStatus } from '@/hooks/useAIMappingSuggestions'

interface BulkSuggestProgressProps {
  mappingId: string
  taskId: string
  onComplete: () => void
  onError: (error: string) => void
}

const STATE_BADGES: Record<string, { label: string; color: string }> = {
  PENDING: { label: 'Queued', color: 'bg-slate-500/15 text-slate-400 border-slate-500/20' },
  STARTED: { label: 'Running', color: 'bg-blue-500/15 text-blue-400 border-blue-500/20' },
  PROGRESS: { label: 'Running', color: 'bg-blue-500/15 text-blue-400 border-blue-500/20' },
  SUCCESS: { label: 'Complete', color: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20' },
  FAILURE: { label: 'Failed', color: 'bg-red-500/15 text-red-400 border-red-500/20' },
}

export default function BulkSuggestProgress({
  mappingId,
  taskId,
  onComplete,
  onError,
}: BulkSuggestProgressProps) {
  const { data: status } = useBulkSuggestStatus(mappingId, taskId, true)

  const state = status?.state ?? 'PENDING'
  const badge = STATE_BADGES[state] ?? STATE_BADGES.PENDING

  useEffect(() => {
    if (state === 'SUCCESS') onComplete()
    if (state === 'FAILURE') onError(status?.error ?? 'Bulk suggest failed')
  }, [state, status?.error, onComplete, onError])

  return (
    <div className="flex items-center gap-3 px-3 py-2 rounded-lg border border-border bg-card">
      {state === 'SUCCESS' ? (
        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
      ) : state === 'FAILURE' ? (
        <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
      ) : (
        <Loader2 className="w-4 h-4 animate-spin text-blue-400 shrink-0" />
      )}

      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-medium text-foreground">Bulk AI Suggest</span>
          <Badge variant="outline" className={`text-[9px] h-4 ${badge.color}`}>
            {badge.label}
          </Badge>
        </div>
        <div className="flex items-center gap-2">
          <Progress value={status?.percent ?? 0} className="h-1.5 flex-1" />
          <span className="text-[10px] font-mono text-muted-foreground">
            {status?.current ?? 0}/{status?.total ?? 0} fields
          </span>
        </div>
      </div>
    </div>
  )
}
