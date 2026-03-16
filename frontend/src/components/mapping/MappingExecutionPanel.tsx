/**
 * MappingExecutionPanel — Week 25
 * Right-side Sheet showing execution history + active execution progress.
 */
import { useState } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle,
} from '@/components/ui/sheet'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Loader2, CheckCircle2, XCircle, AlertTriangle, Clock,
  Square, RotateCcw, History, Database,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useMappingExecutions,
  useMappingExecutionProgress,
  useMappingExecutionErrors,
  useCancelMappingExecution,
  useRetryFailedRecords,
  useResolveError,
} from '@/hooks/useMappingExecution'
import type { MappingExecutionResponse, MappingExecutionStatus } from '@/lib/mapping-execution-types'

interface MappingExecutionPanelProps {
  mappingId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

const STATUS_CONFIG: Record<string, { icon: React.ElementType; color: string }> = {
  pending: { icon: Clock, color: 'text-slate-400' },
  queued: { icon: Clock, color: 'text-blue-400' },
  running: { icon: Loader2, color: 'text-amber-400' },
  paused: { icon: Clock, color: 'text-amber-400' },
  completed: { icon: CheckCircle2, color: 'text-emerald-400' },
  completed_with_errors: { icon: AlertTriangle, color: 'text-orange-400' },
  failed: { icon: XCircle, color: 'text-red-400' },
  cancelled: { icon: Square, color: 'text-zinc-400' },
}

function StatusBadge({ status }: { status: MappingExecutionStatus }) {
  const cfg = STATUS_CONFIG[status] ?? STATUS_CONFIG.pending
  const Icon = cfg.icon
  return (
    <Badge variant="outline" className={`gap-1 ${cfg.color}`}>
      <Icon className={`w-3 h-3 ${status === 'running' ? 'animate-spin' : ''}`} />
      {status.replace(/_/g, ' ')}
    </Badge>
  )
}

export default function MappingExecutionPanel({
  mappingId,
  open,
  onOpenChange,
}: MappingExecutionPanelProps) {
  const [selectedExecId, setSelectedExecId] = useState<string | null>(null)
  const { data: executions, isLoading } = useMappingExecutions(mappingId)

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[600px] sm:max-w-[600px]">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <History className="w-4 h-4" />
            Execution History
          </SheetTitle>
        </SheetHeader>

        <div className="mt-4 h-[calc(100vh-120px)]">
          {selectedExecId ? (
            <ExecutionDetail
              executionId={selectedExecId}
              onBack={() => setSelectedExecId(null)}
            />
          ) : (
            <ScrollArea className="h-full">
              {isLoading ? (
                <div className="flex items-center justify-center py-12 gap-2 text-sm text-muted-foreground">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading...
                </div>
              ) : !executions?.items?.length ? (
                <div className="text-center py-12 text-sm text-muted-foreground">
                  No executions yet. Use the Execute button to start.
                </div>
              ) : (
                <div className="space-y-2">
                  {executions.items.map(ex => (
                    <ExecutionRow
                      key={ex.id}
                      execution={ex}
                      onClick={() => setSelectedExecId(ex.id)}
                    />
                  ))}
                </div>
              )}
            </ScrollArea>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}

function SourceIndicator({ tableName }: { tableName?: string }) {
  if (!tableName) return null
  const isTransformed = tableName.startsWith('trn_')
  return (
    <Badge variant="outline" className={`text-[9px] gap-0.5 ${isTransformed ? 'text-violet-400 border-violet-400/30' : 'text-slate-400'}`}>
      <Database className="w-2.5 h-2.5" />
      {isTransformed ? tableName.replace(/^trn_/, 'trn ') : 'raw'}
    </Badge>
  )
}

function ExecutionRow({ execution: ex, onClick }: {
  execution: MappingExecutionResponse
  onClick: () => void
}) {
  const total = ex.total_source_records ?? 0
  const isActive = ['pending', 'queued', 'running'].includes(ex.status)

  return (
    <div
      onClick={onClick}
      className="p-3 rounded-lg border border-border/60 hover:bg-muted/30 cursor-pointer transition-colors"
    >
      <div className="flex items-center gap-2 mb-1.5">
        <span className="text-xs font-medium truncate">{ex.execution_name || ex.execution_code || 'Execution'}</span>
        <StatusBadge status={ex.status} />
        <SourceIndicator tableName={ex.effective_source_table} />
      </div>
      <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
        <span>{ex.records_processed}/{total} records</span>
        {ex.records_transformed > 0 && <span className="text-emerald-400">{ex.records_transformed} ok</span>}
        {ex.records_failed > 0 && <span className="text-red-400">{ex.records_failed} failed</span>}
        <span className="ml-auto">{new Date(ex.created_at).toLocaleString()}</span>
      </div>
      {isActive && <Progress value={ex.progress_percent} className="h-1 mt-2" />}
    </div>
  )
}

function ExecutionDetail({ executionId, onBack }: {
  executionId: string
  onBack: () => void
}) {
  const { data: progress } = useMappingExecutionProgress(executionId)
  const { data: errorsResp } = useMappingExecutionErrors(executionId)
  const cancelMutation = useCancelMappingExecution()
  const retryMutation = useRetryFailedRecords()
  const resolveMutation = useResolveError()

  const p = progress
  const isActive = p && ['pending', 'queued', 'running'].includes(p.status)
  const hasFailed = (p?.records_failed ?? 0) > 0

  return (
    <div className="space-y-4">
      <Button variant="ghost" size="sm" onClick={onBack} className="text-xs gap-1">
        ← Back to list
      </Button>

      {p && (
        <>
          <div className="flex items-center gap-2">
            <StatusBadge status={p.status} />
            <SourceIndicator tableName={p.effective_source_table} />
            {p.duration_seconds != null && (
              <span className="text-xs text-muted-foreground ml-auto">{p.duration_seconds.toFixed(1)}s</span>
            )}
          </div>

          <div>
            <div className="flex justify-between text-xs text-muted-foreground mb-1">
              <span>Progress</span>
              <span>{p.records_processed} / {p.total_source_records ?? 0}</span>
            </div>
            <Progress value={p.progress_percent} className="h-2" />
          </div>

          <div className="grid grid-cols-4 gap-3 text-center">
            <StatBlock label="Transformed" value={p.records_transformed} color="text-emerald-400" />
            <StatBlock label="Failed" value={p.records_failed} color="text-red-400" />
            <StatBlock label="Skipped" value={p.records_skipped} color="text-amber-400" />
            <StatBlock label="Batch" value={`${p.current_batch}/${p.total_batches ?? '?'}`} color="text-foreground" />
          </div>

          <div className="flex gap-2">
            {isActive && (
              <Button
                variant="destructive"
                size="sm"
                className="text-xs"
                disabled={cancelMutation.isPending}
                onClick={() => {
                  cancelMutation.mutate(
                    { id: executionId, reason: 'Cancelled by user' },
                    { onSuccess: () => toast.success('Execution cancelled') },
                  )
                }}
              >
                <Square className="w-3 h-3 mr-1" /> Cancel
              </Button>
            )}
            {!isActive && hasFailed && (
              <Button
                variant="outline"
                size="sm"
                className="text-xs"
                disabled={retryMutation.isPending}
                onClick={() => {
                  retryMutation.mutate(executionId, {
                    onSuccess: () => toast.success('Retry started'),
                  })
                }}
              >
                <RotateCcw className="w-3 h-3 mr-1" /> Retry Failed
              </Button>
            )}
          </div>
        </>
      )}

      {/* Errors tab */}
      <Tabs defaultValue="errors">
        <TabsList>
          <TabsTrigger value="errors" className="text-xs gap-1">
            Errors
            {errorsResp?.unresolved_count ? (
              <Badge variant="destructive" className="text-[9px] px-1 h-4">{errorsResp.unresolved_count}</Badge>
            ) : null}
          </TabsTrigger>
        </TabsList>
        <TabsContent value="errors">
          <ScrollArea className="h-[300px]">
            {!errorsResp?.items?.length ? (
              <p className="text-xs text-muted-foreground text-center py-8">No errors</p>
            ) : (
              <div className="space-y-1.5">
                {errorsResp.items.map(err => (
                  <div
                    key={err.id}
                    className="px-3 py-2 rounded-md bg-red-500/5 border border-red-500/10 text-xs"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Badge variant="outline" className="text-[9px]">{err.error_category}</Badge>
                      <Badge variant="outline" className="text-[9px]">{err.error_severity}</Badge>
                      {err.source_field && (
                        <span className="font-mono text-muted-foreground">{err.source_field}</span>
                      )}
                      {!err.is_resolved && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-5 px-1.5 text-[10px] ml-auto"
                          disabled={resolveMutation.isPending}
                          onClick={() => {
                            resolveMutation.mutate({
                              executionId,
                              errorId: err.id,
                              req: { resolution_action: 'skipped', resolution_notes: 'Resolved from panel' },
                            })
                          }}
                        >
                          Resolve
                        </Button>
                      )}
                    </div>
                    <p className="text-red-400">{err.error_message}</p>
                    {err.source_value && (
                      <p className="text-muted-foreground mt-0.5">Value: {err.source_value}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </TabsContent>
      </Tabs>
    </div>
  )
}

function StatBlock({ label, value, color }: { label: string; value: number | string; color: string }) {
  return (
    <div>
      <div className={`text-lg font-bold ${color}`}>{value}</div>
      <div className="text-[10px] text-muted-foreground uppercase tracking-wide">{label}</div>
    </div>
  )
}
