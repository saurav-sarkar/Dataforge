/**
 * FusionReferencesPage — Manage Fusion instances, snapshots, and data extraction.
 *
 * Three-level navigation:
 *   1. Instance list — cards showing Fusion instances for the selected project
 *   2. Snapshot list — snapshots for a selected instance, with create + extract
 *   3. Snapshot detail — object-level extraction status with OracleDataGrid
 */
import { useState, useEffect, useCallback } from 'react'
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
  ArrowLeft, Cloud, Database, Play, Plus, RefreshCw, Square,
  Trash2, CheckCircle2, XCircle, Clock, Loader2, AlertTriangle,
} from 'lucide-react'
import OracleDataGrid from '@/components/OracleDataGrid'
import { useGlobalProject } from '@/hooks/useGlobalProject'
import {
  useFusionInstances,
  useFusionSnapshots,
  useCreateFusionInstance,
  useCreateFusionSnapshot,
  useDeleteFusionSnapshot,
  useFusionSnapshotObjects,
  useTriggerExtraction,
  useExtractionStatus,
  useCancelExtraction,
} from '@/hooks/useFusionReferences'
import type {
  FusionInstanceResponse,
  RefSnapshotResponse,
  RefSnapshotObjectResponse,
} from '@/lib/fusion-references-api'

// ─── Status helpers ────────────────────────────────────────────────────────

const STATUS_CONFIG: Record<string, { color: string; icon: React.ElementType; label: string }> = {
  PENDING:   { color: 'text-muted-foreground', icon: Clock,          label: 'Pending' },
  RUNNING:   { color: 'text-blue-400',         icon: Loader2,        label: 'Running' },
  SUCCESS:   { color: 'text-emerald-400',      icon: CheckCircle2,   label: 'Success' },
  PARTIAL:   { color: 'text-amber-400',        icon: AlertTriangle,  label: 'Partial' },
  FAILED:    { color: 'text-red-400',          icon: XCircle,        label: 'Failed' },
  SKIPPED:   { color: 'text-muted-foreground', icon: Clock,          label: 'Skipped' },
}

function StatusBadge({ status }: { status: string }) {
  const cfg = STATUS_CONFIG[status] ?? STATUS_CONFIG.PENDING
  const Icon = cfg.icon
  return (
    <Badge variant="outline" className={`text-[10px] gap-1 ${cfg.color}`}>
      <Icon className={`w-3 h-3 ${status === 'RUNNING' ? 'animate-spin' : ''}`} />
      {cfg.label}
    </Badge>
  )
}

// ─── Main Page ─────────────────────────────────────────────────────────────

type View = 'instances' | 'snapshots' | 'snapshot-detail'

