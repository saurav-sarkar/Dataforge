import { useState, useMemo, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Play, Square, RotateCcw, Loader2, CheckCircle2, XCircle,
  AlertTriangle, Clock, ArrowLeft, Eye, Truck, Layers, Code2,
} from 'lucide-react'
import OracleDataGrid from '@/components/OracleDataGrid'
import { usePipelineFilters } from '@/hooks/usePipelineFilters'
import { toast } from 'sonner'
import { projectsApi, oracleFusionApi, loadTablesApi } from '@/lib/project-api'
import type { ProjectResponse, OracleFusionEndpointResponse, LoadTableDefinitionResponse } from '@/lib/project-types'
import {
  loadExecutionApi,
  type LoadExecutionItem,
  type LoadDetailItem,
  type PayloadPreviewResponse,
  type RecordSelection,
} from '@/lib/load-execution-api'
import LoadOrchestrationPanel from '@/components/loading/LoadOrchestrationPanel'
import LoadRecordSelector from '@/components/loading/LoadRecordSelector'

// ─── Status helpers ──────────────────────────────────────────────────────────

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-slate-500/15 text-slate-400',
  queued: 'bg-blue-500/15 text-blue-400',
  running: 'bg-amber-500/15 text-amber-400',
  completed: 'bg-emerald-500/15 text-emerald-400',
  completed_with_errors: 'bg-orange-500/15 text-orange-400',
  failed: 'bg-red-500/15 text-red-400',
  cancelled: 'bg-zinc-500/15 text-zinc-400',
}

const STATUS_ICONS: Record<string, React.ElementType> = {
  pending: Clock,
  queued: Clock,
  running: Loader2,
  completed: CheckCircle2,
  completed_with_errors: AlertTriangle,
  failed: XCircle,
  cancelled: Square,
}

function StatusBadge({ status }: { status: string }) {
  const Icon = STATUS_ICONS[status] || Clock
  return (
    <Badge variant="outline" className={`${STATUS_COLORS[status] || ''} gap-1`}>
      <Icon className={`w-3 h-3 ${status === 'running' ? 'animate-spin' : ''}`} />
      {status.replace(/_/g, ' ')}
    </Badge>
  )
}

// ─── Main Component ──────────────────────────────────────────────────────────

