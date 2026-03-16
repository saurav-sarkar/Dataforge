import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Play, XCircle, Eye, Clock, CheckCircle2, AlertTriangle, Loader2, Ban
} from 'lucide-react'
import type { DiscoveryRun } from '../../lib/oracle-discovery-api'

const statusConfig: Record<string, { label: string; color: string; icon: React.ElementType }> = {
  pending: { label: 'Pending', color: 'bg-amber-500/15 text-amber-400 border-amber-500/20', icon: Clock },
  in_progress: { label: 'Running', color: 'bg-blue-500/15 text-blue-400 border-blue-500/20', icon: Loader2 },
  completed: { label: 'Completed', color: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20', icon: CheckCircle2 },
  failed: { label: 'Failed', color: 'bg-red-500/15 text-red-400 border-red-500/20', icon: AlertTriangle },
  cancelled: { label: 'Cancelled', color: 'bg-muted text-muted-foreground border-border', icon: Ban },
}

function formatDuration(seconds: number | null): string {
  if (!seconds) return '—'
  if (seconds < 60) return `${Math.round(seconds)}s`
  return `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString(undefined, {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

interface Props {
  runs: DiscoveryRun[]
  isLoading: boolean
  onViewRun: (runId: string) => void
  onCancelRun: (runId: string) => void
}

export default function DiscoveryRunList({ runs, isLoading, onViewRun, onCancelRun }: Props) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map(i => (
          <Card key={i} className="bg-card border-border">
            <CardContent className="p-4">
              <Skeleton className="h-16 w-full" />
            </CardContent>
          </Card>
        ))}
      </div>
    )
  }

  if (runs.length === 0) {
    return (
      <Card className="bg-card border-border">
        <CardContent className="p-8 text-center">
          <Play className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No discovery runs yet. Start a new discovery to scan Oracle Fusion endpoints.</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {runs.map(run => {
        const cfg = statusConfig[run.status] || statusConfig.pending
        const StatusIcon = cfg.icon
        const isRunning = run.status === 'pending' || run.status === 'in_progress'

        return (
          <Card key={run.id} className="bg-card border-border hover:border-primary/30 transition-colors">
            <CardContent className="p-4">
              <div className="flex items-center gap-4">
                {/* Status icon */}
                <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${cfg.color.split(' ')[0]}`}>
                  <StatusIcon className={`w-4 h-4 ${cfg.color.split(' ')[1]} ${run.status === 'in_progress' ? 'animate-spin' : ''}`} />
                </div>

                {/* Run info */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-foreground truncate">
                      {run.discovery_type.toUpperCase()} Discovery
                    </span>
                    <Badge variant="outline" className={`text-[10px] ${cfg.color}`}>
                      {cfg.label}
                    </Badge>
                    {run.progress_pct > 0 && run.progress_pct < 100 && (
                      <span className="text-[11px] text-muted-foreground">{Math.round(run.progress_pct)}%</span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mt-0.5 truncate">
                    {run.pod_base_url} · {run.auth_type}
                    {run.rest_version && ` · v${run.rest_version}`}
                    {' · '}{formatDate(run.started_at || run.created_at)}
                  </p>
                </div>

                {/* Progress bar (while running) */}
                {isRunning && (
                  <div className="w-28">
                    <Progress value={run.progress_pct} className="h-1.5" />
                  </div>
                )}

                {/* Metrics */}
                {run.status === 'completed' && (
                  <div className="flex items-center gap-3 text-[11px]">
                    <span className="text-emerald-400">{run.new_resources} new</span>
                    <span className="text-blue-400">{run.updated_resources} updated</span>
                    <span className="text-muted-foreground">{run.unchanged_resources} unchanged</span>
                    {run.deprecated_resources > 0 && (
                      <span className="text-amber-400">{run.deprecated_resources} deprecated</span>
                    )}
                    {run.errors_count > 0 && (
                      <span className="text-red-400">{run.errors_count} errors</span>
                    )}
                    <span className="text-muted-foreground">{formatDuration(run.duration_seconds)}</span>
                  </div>
                )}

                {/* Actions */}
                <div className="flex items-center gap-1">
                  {isRunning && (
                    <Button variant="ghost" size="sm" className="gap-1 text-xs text-red-400 hover:text-red-300"
                      onClick={() => onCancelRun(run.id)}>
                      <XCircle className="w-3.5 h-3.5" /> Cancel
                    </Button>
                  )}
                  <Button variant="ghost" size="sm" className="gap-1 text-xs"
                    onClick={() => onViewRun(run.id)}>
                    <Eye className="w-3.5 h-3.5" /> View
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        )
      })}
    </div>
  )
}