export default function FusionReferencesPage() {
  const { projectId, project } = useGlobalProject()

  const [view, setView] = useState<View>('instances')
  const [selectedInstance, setSelectedInstance] = useState<FusionInstanceResponse | null>(null)
  const [selectedSnapshot, setSelectedSnapshot] = useState<RefSnapshotResponse | null>(null)

  // Dialogs
  const [showCreateInstance, setShowCreateInstance] = useState(false)
  const [showCreateSnapshot, setShowCreateSnapshot] = useState(false)

  // Extraction polling
  const [isExtracting, setIsExtracting] = useState(false)

  // Queries
  const { data: instancesData, isLoading: instancesLoading } = useFusionInstances(projectId)
  const instances = instancesData?.items ?? []

  const { data: snapshotsData, isLoading: snapshotsLoading, refetch: refetchSnapshots } =
    useFusionSnapshots(selectedInstance?.id)
  const snapshots = snapshotsData?.items ?? []

  const { data: objectsData, isLoading: objectsLoading, refetch: refetchObjects } =
    useFusionSnapshotObjects(selectedSnapshot?.id)
  const objects = objectsData ?? []

  // Extraction status polling
  const { data: extractionProgress } = useExtractionStatus(
    selectedSnapshot?.id,
    isExtracting,
  )

  // Stop polling when extraction finishes
  useEffect(() => {
    if (!extractionProgress) return
    if (['SUCCESS', 'PARTIAL', 'FAILED'].includes(extractionProgress.status)) {
      setIsExtracting(false)
      refetchSnapshots()
      refetchObjects()
    }
  }, [extractionProgress, refetchSnapshots, refetchObjects])

  // Mutations
  const triggerExtraction = useTriggerExtraction()
  const cancelExtraction = useCancelExtraction()
  const deleteSnapshot = useDeleteFusionSnapshot()

  const navigateToSnapshots = useCallback((instance: FusionInstanceResponse) => {
    setSelectedInstance(instance)
    setSelectedSnapshot(null)
    setIsExtracting(false)
    setView('snapshots')
  }, [])

  const navigateToDetail = useCallback((snapshot: RefSnapshotResponse) => {
    setSelectedSnapshot(snapshot)
    setIsExtracting(snapshot.status === 'RUNNING')
    setView('snapshot-detail')
  }, [])

  const navigateBack = useCallback(() => {
    if (view === 'snapshot-detail') {
      setSelectedSnapshot(null)
      setIsExtracting(false)
      setView('snapshots')
    } else if (view === 'snapshots') {
      setSelectedInstance(null)
      setView('instances')
    }
  }, [view])

  const handleExtract = useCallback(() => {
    if (!selectedSnapshot) return
    triggerExtraction.mutate(
      { snapshotId: selectedSnapshot.id },
      {
        onSuccess: () => setIsExtracting(true),
      },
    )
  }, [selectedSnapshot, triggerExtraction])

  const handleCancel = useCallback(() => {
    if (!selectedSnapshot) return
    cancelExtraction.mutate(selectedSnapshot.id, {
      onSuccess: () => {
        setIsExtracting(false)
        refetchSnapshots()
        refetchObjects()
      },
    })
  }, [selectedSnapshot, cancelExtraction, refetchSnapshots, refetchObjects])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {view !== 'instances' && (
            <Button variant="ghost" size="icon" onClick={navigateBack}>
              <ArrowLeft className="w-4 h-4" />
            </Button>
          )}
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              {view === 'instances' && 'Fusion Reference Data'}
              {view === 'snapshots' && selectedInstance?.instance_name}
              {view === 'snapshot-detail' && selectedSnapshot?.snapshot_label}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              {view === 'instances' &&
                `${instances.length} instance${instances.length !== 1 ? 's' : ''} for ${project?.project_name ?? 'project'}`}
              {view === 'snapshots' &&
                `${selectedInstance?.environment_type} - ${snapshots.length} snapshot${snapshots.length !== 1 ? 's' : ''}`}
              {view === 'snapshot-detail' && selectedSnapshot &&
                `${selectedSnapshot.snapshot_type} - ${selectedSnapshot.object_count} objects - ${(selectedSnapshot.total_rows ?? 0).toLocaleString()} rows`}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {view === 'instances' && (
            <Button size="sm" className="text-xs h-8" onClick={() => setShowCreateInstance(true)}>
              <Plus className="w-3.5 h-3.5 mr-1" /> Add Instance
            </Button>
          )}
          {view === 'snapshots' && (
            <Button size="sm" className="text-xs h-8" onClick={() => setShowCreateSnapshot(true)}>
              <Plus className="w-3.5 h-3.5 mr-1" /> New Snapshot
            </Button>
          )}
          {view === 'snapshot-detail' && selectedSnapshot && (
            <>
              {isExtracting ? (
                <Button size="sm" variant="destructive" className="text-xs h-8" onClick={handleCancel}>
                  <Square className="w-3.5 h-3.5 mr-1" /> Cancel
                </Button>
              ) : (
                <Button
                  size="sm"
                  className="text-xs h-8"
                  onClick={handleExtract}
                  disabled={triggerExtraction.isPending || !['PENDING', 'FAILED'].includes(selectedSnapshot.status)}
                >
                  <Play className="w-3.5 h-3.5 mr-1" /> Extract
                </Button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Extraction progress bar */}
      {view === 'snapshot-detail' && isExtracting && extractionProgress && (
        <ExtractionProgressBar progress={extractionProgress} />
      )}

      {/* Instance list */}
      {view === 'instances' && (
        <InstanceListView
          instances={instances}
          isLoading={instancesLoading}
          onSelect={navigateToSnapshots}
        />
      )}

      {/* Snapshot list */}
      {view === 'snapshots' && selectedInstance && (
        <SnapshotListView
          snapshots={snapshots}
          isLoading={snapshotsLoading}
          onSelect={navigateToDetail}
          onDelete={(s) =>
            deleteSnapshot.mutate(
              { id: s.id, instanceId: selectedInstance.id },
              { onSuccess: () => refetchSnapshots() },
            )
          }
        />
      )}

      {/* Snapshot detail */}
      {view === 'snapshot-detail' && selectedSnapshot && (
        <SnapshotDetailView
          objects={objects}
          isLoading={objectsLoading}
        />
      )}

      {/* Create Instance Dialog */}
      <CreateInstanceDialog
        open={showCreateInstance}
        onOpenChange={setShowCreateInstance}
        projectId={projectId}
      />

      {/* Create Snapshot Dialog */}
      {selectedInstance && (
        <CreateSnapshotDialog
          open={showCreateSnapshot}
          onOpenChange={setShowCreateSnapshot}
          instanceId={selectedInstance.id}
          onCreated={(snapshot) => {
            setShowCreateSnapshot(false)
            navigateToDetail(snapshot)
          }}
        />
      )}
    </div>
  )
}


// ─── Instance List ─────────────────────────────────────────────────────────

function InstanceListView({
  instances,
  isLoading,
  onSelect,
}: {
  instances: FusionInstanceResponse[]
  isLoading: boolean
  onSelect: (i: FusionInstanceResponse) => void
}) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-32 rounded-lg" />)}
      </div>
    )
  }

  if (instances.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
        <Cloud className="w-10 h-10 mb-3 opacity-40" />
        <p className="text-sm">No Fusion instances configured</p>
        <p className="text-xs mt-1">Add an instance to start extracting reference data</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      {instances.map(inst => (
        <button
          key={inst.id}
          onClick={() => onSelect(inst)}
          className="text-left border rounded-lg p-4 hover:bg-muted/40 transition-colors group"
        >
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-md bg-muted/60 text-blue-400">
              <Cloud className="w-4 h-4" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="font-medium text-sm group-hover:text-primary transition-colors">
                {inst.instance_name}
              </div>
              <div className="text-[11px] text-muted-foreground mt-0.5">
                {inst.instance_code}
              </div>
              {inst.pod_url && (
                <div className="text-[11px] text-muted-foreground mt-0.5 truncate">
                  {inst.pod_url}
                </div>
              )}
              <div className="flex items-center gap-2 mt-2">
                <Badge variant="outline" className="text-[10px]">
                  {inst.environment_type}
                </Badge>
                {inst.bip_service && (
                  <Badge variant="outline" className="text-[10px]">
                    {inst.bip_service}
                  </Badge>
                )}
                <Badge variant="outline" className="text-[10px]">
                  {inst.snapshot_count} snapshot{inst.snapshot_count !== 1 ? 's' : ''}
                </Badge>
              </div>
            </div>
            {!inst.dfminer_connection_id && (
              <Badge variant="outline" className="text-[10px] text-amber-400 border-amber-400/30">
                No DFMiner
              </Badge>
            )}
          </div>
        </button>
      ))}
    </div>
  )
}


