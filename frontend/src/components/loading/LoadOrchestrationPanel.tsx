/**
 * LoadOrchestrationPanel — Week 25
 * Main orchestration component showing entity-wise load sequence
 * with dependency tree and approval gates.
 */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Play, Loader2, AlertTriangle, Layers, RefreshCcw,
} from 'lucide-react'
import { toast } from 'sonner'
import { apiFetch } from '@/lib/api'
import { loadExecutionApi } from '@/lib/load-execution-api'
import type {
  LoadSequenceResponse,
  LoadOrchestrationRequest,
  LoadOrchestrationResponse,
  OrchestrationStatusResponse,
} from '@/lib/load-orchestration-types'
import EntityLoadCard from './EntityLoadCard'
import LoadSequenceProgress from './LoadSequenceProgress'

interface LoadOrchestrationPanelProps {
  projectId: string
}

// ─── API Calls ────────────────────────────────────────────

const orchestrationApi = {
  getSequence(projectId: string): Promise<LoadSequenceResponse> {
    return apiFetch(`/load-orchestrations/sequence`, { params: { project_id: projectId } })
  },
  start(req: LoadOrchestrationRequest): Promise<LoadOrchestrationResponse> {
    return apiFetch('/load-orchestrations', { method: 'POST', body: req })
  },
  status(id: string): Promise<OrchestrationStatusResponse> {
    return apiFetch(`/load-orchestrations/${id}/status`)
  },
  cancel(id: string): Promise<void> {
    return apiFetch(`/load-orchestrations/${id}/cancel`, { method: 'POST' })
  },
}

export default function LoadOrchestrationPanel({ projectId }: LoadOrchestrationPanelProps) {
  const queryClient = useQueryClient()
  const [activeOrchestrationId, setActiveOrchestrationId] = useState<string | null>(null)

  // Fetch entity load sequence
  const { data: sequence, isLoading: seqLoading } = useQuery({
    queryKey: ['load-orchestration', 'sequence', projectId],
    queryFn: () => orchestrationApi.getSequence(projectId),
    enabled: !!projectId,
  })

  // Poll orchestration status if active
  const { data: orchStatus } = useQuery({
    queryKey: ['load-orchestration', 'status', activeOrchestrationId],
    queryFn: () => orchestrationApi.status(activeOrchestrationId!),
    enabled: !!activeOrchestrationId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'running' || status === 'pending' ? 3000 : false
    },
  })

  // Start orchestration mutation
  const startMutation = useMutation({
    mutationFn: (req: LoadOrchestrationRequest) => orchestrationApi.start(req),
    onSuccess: (data) => {
      setActiveOrchestrationId(data.orchestration_id)
      toast.success(`Orchestration started — ${data.total_entities} entities`)
    },
    onError: (err: Error) => toast.error(err.message),
  })

  // Single-entity execution mutation
  const singleEntityMutation = useMutation({
    mutationFn: (entity: { endpoint_id: string; load_table_id: string | null }) => {
      if (!entity.load_table_id) throw new Error('No load table configured for this entity')
      return loadExecutionApi.create({
        endpoint_id: entity.endpoint_id,
        load_table_id: entity.load_table_id,
        project_id: projectId,
        execution_mode: 'serial',
        batch_size: 50,
      })
    },
    onSuccess: (data) => {
      toast.success(`Load execution started — ${data.total_records ?? 0} records`)
      queryClient.invalidateQueries({ queryKey: ['load-orchestration', 'sequence', projectId] })
    },
    onError: (err: Error) => toast.error(err.message),
  })

  // Retry failed entity mutation
  const retryEntityMutation = useMutation({
    mutationFn: (entity: { endpoint_id: string; load_table_id: string | null }) => {
      if (!entity.load_table_id) throw new Error('No load table configured for this entity')
      return loadExecutionApi.create({
        endpoint_id: entity.endpoint_id,
        load_table_id: entity.load_table_id,
        project_id: projectId,
        execution_mode: 'serial',
        batch_size: 50,
      })
    },
    onSuccess: (data) => {
      toast.success(`Retry execution started — ${data.total_records ?? 0} records`)
      queryClient.invalidateQueries({ queryKey: ['load-orchestration'] })
    },
    onError: (err: Error) => toast.error(err.message),
  })

  const handleStartSequence = () => {
    startMutation.mutate({
      project_id: projectId,
      execution_mode: 'serial',
      batch_size: 50,
    })
  }

  // Count prerequisites
  const entities = sequence?.entities ?? []
  const readyCount = entities.filter(e => e.mapping_approved && e.sign_off_status === 'APPROVED').length
  const blockedCount = entities.length - readyCount

  if (seqLoading) {
    return (
      <div className="flex items-center justify-center py-12 gap-2 text-sm text-muted-foreground">
        <Loader2 className="w-4 h-4 animate-spin" /> Loading entity sequence...
      </div>
    )
  }

  if (!entities.length) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <Layers className="w-10 h-10 mx-auto mb-3 text-muted-foreground/30" />
          <p className="text-sm text-muted-foreground">
            No Oracle Fusion endpoints configured for this project.
          </p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Add endpoints in the Oracle Fusion configuration to enable load orchestration.
          </p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold">Entity Load Sequence</h3>
          <p className="text-xs text-muted-foreground">
            {entities.length} entities · {readyCount} ready · {blockedCount} blocked
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="text-xs gap-1"
            onClick={() => queryClient.invalidateQueries({
              queryKey: ['load-orchestration', 'sequence', projectId],
            })}
          >
            <RefreshCcw className="w-3 h-3" /> Refresh
          </Button>
          <Button
            size="sm"
            className="text-xs gap-1.5"
            disabled={readyCount === 0 || startMutation.isPending || !!activeOrchestrationId}
            onClick={handleStartSequence}
          >
            {startMutation.isPending ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Play className="w-3 h-3" />
            )}
            Execute Sequence
          </Button>
        </div>
      </div>

      {/* Blocked warning */}
      {blockedCount > 0 && (
        <div className="flex items-center gap-2 px-3 py-2 rounded-md bg-amber-500/5 border border-amber-500/10 text-xs text-amber-400">
          <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
          {blockedCount} {blockedCount === 1 ? 'entity has' : 'entities have'} unmet prerequisites
          (mapping approval or sign-off pending)
        </div>
      )}

      {/* Active orchestration progress */}
      {orchStatus && activeOrchestrationId && (
        <Card className="border-primary/30">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin text-primary" />
              Active Orchestration
              <Badge variant="outline" className="ml-auto text-[10px]">
                {orchStatus.completed_entities ?? 0}/{orchStatus.total_entities ?? 0} done
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <LoadSequenceProgress
              entityStatuses={orchStatus.entity_statuses ?? []}
              onRetry={(endpointId) => {
                const entity = entities.find(e => e.endpoint_id === endpointId)
                if (entity) retryEntityMutation.mutate({ endpoint_id: entity.endpoint_id, load_table_id: entity.load_table_id })
              }}
            />
          </CardContent>
        </Card>
      )}

      {/* Entity sequence list */}
      <div className="space-y-2">
        {entities.map(entity => (
          <EntityLoadCard
            key={entity.endpoint_id}
            entity={entity}
            isExecuting={singleEntityMutation.isPending}
            onExecute={() => singleEntityMutation.mutate({
              endpoint_id: entity.endpoint_id,
              load_table_id: entity.load_table_id,
            })}
          />
        ))}
      </div>
    </div>
  )
}
