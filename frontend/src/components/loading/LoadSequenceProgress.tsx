/**
 * LoadSequenceProgress — Week 25
 * Real-time progress for a multi-entity load sequence.
 * Vertical timeline of entities with status indicators.
 */
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import {
  Loader2, CheckCircle2, XCircle, Clock, AlertTriangle,
  RotateCcw,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { EntityExecutionStatus, OrchestrationStatus } from '@/lib/load-orchestration-types'

interface LoadSequenceProgressProps {
  entityStatuses: EntityExecutionStatus[]
  overallStatus?: OrchestrationStatus
  onRetry?: (endpointId: string) => void
}

const STEP_CONFIG: Record<string, {
  icon: React.ElementType
  color: string
  bgColor: string
  lineColor: string
}> = {
  pending: {
    icon: Clock,
    color: 'text-slate-400',
    bgColor: 'bg-slate-500/10',
    lineColor: 'bg-slate-500/20',
  },
  running: {
    icon: Loader2,
    color: 'text-amber-400',
    bgColor: 'bg-amber-500/10',
    lineColor: 'bg-amber-500/40',
  },
  completed: {
    icon: CheckCircle2,
    color: 'text-emerald-400',
    bgColor: 'bg-emerald-500/10',
    lineColor: 'bg-emerald-500/40',
  },
  completed_with_errors: {
    icon: AlertTriangle,
    color: 'text-orange-400',
    bgColor: 'bg-orange-500/10',
    lineColor: 'bg-orange-500/40',
  },
  failed: {
    icon: XCircle,
    color: 'text-red-400',
    bgColor: 'bg-red-500/10',
    lineColor: 'bg-red-500/40',
  },
  cancelled: {
    icon: XCircle,
    color: 'text-zinc-400',
    bgColor: 'bg-zinc-500/10',
    lineColor: 'bg-zinc-500/20',
  },
}

export default function LoadSequenceProgress({
  entityStatuses,
  onRetry,
}: LoadSequenceProgressProps) {
  if (!entityStatuses.length) {
    return (
      <div className="text-center py-8 text-sm text-muted-foreground">
        No entities in sequence
      </div>
    )
  }

  return (
    <div className="space-y-0">
      {entityStatuses.map((entity, i) => {
        const cfg = STEP_CONFIG[entity.status] ?? STEP_CONFIG.pending
        const Icon = cfg.icon
        const isLast = i === entityStatuses.length - 1
        const isActive = entity.status === 'running'

        return (
          <div key={entity.endpoint_id} className="flex gap-3">
            {/* Timeline dot + line */}
            <div className="flex flex-col items-center">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${cfg.bgColor}`}>
                <Icon className={`w-4 h-4 ${cfg.color} ${isActive ? 'animate-spin' : ''}`} />
              </div>
              {!isLast && (
                <div className={`w-0.5 flex-1 min-h-[24px] ${cfg.lineColor}`} />
              )}
            </div>

            {/* Entity detail */}
            <div className={`flex-1 pb-4 ${isActive ? 'bg-amber-500/5 -mx-2 px-2 rounded-lg' : ''}`}>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-sm font-medium">{entity.endpoint_name}</span>
                <Badge variant="outline" className={`text-[9px] ${cfg.color}`}>
                  {entity.status.replace(/_/g, ' ')}
                </Badge>
              </div>

              {/* Progress bar for active step */}
              {isActive && (() => {
                const processed = entity.records_processed ?? 0
                const total = entity.total_records ?? 0
                const pct = total > 0 ? (processed / total) * 100 : 0
                return (
                  <div className="mb-1.5">
                    <Progress value={pct} className="h-1.5" />
                    <div className="flex justify-between text-[10px] text-muted-foreground mt-0.5">
                      <span>{processed} / {total} records</span>
                      <span>{pct.toFixed(0)}%</span>
                    </div>
                  </div>
                )
              })()}

              {/* Completed stats */}
              {(entity.status === 'completed' || entity.status === 'completed_with_errors') && (
                <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
                  <span className="text-emerald-400">{entity.records_succeeded ?? 0} ok</span>
                  {(entity.records_failed ?? 0) > 0 && (
                    <span className="text-red-400">{entity.records_failed} failed</span>
                  )}
                  {entity.completed_at && entity.started_at && (
                    <span>
                      {((new Date(entity.completed_at).getTime() - new Date(entity.started_at).getTime()) / 1000).toFixed(1)}s
                    </span>
                  )}
                </div>
              )}

              {/* Failed: show error + retry */}
              {entity.status === 'failed' && (
                <div className="flex items-center gap-2 text-[11px]">
                  <span className="text-red-400 truncate">{entity.error_message || 'Execution failed'}</span>
                  {onRetry && (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-5 px-1.5 text-[10px]"
                      onClick={() => onRetry(entity.endpoint_id)}
                    >
                      <RotateCcw className="w-3 h-3 mr-0.5" /> Retry
                    </Button>
                  )}
                </div>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