// ─── Snapshot List ─────────────────────────────────────────────────────────

function SnapshotListView({
  snapshots,
  isLoading,
  onSelect,
  onDelete,
}: {
  snapshots: RefSnapshotResponse[]
  isLoading: boolean
  onSelect: (s: RefSnapshotResponse) => void
  onDelete: (s: RefSnapshotResponse) => void
}) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-20 rounded-lg" />)}
      </div>
    )
  }

  if (snapshots.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
        <Database className="w-10 h-10 mb-3 opacity-40" />
        <p className="text-sm">No snapshots yet</p>
        <p className="text-xs mt-1">Create a snapshot to start extracting Fusion reference data</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {snapshots.map(snap => (
        <div
          key={snap.id}
          className="border rounded-lg p-4 hover:bg-muted/30 transition-colors cursor-pointer flex items-center gap-4"
          onClick={() => onSelect(snap)}
        >
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-medium text-sm">{snap.snapshot_label}</span>
              <StatusBadge status={snap.status} />
              <Badge variant="outline" className="text-[10px]">{snap.snapshot_type}</Badge>
            </div>
            <div className="flex items-center gap-4 mt-1.5 text-[11px] text-muted-foreground">
              <span>{snap.object_count} objects</span>
              <span>{(snap.total_rows ?? 0).toLocaleString()} rows</span>
              {snap.extracted_by && <span>by {snap.extracted_by}</span>}
              <span>{new Date(snap.created_at).toLocaleString()}</span>
            </div>
            {snap.error_message && (
              <div className="text-[11px] text-red-400 mt-1 truncate">
                {snap.error_message}
              </div>
            )}
          </div>
          {['PENDING', 'FAILED'].includes(snap.status) && (
            <Button
              variant="ghost"
              size="icon"
              className="text-muted-foreground hover:text-red-400 shrink-0"
              onClick={(e) => { e.stopPropagation(); onDelete(snap) }}
            >
              <Trash2 className="w-3.5 h-3.5" />
            </Button>
          )}
        </div>
      ))}
    </div>
  )
}