export default function LoadExecutionPage() {
  const queryClient = useQueryClient()
  const { projectId: pipelineProjectId, entityTypeId: pipelineEntityTypeId } = usePipelineFilters()
  const [selectedProjectId, setSelectedProjectId] = useState<string>(pipelineProjectId ?? '')
  const [selectedEndpointId, setSelectedEndpointId] = useState<string>('')
  const [selectedLoadTableId, setSelectedLoadTableId] = useState<string>('')
  const [executionMode, setExecutionMode] = useState<'serial' | 'parallel'>('serial')
  const [batchSize] = useState(50)
  const [viewingExecution, setViewingExecution] = useState<string | null>(null)
  const [detailFilter, setDetailFilter] = useState<string>('')
  const [previewOpen, setPreviewOpen] = useState(false)
  const [previewData, setPreviewData] = useState<PayloadPreviewResponse | null>(null)
  const [recordSelection, setRecordSelection] = useState<RecordSelection | null>(null)

  // Sync project from pipeline context when it changes
  useEffect(() => {
    if (pipelineProjectId && pipelineProjectId !== selectedProjectId) {
      setSelectedProjectId(pipelineProjectId)
      setSelectedEndpointId('')
      setSelectedLoadTableId('')
    }
  }, [pipelineProjectId]) // eslint-disable-line react-hooks/exhaustive-deps

  // ─── Data Queries ────────────────────────────────────────────────────

  const { data: projectsResp } = useQuery({
    queryKey: ['projects-list'],
    queryFn: () => projectsApi.list(),
  })
  const projects: ProjectResponse[] = projectsResp?.items ?? []

  const { data: allEndpoints = [] } = useQuery({
    queryKey: ['oracle-endpoints', selectedProjectId],
    queryFn: () => oracleFusionApi.listEndpoints({ project_id: selectedProjectId }),
    enabled: !!selectedProjectId,
  })
  const endpoints = useMemo(
    () => pipelineEntityTypeId
      ? allEndpoints.filter((e: OracleFusionEndpointResponse) => e.entity_type_id === pipelineEntityTypeId)
      : allEndpoints,
    [allEndpoints, pipelineEntityTypeId],
  )

  const { data: loadTablesResp } = useQuery({
    queryKey: ['load-tables', selectedProjectId],
    queryFn: () => loadTablesApi.list({ project_id: selectedProjectId }),
    enabled: !!selectedProjectId,
  })
  const loadTables: LoadTableDefinitionResponse[] = loadTablesResp?.items ?? (loadTablesResp as unknown as LoadTableDefinitionResponse[]) ?? []

  const { data: executionsResp, refetch: refetchExecutions } = useQuery({
    queryKey: ['load-executions', selectedProjectId],
    queryFn: () => loadExecutionApi.list({ project_id: selectedProjectId || undefined, limit: 50 }),
    enabled: !!selectedProjectId,
    refetchInterval: 5000,
  })
  const executions: LoadExecutionItem[] = executionsResp?.items ?? []

  // ─── Execution Detail View ───────────────────────────────────────────

  const { data: executionProgress } = useQuery({
    queryKey: ['load-execution-progress', viewingExecution],
    queryFn: () => loadExecutionApi.progress(viewingExecution!),
    enabled: !!viewingExecution,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'running' || status === 'queued' ? 2000 : false
    },
  })

  const { data: detailsResp } = useQuery({
    queryKey: ['load-execution-details', viewingExecution, detailFilter],
    queryFn: () => loadExecutionApi.details(viewingExecution!, {
      load_status: detailFilter || undefined,
      limit: 200,
    }),
    enabled: !!viewingExecution,
  })
  const details: LoadDetailItem[] = detailsResp?.items ?? []

  // ─── Mutations ───────────────────────────────────────────────────────

  const buildRecordFilter = () => {
    if (!recordSelection) return undefined
    if (recordSelection.mode === 'selected' && recordSelection.recordIds?.length) {
      return { src_ids: recordSelection.recordIds, load_status: 'pending' }
    }
    if (recordSelection.mode === 'limit' && recordSelection.limit) {
      return { limit: recordSelection.limit, load_status: 'pending' }
    }
    return undefined
  }

  const createMutation = useMutation({
    mutationFn: () =>
      loadExecutionApi.create({
        endpoint_id: selectedEndpointId,
        load_table_id: selectedLoadTableId,
        project_id: selectedProjectId,
        execution_mode: executionMode,
        batch_size: batchSize,
        record_filter: buildRecordFilter(),
      }),
    onSuccess: (resp) => {
      toast.success(`Load execution queued — ${resp.total_records ?? 0} records`)
      void refetchExecutions()
    },
    onError: (err: Error) => toast.error(err.message),
  })

  const dryRunMutation = useMutation({
    mutationFn: () =>
      loadExecutionApi.create({
        endpoint_id: selectedEndpointId,
        load_table_id: selectedLoadTableId,
        project_id: selectedProjectId,
        execution_mode: executionMode,
        batch_size: batchSize,
        dry_run: true,
        record_filter: buildRecordFilter(),
      }),
    onSuccess: (resp) => {
      toast.success(`Dry run queued — ${resp.total_records ?? 0} records`)
      void refetchExecutions()
    },
    onError: (err: Error) => toast.error(err.message),
  })

  const cancelMutation = useMutation({
    mutationFn: (id: string) => loadExecutionApi.cancel(id, 'Cancelled by user'),
    onSuccess: () => {
      toast.success('Execution cancelled')
      void refetchExecutions()
      void queryClient.invalidateQueries({ queryKey: ['load-execution-progress'] })
    },
    onError: (err: Error) => toast.error(err.message),
  })

  const retryMutation = useMutation({
    mutationFn: (id: string) => loadExecutionApi.retryFailed(id, 3, executionMode),
    onSuccess: (resp) => {
      toast.success(`Retry execution queued — ${resp.total_records ?? 0} records`)
      void refetchExecutions()
    },
    onError: (err: Error) => toast.error(err.message),
  })

  const previewMutation = useMutation({
    mutationFn: () => loadExecutionApi.previewPayload(selectedEndpointId, selectedLoadTableId, 3),
    onSuccess: (data) => {
      setPreviewData(data)
      setPreviewOpen(true)
    },
    onError: (err: Error) => toast.error(`Preview failed: ${err.message}`),
  })

  // ─── Helpers ─────────────────────────────────────────────────────────

  const endpointName = (id: string) =>
    endpoints.find((e: OracleFusionEndpointResponse) => e.id === id)?.endpoint_name ?? id.slice(0, 8)

  const canExecute = selectedEndpointId && selectedLoadTableId && selectedProjectId

  // ─── Detail View ─────────────────────────────────────────────────────

  if (viewingExecution && executionProgress) {
    const p = executionProgress
    const total = p.total_records ?? 0
    const pct = p.progress_percent ?? 0
    const isActive = p.status === 'running' || p.status === 'queued'
    const hasFailed = (p.records_failed ?? 0) > 0

    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => setViewingExecution(null)}>
            <ArrowLeft className="w-4 h-4 mr-1" /> Back
          </Button>
          <h2 className="text-lg font-semibold">Execution Detail</h2>
          <StatusBadge status={p.status} />
        </div>

        {/* Progress Card */}
        <Card>
          <CardContent className="pt-5 space-y-4">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Progress</span>
              <span className="font-medium">{p.records_processed} / {total}</span>
            </div>
            <Progress value={pct} className="h-2" />

            <div className="grid grid-cols-4 gap-4 text-center">
              <Stat label="Succeeded" value={p.records_succeeded} color="text-emerald-500" />
              <Stat label="Failed" value={p.records_failed} color="text-red-500" />
              <Stat label="Skipped" value={p.records_skipped} color="text-amber-500" />
              <Stat label="Total" value={total} color="text-foreground" />
            </div>

            <div className="flex gap-2 pt-2">
              {isActive && (
                <Button variant="destructive" size="sm" onClick={() => cancelMutation.mutate(viewingExecution)}>
                  <Square className="w-3 h-3 mr-1" /> Cancel
                </Button>
              )}
              {!isActive && hasFailed && (
                <Button variant="outline" size="sm" onClick={() => retryMutation.mutate(viewingExecution)}>
                  <RotateCcw className="w-3 h-3 mr-1" /> Retry Failed
                </Button>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Details Grid */}
        <Card>
          <CardContent className="pt-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold">Record Details</h3>
              <Select value={detailFilter || '__all__'} onValueChange={(v) => setDetailFilter(v === '__all__' ? '' : v)}>
                <SelectTrigger className="w-[160px] h-8 text-xs">
                  <SelectValue placeholder="All statuses" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__all__">All</SelectItem>
                  <SelectItem value="success">Success</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <OracleDataGrid
              rows={details.map(d => ({
                id: d.id,
                source_record_id: d.source_record_id ?? '—',
                load_status: d.load_status,
                response_status_code: d.response_status_code ?? '—',
                oracle_ids: d.oracle_ids_captured ? Object.values(d.oracle_ids_captured).join(', ') : '—',
                processing_time_ms: d.processing_time_ms ?? '—',
                error_message: d.error_message ?? '—',
                retry_count: d.retry_count,
                created_at: d.created_at,
                _raw: d,
              }))}
              columns={['source_record_id', 'load_status', 'response_status_code', 'oracle_ids', 'processing_time_ms', 'error_message', 'retry_count', 'created_at']}
              totalRows={details.length}
              defaultPageSize={100}
            />
          </CardContent>
        </Card>
      </div>
    )
  }

  // ─── Main List View ──────────────────────────────────────────────────

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-blue-500/15 flex items-center justify-center">
          <Truck className="w-5 h-5 text-blue-500" />
        </div>
        <div>
          <h1 className="text-xl font-bold">Load Orchestration</h1>
          <p className="text-xs text-muted-foreground">POST load table rows to Oracle Fusion and capture responses</p>
        </div>
      </div>

      {/* Tab switcher */}
      <Tabs defaultValue="single">
        <TabsList>
          <TabsTrigger value="single" className="gap-1.5 text-xs">
            <Play className="w-3.5 h-3.5" /> Single Entity
          </TabsTrigger>
          <TabsTrigger value="orchestrated" className="gap-1.5 text-xs">
            <Layers className="w-3.5 h-3.5" /> Orchestrated Sequence
          </TabsTrigger>
        </TabsList>

        <TabsContent value="orchestrated" className="mt-4">
          {selectedProjectId ? (
            <LoadOrchestrationPanel projectId={selectedProjectId} />
          ) : (
            <Card>
              <CardContent className="py-12 text-center text-sm text-muted-foreground">
                Select a project to view orchestrated load sequence
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="single" className="mt-4 space-y-5">

      {/* Configuration Card */}
      <Card>
        <CardContent className="pt-5">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {/* Project */}
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Project</label>
              <Select value={selectedProjectId} onValueChange={(v) => { setSelectedProjectId(v); setSelectedEndpointId(''); setSelectedLoadTableId('') }}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue placeholder="Select project" />
                </SelectTrigger>
                <SelectContent>
                  {projects.map((p: ProjectResponse) => (
                    <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Endpoint */}
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Oracle Endpoint</label>
              <Select value={selectedEndpointId} onValueChange={setSelectedEndpointId} disabled={!selectedProjectId}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue placeholder="Select endpoint" />
                </SelectTrigger>
                <SelectContent>
                  {(endpoints as OracleFusionEndpointResponse[]).map((e: OracleFusionEndpointResponse) => (
                    <SelectItem key={e.id} value={e.id}>{e.endpoint_name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Load Table */}
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Load Table</label>
              <Select value={selectedLoadTableId} onValueChange={setSelectedLoadTableId} disabled={!selectedProjectId}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue placeholder="Select load table" />
                </SelectTrigger>
                <SelectContent>
                  {loadTables.map((lt: LoadTableDefinitionResponse) => (
                    <SelectItem key={lt.id} value={lt.id}>{lt.table_name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Mode */}
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Mode</label>
              <Select value={executionMode} onValueChange={(v) => setExecutionMode(v as 'serial' | 'parallel')}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="serial">Serial</SelectItem>
                  <SelectItem value="parallel">Parallel</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="flex items-center gap-2 mt-4">
            <Button
              size="sm"
              disabled={!canExecute || createMutation.isPending}
              onClick={() => createMutation.mutate()}
            >
              {createMutation.isPending ? <Loader2 className="w-3 h-3 mr-1 animate-spin" /> : <Play className="w-3 h-3 mr-1" />}
              {recordSelection?.mode === 'selected'
                ? `Execute Selected (${recordSelection.selectedCount})`
                : recordSelection?.mode === 'limit'
                  ? `Execute First ${recordSelection.limit}`
                  : 'Execute All Pending'
              }
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!canExecute || dryRunMutation.isPending}
              onClick={() => dryRunMutation.mutate()}
            >
              {dryRunMutation.isPending ? <Loader2 className="w-3 h-3 mr-1 animate-spin" /> : <Eye className="w-3 h-3 mr-1" />}
              Dry Run
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!canExecute || previewMutation.isPending}
              onClick={() => previewMutation.mutate()}
            >
              {previewMutation.isPending ? <Loader2 className="w-3 h-3 mr-1 animate-spin" /> : <Code2 className="w-3 h-3 mr-1" />}
              Preview Payload
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Record Selector */}
      {selectedLoadTableId && (
        <LoadRecordSelector
          loadTableId={selectedLoadTableId}
          onSelectionChange={setRecordSelection}
          disabled={createMutation.isPending || dryRunMutation.isPending}
        />
      )}

      {/* Execution History */}
      <Card>
        <CardContent className="pt-5">
          <h3 className="text-sm font-semibold mb-3">Execution History</h3>

          {executions.length === 0 ? (
            <p className="text-sm text-muted-foreground py-8 text-center">
              {selectedProjectId ? 'No load executions yet. Select an endpoint and load table to start.' : 'Select a project to view executions.'}
            </p>
          ) : (
            <div className="space-y-2">
              {executions.map(ex => {
                const total = ex.total_records ?? 0
                const processed = ex.records_processed ?? 0
                const pct = total > 0 ? (processed / total) * 100 : 0
                const isActive = ex.status === 'running' || ex.status === 'queued'
                const hasFailed = (ex.records_failed ?? 0) > 0

                return (
                  <div
                    key={ex.id}
                    className="flex items-center gap-3 p-3 rounded-lg border border-border/60 hover:bg-muted/30 transition-colors"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-sm font-medium truncate">{endpointName(ex.endpoint_id)}</span>
                        <StatusBadge status={ex.status} />
                      </div>
                      <div className="flex items-center gap-3 text-xs text-muted-foreground">
                        <span>{processed}/{total} records</span>
                        {ex.records_succeeded > 0 && <span className="text-emerald-500">{ex.records_succeeded} ok</span>}
                        {ex.records_failed > 0 && <span className="text-red-500">{ex.records_failed} failed</span>}
                        {ex.duration_seconds != null && <span>{ex.duration_seconds}s</span>}
                        <span>{new Date(ex.created_at).toLocaleString()}</span>
                      </div>
                      {isActive && <Progress value={pct} className="h-1 mt-1.5" />}
                    </div>

                    <div className="flex gap-1.5 flex-shrink-0">
                      <Button variant="ghost" size="sm" className="h-7 px-2 text-xs" onClick={() => setViewingExecution(ex.id)}>
                        <Eye className="w-3 h-3 mr-1" /> View
                      </Button>
                      {isActive && (
                        <Button variant="ghost" size="sm" className="h-7 px-2 text-xs text-red-500" onClick={() => cancelMutation.mutate(ex.id)}>
                          <Square className="w-3 h-3 mr-1" /> Cancel
                        </Button>
                      )}
                      {!isActive && hasFailed && (
                        <Button variant="ghost" size="sm" className="h-7 px-2 text-xs" onClick={() => retryMutation.mutate(ex.id)}>
                          <RotateCcw className="w-3 h-3 mr-1" /> Retry
                        </Button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </CardContent>
      </Card>

        </TabsContent>
      </Tabs>

      {/* Payload Preview Dialog */}
      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-3xl max-h-[80vh]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Code2 className="w-4 h-4" /> Payload Preview
            </DialogTitle>
          </DialogHeader>
          {previewData && (
            <div className="space-y-3">
              <div className="flex items-center gap-3 text-xs text-muted-foreground">
                <Badge variant="outline">{previewData.endpoint_code}</Badge>
                <span>{previewData.endpoint_name}</span>
                <span className="font-mono text-[10px]">{previewData.post_url}</span>
              </div>
              {previewData.sample_count === 0 ? (
                <p className="text-sm text-muted-foreground text-center py-8">
                  {previewData.message || 'No pending rows to preview'}
                </p>
              ) : (
                <ScrollArea className="h-[55vh]">
                  <div className="space-y-4">
                    {previewData.payloads.map((p, i) => (
                      <div key={i} className="space-y-1.5">
                        <div className="flex items-center gap-2 text-xs">
                          <Badge variant="outline" className="text-[9px]">Record {i + 1}</Badge>
                          <span className="text-muted-foreground">{p.field_count} fields</span>
                          {p.children.map(c => (
                            <Badge key={c.endpoint_code} variant="outline" className="text-[9px] text-violet-400 border-violet-400/30">
                              {c.resource_name}: {c.count}
                            </Badge>
                          ))}
                        </div>
                        <pre className="bg-muted/50 rounded-md p-3 text-xs overflow-x-auto font-mono leading-relaxed">
                          {JSON.stringify(p.payload, null, 2)}
                        </pre>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

// ─── Small stat component ────────────────────────────────────────────────────

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className={`text-lg font-bold ${color}`}>{value}</div>
      <div className="text-[10px] text-muted-foreground uppercase tracking-wide">{label}</div>
    </div>
  )
}