// ─── Snapshot Detail (Object Grid) ─────────────────────────────────────────

function SnapshotDetailView({
  objects,
  isLoading,
}: {
  objects: RefSnapshotObjectResponse[]
  isLoading: boolean
}) {
  // Transform objects into grid rows
  const rows = objects.map(obj => ({
    object_name: obj.object_name,
    category: obj.object_category ?? '',
    status: obj.status,
    record_count: obj.record_count,
    target_table: obj.target_table ?? '',
    started_at: obj.started_at ? new Date(obj.started_at).toLocaleTimeString() : '',
    completed_at: obj.completed_at ? new Date(obj.completed_at).toLocaleTimeString() : '',
    error_message: obj.error_message ?? '',
    bip_sql_hash: obj.bip_sql_hash ?? '',
  }))

  // Summary stats
  const succeeded = objects.filter(o => o.status === 'SUCCESS').length
  const failed = objects.filter(o => o.status === 'FAILED').length
  const running = objects.filter(o => o.status === 'RUNNING').length
  const pending = objects.filter(o => o.status === 'PENDING').length

  return (
    <div className="space-y-3">
      {/* Stats row */}
      <div className="flex items-center gap-4 text-xs">
        {succeeded > 0 && (
          <span className="flex items-center gap-1 text-emerald-400">
            <CheckCircle2 className="w-3.5 h-3.5" /> {succeeded} succeeded
          </span>
        )}
        {failed > 0 && (
          <span className="flex items-center gap-1 text-red-400">
            <XCircle className="w-3.5 h-3.5" /> {failed} failed
          </span>
        )}
        {running > 0 && (
          <span className="flex items-center gap-1 text-blue-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin" /> {running} running
          </span>
        )}
        {pending > 0 && (
          <span className="flex items-center gap-1 text-muted-foreground">
            <Clock className="w-3.5 h-3.5" /> {pending} pending
          </span>
        )}
      </div>

      {/* Object grid */}
      <div className="border rounded-lg overflow-hidden" style={{ height: 'calc(100vh - 240px)' }}>
        <OracleDataGrid
          rows={rows}
          columns={['object_name', 'category', 'status', 'record_count', 'target_table', 'started_at', 'completed_at', 'error_message']}
          totalRows={rows.length}
          isLoading={isLoading}
          showRowNumbers
        />
      </div>
    </div>
  )
}


// ─── Extraction Progress Bar ───────────────────────────────────────────────

function ExtractionProgressBar({ progress }: {
  progress: { step: string; progress: number; objects_completed: number; total_objects: number; rows_extracted: number; elapsed_secs: number; current_object?: string | null }
}) {
  return (
    <div className="border rounded-lg p-4 space-y-2 bg-muted/20">
      <div className="flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <RefreshCw className="w-3.5 h-3.5 animate-spin text-blue-400" />
          <span className="font-medium">{progress.step}</span>
        </div>
        <span className="text-muted-foreground">
          {progress.objects_completed}/{progress.total_objects} objects - {progress.rows_extracted.toLocaleString()} rows - {progress.elapsed_secs}s
        </span>
      </div>
      <Progress value={progress.progress} className="h-1.5" />
    </div>
  )
}


// ─── Create Instance Dialog ────────────────────────────────────────────────

function CreateInstanceDialog({
  open,
  onOpenChange,
  projectId,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  projectId: string
}) {
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [envType, setEnvType] = useState('DEV')
  const [podUrl, setPodUrl] = useState('')
  const [bipService, setBipService] = useState('FSCM')

  const createInstance = useCreateFusionInstance()

  const handleSubmit = () => {
    if (!name.trim() || !code.trim()) return
    createInstance.mutate(
      {
        project_id: projectId,
        instance_name: name.trim(),
        instance_code: code.trim(),
        environment_type: envType,
        pod_url: podUrl.trim() || undefined,
        bip_service: bipService,
      },
      {
        onSuccess: () => {
          onOpenChange(false)
          setName('')
          setCode('')
          setPodUrl('')
        },
      },
    )
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Add Fusion Instance</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Instance Name</label>
            <Input
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="e.g. DEV2 Pod"
              className="h-8 text-xs"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Instance Code</label>
            <Input
              value={code}
              onChange={e => setCode(e.target.value.toUpperCase())}
              placeholder="e.g. DEV2"
              className="h-8 text-xs"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">Environment</label>
              <Select value={envType} onValueChange={setEnvType}>
                <SelectTrigger className="h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {['DEV', 'SIT', 'UAT', 'PROD', 'SANDBOX'].map(e => (
                    <SelectItem key={e} value={e} className="text-xs">{e}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1">
              <label className="text-xs text-muted-foreground">BIP Service</label>
              <Select value={bipService} onValueChange={setBipService}>
                <SelectTrigger className="h-8 text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {['FSCM', 'HCM', 'CRM'].map(s => (
                    <SelectItem key={s} value={s} className="text-xs">{s}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Pod URL (optional)</label>
            <Input
              value={podUrl}
              onChange={e => setPodUrl(e.target.value)}
              placeholder="https://fa-xxxx-dev2.fa.ocs.oraclecloud.com"
              className="h-8 text-xs"
            />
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
            disabled={!name.trim() || !code.trim() || createInstance.isPending}
          >
            {createInstance.isPending ? 'Creating...' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ─── Create Snapshot Dialog ────────────────────────────────────────────────

function CreateSnapshotDialog({
  open,
  onOpenChange,
  instanceId,
  onCreated,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  instanceId: string
  onCreated: (snapshot: RefSnapshotResponse) => void
}) {
  const [label, setLabel] = useState('')
  const [snapshotType, setSnapshotType] = useState('FULL')

  const createSnapshot = useCreateFusionSnapshot()

  const handleSubmit = () => {
    if (!label.trim()) return
    createSnapshot.mutate(
      {
        instance_id: instanceId,
        snapshot_label: label.trim(),
        snapshot_type: snapshotType,
      },
      {
        onSuccess: (result) => {
          setLabel('')
          onCreated(result)
        },
      },
    )
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>New Snapshot</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Snapshot Label</label>
            <Input
              value={label}
              onChange={e => setLabel(e.target.value)}
              placeholder="e.g. Sprint 12 Baseline"
              className="h-8 text-xs"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-muted-foreground">Type</label>
            <Select value={snapshotType} onValueChange={setSnapshotType}>
              <SelectTrigger className="h-8 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {['FULL', 'INCREMENTAL', 'SELECTIVE'].map(t => (
                  <SelectItem key={t} value={t} className="text-xs">{t}</SelectItem>
                ))}
              </SelectContent>
            </Select>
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
            disabled={!label.trim() || createSnapshot.isPending}
          >
            {createSnapshot.isPending ? 'Creating...' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
