/**
 * DFSecure Settings Tab — Connection management.
 */
import { useEffect, useState } from 'react'
import { Plus, TestTube2, Trash2, Plug, CheckCircle, XCircle, Loader2, Link2, Shield, Sprout, AlertTriangle, Bell, ShieldCheck, UserMinus, Scale, Activity, Tag, ChevronDown, ChevronRight, Layers, GripVertical } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureConnections,
  useDFSecureTestConnection,
  useDFSecureRailguardPolicies,
  useDFSecureUpdateRailguardPolicy,
  useDFSecureSeedRailguardPolicies,
  useDFSecureNotificationPreferences,
  useDFSecureUpdateNotificationPreferences,
  useDFSecureMitigatingControls,
  useDFSecureCreateMitigatingControl,
  useDFSecureDeleteMitigatingControl,
  useDFSecureSeedMitigatingControls,
  useDFSecureComplianceTags,
  useDFSecureCreateComplianceTag,
  useDFSecureDeleteComplianceTag,
  useDFSecureSeedComplianceTags,
  useDFSecureApprovalStages,
  useDFSecureCreateApprovalStage,
  useDFSecureDeleteApprovalStage,
  useDFSecureReorderApprovalStages,
} from '../../hooks/useDFSecure'
import {
  createConnection,
  createConnectionFromDFMiner,
  deleteConnection,
  updateConnection,
  listDFMinerConnections,
  testConnection as apiTestConnection,
  type ConnectionCreateInput,
  type ConnectionResponse,
  type DFMinerConnectionBrief,
} from '../../lib/dfsecure-api'
import { useQueryClient } from '@tanstack/react-query'
import { ComplianceTagBadges } from './SoDSection'
import WebhookConfigPanel from './WebhookConfigPanel'
import ITSMConfigPanel from './ITSMConfigPanel'

function ConnectionCard({ conn, onTest, testing }: {
  conn: ConnectionResponse
  onTest: (id: string) => void
  testing: boolean
}) {
  const qc = useQueryClient()
  const [deleting, setDeleting] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  const handleDelete = async () => {
    if (!confirmDelete) {
      setConfirmDelete(true)
      return
    }
    setDeleting(true)
    try {
      await deleteConnection(conn.id)
      qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
      toast({ title: 'Connection deleted', description: `"${conn.name}" has been removed.` })
    } catch (err) {
      toast({ title: 'Delete failed', description: err instanceof Error ? err.message : 'Could not delete connection', variant: 'destructive' })
    } finally {
      setDeleting(false)
      setConfirmDelete(false)
    }
  }

  const statusColor = conn.last_test_status === 'SUCCESS' ? 'text-emerald-500' : conn.last_test_status === 'FAILED' ? 'text-red-500' : 'text-muted-foreground'

  return (
    <div className="bg-card border border-border rounded-xl p-4">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <Plug className="w-4 h-4 text-primary" />
          <h4 className="font-medium">{conn.name}</h4>
          {conn.environment && (
            <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded bg-muted text-muted-foreground">{conn.environment}</span>
          )}
        </div>
        <div className="flex gap-1">
          <button onClick={() => onTest(conn.id)} disabled={testing}
            className="p-1.5 rounded-md text-muted-foreground hover:text-primary hover:bg-muted/50 transition-colors disabled:opacity-50"
            title="Test connection">
            {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <TestTube2 className="w-4 h-4" />}
          </button>
          {confirmDelete ? (
            <div className="flex items-center gap-1">
              <button onClick={handleDelete} disabled={deleting}
                className="px-2 py-1 text-xs rounded bg-destructive text-destructive-foreground hover:bg-destructive/90 disabled:opacity-50">
                {deleting ? 'Deleting...' : 'Confirm'}
              </button>
              <button onClick={() => setConfirmDelete(false)}
                className="px-2 py-1 text-xs rounded border border-border hover:bg-muted/50">
                Cancel
              </button>
            </div>
          ) : (
            <button onClick={handleDelete} disabled={deleting}
              className="p-1.5 rounded-md text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
              title="Delete">
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      <div className="text-xs text-muted-foreground space-y-1">
        <div className="flex items-center gap-1.5">
          <span className="font-medium w-16">URL:</span>
          <span className="truncate">{conn.pod_url || '—'}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="font-medium w-16">Auth:</span>
          <span>{conn.auth_type} {conn.has_password ? '(credentials set)' : ''}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="font-medium w-16">Status:</span>
          <span className={statusColor}>
            {conn.last_test_status === 'SUCCESS' ? <CheckCircle className="w-3.5 h-3.5 inline mr-1" /> : conn.last_test_status === 'FAILED' ? <XCircle className="w-3.5 h-3.5 inline mr-1" /> : null}
            {conn.last_test_status || 'Not tested'}
          </span>
        </div>
        {conn.dfminer_connection_id && (
          <div className="flex items-center gap-1.5 text-blue-500">
            <Link2 className="w-3 h-3" />
            <span>Linked from DFMiner</span>
          </div>
        )}
        {conn.monitoring_enabled && (
          <div className="flex items-center gap-1.5 text-emerald-500 mt-1">
            <Activity className="w-3 h-3" />
            <span>Monitoring: Active</span>
            {conn.last_monitored_at && (
              <span className="text-muted-foreground ml-1">
                (last: {new Date(conn.last_monitored_at).toLocaleDateString()})
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

function CreateConnectionDialog({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient()
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null)
  const [form, setForm] = useState<ConnectionCreateInput>({
    name: '',
    pod_url: '',
    auth_type: 'BASIC',
    username: '',
    password: '',
    environment: '',
  })

  const [error, setError] = useState<string | null>(null)

  const handleTest = async () => {
    setTesting(true)
    setTestResult(null)
    setError(null)
    try {
      // Create a temporary connection, test it, then delete if user cancels
      const conn = await createConnection(form)
      try {
        const result = await apiTestConnection(conn.id)
        setTestResult(result)
        if (!result.success) {
          // Clean up the test connection on failure
          await deleteConnection(conn.id).catch(() => {})
        } else {
          // Success — keep it and close dialog
          qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
          toast({ title: 'Connection created & tested', description: `"${form.name}" connected successfully.` })
          onClose()
          return
        }
      } catch {
        await deleteConnection(conn.id).catch(() => {})
        setTestResult({ success: false, message: 'Test failed unexpectedly' })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create connection for testing')
    } finally {
      setTesting(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError(null)
    try {
      await createConnection(form)
      qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
      toast({ title: 'Connection created', description: `"${form.name}" has been added.` })
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create connection')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <form onSubmit={handleSubmit} className="bg-card border border-border rounded-xl p-6 w-[480px] max-h-[80vh] overflow-auto shadow-xl">
        <h3 className="text-lg font-semibold mb-4">New Oracle Fusion Connection</h3>

        <div className="space-y-3">
          <div>
            <label className="text-xs font-medium text-muted-foreground">Connection Name *</label>
            <input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} required
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. PROD Fusion" />
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Pod URL *</label>
            <input value={form.pod_url} onChange={e => setForm({ ...form, pod_url: e.target.value })} required
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="https://xxxx-fa-ext.oraclecloud.com" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Environment</label>
              <select value={form.environment || ''} onChange={e => setForm({ ...form, environment: e.target.value || undefined })}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                <option value="">Select...</option>
                <option value="DEV">DEV</option>
                <option value="TEST">TEST</option>
                <option value="PROD">PROD</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Auth Type</label>
              <select value={form.auth_type} onChange={e => setForm({ ...form, auth_type: e.target.value })}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                <option value="BASIC">Basic Auth</option>
                <option value="OAUTH2">OAuth2</option>
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Username</label>
            <input value={form.username || ''} onChange={e => setForm({ ...form, username: e.target.value })}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" />
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Password</label>
            <input type="password" value={form.password || ''} onChange={e => setForm({ ...form, password: e.target.value })}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" />
          </div>
        </div>

        {testResult && (
          <div className={`mt-4 flex items-start gap-2 px-3 py-2.5 rounded-lg text-sm ${testResult.success ? 'bg-emerald-500/10 border border-emerald-500/20 text-emerald-600' : 'bg-destructive/10 border border-destructive/20 text-destructive'}`}>
            {testResult.success ? <CheckCircle className="w-4 h-4 mt-0.5 shrink-0" /> : <XCircle className="w-4 h-4 mt-0.5 shrink-0" />}
            <span>{testResult.message}</span>
          </div>
        )}

        {error && (
          <div className="mt-4 flex items-start gap-2 px-3 py-2.5 rounded-lg bg-destructive/10 border border-destructive/20 text-destructive text-sm">
            <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex justify-between mt-6">
          <button type="button" onClick={handleTest} disabled={saving || testing || !form.name || !form.pod_url}
            className="flex items-center gap-1.5 px-3 py-2 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
            {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <TestTube2 className="w-4 h-4" />}
            {testing ? 'Testing...' : 'Test & Save'}
          </button>
          <div className="flex gap-2">
            <button type="button" onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
            <button type="submit" disabled={saving || testing}
              className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
              {saving ? 'Creating...' : 'Save Without Testing'}
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}

function ImportFromDFMinerDialog({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient()
  const [dfminerConns, setDfminerConns] = useState<DFMinerConnectionBrief[]>([])
  const [loading, setLoading] = useState(true)
  const [importing, setImporting] = useState(false)
  const [selectedId, setSelectedId] = useState<string>('')
  const [environment, setEnvironment] = useState('')

  useEffect(() => {
    listDFMinerConnections().then(conns => {
      setDfminerConns(conns)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const handleImport = async () => {
    if (!selectedId) return
    setImporting(true)
    try {
      const selected = dfminerConns.find(c => c.id === selectedId)
      await createConnectionFromDFMiner({
        dfminer_connection_id: selectedId,
        environment: environment || undefined,
      })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
      toast({ title: 'Connection imported', description: `"${selected?.name}" imported from DFMiner.` })
      onClose()
    } catch (err) {
      toast({ title: 'Import failed', description: err instanceof Error ? err.message : 'Could not import connection', variant: 'destructive' })
    } finally {
      setImporting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card border border-border rounded-xl p-6 w-[480px] max-h-[80vh] overflow-auto shadow-xl">
        <h3 className="text-lg font-semibold mb-1">Import from DFMiner</h3>
        <p className="text-sm text-muted-foreground mb-4">Reuse an existing DFMiner Oracle Fusion connection in DFSecure.</p>

        {loading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        ) : dfminerConns.length === 0 ? (
          <div className="text-center py-6 text-muted-foreground">
            <p className="font-medium">No DFMiner connections found</p>
            <p className="text-sm mt-1">Create a connection in DFMiner first, then import here.</p>
          </div>
        ) : (
          <div className="space-y-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">DFMiner Connection</label>
              <select value={selectedId} onChange={e => setSelectedId(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                <option value="">Select a connection...</option>
                {dfminerConns.map(c => (
                  <option key={c.id} value={c.id}>{c.name} {c.pod_url ? `(${c.pod_url})` : ''}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Environment</label>
              <select value={environment} onChange={e => setEnvironment(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                <option value="">Select...</option>
                <option value="DEV">DEV</option>
                <option value="TEST">TEST</option>
                <option value="PROD">PROD</option>
              </select>
            </div>
          </div>
        )}

        <div className="flex justify-end gap-2 mt-6">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
          <button onClick={handleImport} disabled={importing || !selectedId}
            className="flex items-center gap-1.5 px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            {importing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Link2 className="w-4 h-4" />}
            {importing ? 'Importing...' : 'Import Connection'}
          </button>
        </div>
      </div>
    </div>
  )
}

const POLICY_OPTIONS = [
  { value: 'AUTO_APPROVE', label: 'Auto-Approve', color: 'text-emerald-500' },
  { value: 'REQUIRE_APPROVAL', label: 'Require Approval', color: 'text-yellow-500' },
  { value: 'REQUIRE_DUAL_APPROVAL', label: 'Dual Approval', color: 'text-orange-500' },
  { value: 'BLOCKED', label: 'Blocked', color: 'text-red-500' },
]

/** Inline editor for multi-stage approval routing per policy. */
function ApprovalStageEditor({ policyId }: { policyId: string }) {
  const { data: stagesData, isLoading } = useDFSecureApprovalStages(policyId)
  const createMut = useDFSecureCreateApprovalStage()
  const deleteMut = useDFSecureDeleteApprovalStage()
  const reorderMut = useDFSecureReorderApprovalStages()
  const [adding, setAdding] = useState(false)
  const [newName, setNewName] = useState('')
  const [newApprovers, setNewApprovers] = useState('')
  const [newMode, setNewMode] = useState('ANY_ONE')
  const [newTimeout, setNewTimeout] = useState('')

  const stages = stagesData?.items || []

  const handleAdd = () => {
    if (!newName.trim()) return
    const approverIds = newApprovers.split(',').map(s => s.trim()).filter(Boolean)
    if (!approverIds.length) {
      toast({ title: 'Approver IDs required', variant: 'destructive' })
      return
    }
    createMut.mutate({
      policyId,
      data: {
        stage_order: stages.length + 1,
        stage_name: newName.trim(),
        approver_user_ids: approverIds,
        approval_mode: newMode,
        auto_approve_after_hours: newTimeout ? parseInt(newTimeout) : undefined,
      },
    }, {
      onSuccess: () => {
        setAdding(false)
        setNewName('')
        setNewApprovers('')
        setNewMode('ANY_ONE')
        setNewTimeout('')
      },
    })
  }

  const handleMoveUp = (idx: number) => {
    if (idx === 0) return
    const ids = stages.map(s => s.id)
    ;[ids[idx - 1], ids[idx]] = [ids[idx], ids[idx - 1]]
    reorderMut.mutate({ policyId, stageIds: ids })
  }

  const handleMoveDown = (idx: number) => {
    if (idx >= stages.length - 1) return
    const ids = stages.map(s => s.id)
    ;[ids[idx], ids[idx + 1]] = [ids[idx + 1], ids[idx]]
    reorderMut.mutate({ policyId, stageIds: ids })
  }

  if (isLoading) return <div className="text-xs text-muted-foreground py-1"><Loader2 className="w-3 h-3 animate-spin inline" /> Loading stages...</div>

  return (
    <div className="mt-2 ml-4 space-y-1.5">
      {stages.length === 0 && !adding && (
        <p className="text-xs text-muted-foreground italic">No stages — uses legacy single/dual approval</p>
      )}
      {stages.map((stage, idx) => (
        <div key={stage.id} className="flex items-center gap-2 text-xs bg-muted/30 rounded px-2 py-1.5">
          <span className="font-mono text-muted-foreground w-5 text-center">{stage.stage_order}</span>
          <GripVertical className="w-3 h-3 text-muted-foreground cursor-move" />
          <span className="font-medium flex-1">{stage.stage_name}</span>
          <span className="text-muted-foreground">{stage.approval_mode === 'ALL' ? 'All must approve' : 'Any one'}</span>
          {stage.auto_approve_after_hours && (
            <span className="text-muted-foreground">Auto: {stage.auto_approve_after_hours}h</span>
          )}
          <span className="text-muted-foreground">{stage.approver_user_ids.length} approver(s)</span>
          <button onClick={() => handleMoveUp(idx)} disabled={idx === 0} className="text-muted-foreground hover:text-foreground disabled:opacity-30" title="Move up">
            <ChevronRight className="w-3 h-3 -rotate-90" />
          </button>
          <button onClick={() => handleMoveDown(idx)} disabled={idx >= stages.length - 1} className="text-muted-foreground hover:text-foreground disabled:opacity-30" title="Move down">
            <ChevronRight className="w-3 h-3 rotate-90" />
          </button>
          <button
            onClick={() => deleteMut.mutate(stage.id)}
            className="text-red-400 hover:text-red-500"
            title="Remove stage"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      ))}
      {adding ? (
        <div className="flex flex-col gap-1.5 bg-muted/30 rounded p-2">
          <div className="flex gap-2">
            <input value={newName} onChange={e => setNewName(e.target.value)} placeholder="Stage name (e.g. Team Lead)"
              className="flex-1 text-xs bg-background border border-border rounded px-2 py-1" />
            <select value={newMode} onChange={e => setNewMode(e.target.value)}
              className="text-xs bg-background border border-border rounded px-2 py-1">
              <option value="ANY_ONE">Any One</option>
              <option value="ALL">All Must Approve</option>
            </select>
            <input value={newTimeout} onChange={e => setNewTimeout(e.target.value)} placeholder="Auto-adv (hrs)"
              className="w-24 text-xs bg-background border border-border rounded px-2 py-1" type="number" min="0" />
          </div>
          <input value={newApprovers} onChange={e => setNewApprovers(e.target.value)} placeholder="Approver UUIDs (comma-separated)"
            className="text-xs bg-background border border-border rounded px-2 py-1" />
          <div className="flex gap-1.5 justify-end">
            <button onClick={() => setAdding(false)} className="text-xs text-muted-foreground hover:text-foreground px-2 py-0.5">Cancel</button>
            <button onClick={handleAdd} disabled={createMut.isPending}
              className="text-xs bg-primary text-primary-foreground rounded px-2 py-0.5 disabled:opacity-50">
              {createMut.isPending ? 'Adding...' : 'Add Stage'}
            </button>
          </div>
        </div>
      ) : (
        <button onClick={() => setAdding(true)} className="text-xs text-primary hover:underline flex items-center gap-1">
          <Plus className="w-3 h-3" /> Add Approval Stage
        </button>
      )}
    </div>
  )
}

function RailguardPolicyEditor({ connectionId }: { connectionId: string }) {
  const { data: policies, isLoading } = useDFSecureRailguardPolicies(connectionId)
  const updateMutation = useDFSecureUpdateRailguardPolicy()
  const seedMutation = useDFSecureSeedRailguardPolicies()
  const [expandedPolicy, setExpandedPolicy] = useState<string | null>(null)

  if (isLoading) {
    return <div className="py-4 text-center text-muted-foreground text-sm"><Loader2 className="w-4 h-4 inline animate-spin mr-1" /> Loading policies...</div>
  }

  if (!policies?.items?.length) {
    return (
      <div className="text-center py-6">
        <Shield className="w-8 h-8 mx-auto mb-2 opacity-30 text-muted-foreground" />
        <p className="text-sm text-muted-foreground mb-3">No Railguard policies configured for this connection</p>
        <button
          onClick={() => seedMutation.mutate(connectionId)}
          disabled={seedMutation.isPending}
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm mx-auto rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50"
        >
          {seedMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
          Seed Default Policies
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs text-muted-foreground">{policies.items.length} policies</p>
        <button
          onClick={() => seedMutation.mutate(connectionId)}
          disabled={seedMutation.isPending}
          className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
        >
          <Sprout className="w-3 h-3" /> Re-seed defaults
        </button>
      </div>
      {policies.items.map(p => (
        <div key={p.id} className="bg-card border border-border rounded-lg overflow-hidden">
          <div className="flex items-center gap-3 px-4 py-2.5">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium">{p.operation_type.replace(/_/g, ' ')}</p>
              <p className="text-xs text-muted-foreground">
                Policy: <span className={`font-bold ${p.policy === 'BLOCKED' ? 'text-red-500' : p.policy === 'REQUIRE_DUAL_APPROVAL' ? 'text-orange-500' : p.policy === 'REQUIRE_APPROVAL' ? 'text-yellow-500' : 'text-emerald-500'}`}>
                  {POLICY_OPTIONS.find(o => o.value === p.policy)?.label || p.policy}
                </span>
              </p>
            </div>
            <select
              value={p.policy}
              onChange={e => updateMutation.mutate({ id: p.id, data: { policy: e.target.value } })}
              className="bg-background border border-border rounded px-2 py-1 text-sm min-w-[160px]"
            >
              {POLICY_OPTIONS.map(opt => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
            {(p.operation_type === 'ASSIGN_ROLE' || p.operation_type === 'BULK_ROLE_PROVISION') && (
              <select
                value={p.sod_enforcement_mode || 'WARN'}
                onChange={e => updateMutation.mutate({ id: p.id, data: { sod_enforcement_mode: e.target.value } as never })}
                className="bg-background border border-border rounded px-2 py-1 text-xs min-w-[100px]"
                title="SoD enforcement mode"
              >
                <option value="OFF">SoD: Off</option>
                <option value="WARN">SoD: Warn</option>
                <option value="BLOCK">SoD: Block</option>
              </select>
            )}
            <label className="flex items-center gap-1.5 text-xs text-muted-foreground cursor-pointer">
              <input
                type="checkbox"
                checked={p.is_active}
                onChange={e => updateMutation.mutate({ id: p.id, data: { is_active: e.target.checked } })}
                className="rounded"
              />
              Active
            </label>
            {/* Expand approval stages toggle */}
            {(p.policy === 'REQUIRE_APPROVAL' || p.policy === 'REQUIRE_DUAL_APPROVAL') && (
              <button
                onClick={() => setExpandedPolicy(expandedPolicy === p.id ? null : p.id)}
                className="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
                title="Configure approval stages"
              >
                <Layers className="w-3.5 h-3.5" />
                {expandedPolicy === p.id ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
              </button>
            )}
          </div>
          {expandedPolicy === p.id && (
            <div className="border-t border-border/50 px-4 py-2 bg-muted/10">
              <p className="text-xs font-medium text-muted-foreground mb-1 flex items-center gap-1">
                <Layers className="w-3.5 h-3.5" /> Approval Stages
              </p>
              <ApprovalStageEditor policyId={p.id} />
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

export default function SettingsTab() {
  const { data, isLoading } = useDFSecureConnections()
  const testMutation = useDFSecureTestConnection()
  const [showCreate, setShowCreate] = useState(false)
  const [showImport, setShowImport] = useState(false)
  const [testingId, setTestingId] = useState<string | null>(null)
  const [policyConnectionId, setPolicyConnectionId] = useState<string>('')

  const handleTest = async (id: string) => {
    setTestingId(id)
    try {
      const result = await testMutation.mutateAsync(id)
      if (result.success) {
        toast({ title: 'Connection successful', description: result.server_info || 'Oracle Fusion responded OK.' })
      } else {
        toast({ title: 'Connection failed', description: result.message || 'Unable to reach Oracle Fusion.', variant: 'destructive' })
      }
    } catch {
      toast({ title: 'Connection test failed', description: 'An unexpected error occurred.', variant: 'destructive' })
    } finally {
      setTestingId(null)
    }
  }

  return (
    <div className="space-y-6">
      {/* Connections Section */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <div>
            <h3 className="text-lg font-semibold">Oracle Fusion Connections</h3>
            <p className="text-sm text-muted-foreground">Manage connections to Oracle Fusion Cloud instances</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => setShowImport(true)}
              className="flex items-center gap-1.5 px-3 py-2 text-sm rounded-lg border border-border hover:bg-muted/50 text-foreground">
              <Link2 className="w-4 h-4" /> Import from DFMiner
            </button>
            <button onClick={() => setShowCreate(true)}
              className="flex items-center gap-1.5 px-3 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
              <Plus className="w-4 h-4" /> New Connection
            </button>
          </div>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center h-32">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        ) : !data?.items.length ? (
          <div className="bg-card border border-border rounded-xl p-8 text-center text-muted-foreground">
            <Plug className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="font-medium">No connections configured</p>
            <p className="text-sm mt-1">Create an Oracle Fusion connection to get started</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.items.map(conn => (
              <ConnectionCard key={conn.id} conn={conn} onTest={handleTest} testing={testingId === conn.id} />
            ))}
          </div>
        )}
      </div>

      {/* Railguard Policy Section */}
      {data?.items && data.items.length > 0 && (
        <div>
          <div className="flex items-center gap-3 mb-3">
            <div>
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <Shield className="w-5 h-5" />
                Railguard Policies
              </h3>
              <p className="text-sm text-muted-foreground">Control approval workflow for security operations</p>
            </div>
            <select
              value={policyConnectionId}
              onChange={e => setPolicyConnectionId(e.target.value)}
              className="ml-auto bg-background border border-border rounded px-3 py-1.5 text-sm min-w-[200px]"
            >
              <option value="">Select connection...</option>
              {data.items.map(c => (
                <option key={c.id} value={c.id}>{c.name} {c.environment ? `(${c.environment})` : ''}</option>
              ))}
            </select>
          </div>
          {policyConnectionId ? (
            <RailguardPolicyEditor connectionId={policyConnectionId} />
          ) : (
            <div className="bg-card border border-border rounded-xl p-6 text-center text-muted-foreground text-sm">
              Select a connection above to view and manage its Railguard policies
            </div>
          )}
        </div>
      )}

      {/* Connection-Level Security Config */}
      {data?.items && data.items.length > 0 && (
        <ConnectionSecurityConfig connections={data.items} />
      )}

      {/* Mitigating Controls */}
      <MitigatingControlsSection />

      {/* Compliance Tags */}
      <ComplianceTagsSection />

      {/* Notification Preferences */}
      <NotificationPreferencesPanel />

      {/* Webhook Connectors */}
      <WebhookConfigPanel />

      {/* External ITSM Connectors */}
      <ITSMConfigPanel />

      {showCreate && <CreateConnectionDialog onClose={() => setShowCreate(false)} />}
      {showImport && <ImportFromDFMinerDialog onClose={() => setShowImport(false)} />}
    </div>
  )
}

function NotificationPreferencesPanel() {
  const { data: prefs } = useDFSecureNotificationPreferences()
  const updateMutation = useDFSecureUpdateNotificationPreferences()

  if (!prefs) return null

  const toggles: { key: keyof typeof prefs; label: string; group: 'email' | 'general' }[] = [
    { key: 'email_enabled', label: 'Email notifications (master switch)', group: 'general' },
    { key: 'in_app_enabled', label: 'In-app notifications', group: 'general' },
    { key: 'email_on_approval_pending', label: 'New approval pending', group: 'email' },
    { key: 'email_on_approval_decided', label: 'Approval decided', group: 'email' },
    { key: 'email_on_expiry_warning', label: 'Role expiry warning', group: 'email' },
    { key: 'email_on_sod_violation', label: 'SoD violation detected', group: 'email' },
    { key: 'email_on_scan_complete', label: 'Security scan complete', group: 'email' },
    { key: 'email_on_monitoring_alert', label: 'Monitoring alert', group: 'email' },
  ]

  return (
    <div>
      <h3 className="text-lg font-semibold flex items-center gap-2 mb-3">
        <Bell className="w-5 h-5" />
        Notification Preferences
      </h3>
      <div className="bg-card border border-border rounded-xl p-5 space-y-4">
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">General</p>
          {toggles.filter(t => t.group === 'general').map(t => (
            <label key={t.key} className="flex items-center justify-between">
              <span className="text-sm">{t.label}</span>
              <button
                onClick={() => updateMutation.mutate({ [t.key]: !prefs[t.key] })}
                className={`relative w-10 h-5 rounded-full transition-colors ${prefs[t.key] ? 'bg-primary' : 'bg-muted'}`}
              >
                <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${prefs[t.key] ? 'left-5' : 'left-0.5'}`} />
              </button>
            </label>
          ))}
        </div>
        <div className="space-y-3 pt-2 border-t border-border">
          <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">Email Alerts</p>
          {toggles.filter(t => t.group === 'email').map(t => (
            <label key={t.key} className="flex items-center justify-between">
              <span className="text-sm">{t.label}</span>
              <button
                onClick={() => updateMutation.mutate({ [t.key]: !prefs[t.key] })}
                disabled={!prefs.email_enabled}
                className={`relative w-10 h-5 rounded-full transition-colors ${prefs[t.key] && prefs.email_enabled ? 'bg-primary' : 'bg-muted'} ${!prefs.email_enabled ? 'opacity-40' : ''}`}
              >
                <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${prefs[t.key] && prefs.email_enabled ? 'left-5' : 'left-0.5'}`} />
              </button>
            </label>
          ))}
        </div>
      </div>
    </div>
  )
}

function MitigatingControlsSection() {
  const { data: controls } = useDFSecureMitigatingControls()
  const createMut = useDFSecureCreateMitigatingControl()
  const deleteMut = useDFSecureDeleteMitigatingControl()
  const seedMut = useDFSecureSeedMitigatingControls()
  const [showCreate, setShowCreate] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [controlType, setControlType] = useState('DETECTIVE')
  const [frequency, setFrequency] = useState('MONTHLY')
  const [soxId, setSoxId] = useState('')

  return (
    <div>
      <h3 className="text-lg font-semibold flex items-center gap-2 mb-3">
        <ShieldCheck className="w-5 h-5" />
        Mitigating Controls
      </h3>
      <div className="bg-card border border-border rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2">
          <button onClick={() => setShowCreate(!showCreate)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
            <Plus className="w-4 h-4" /> New Control
          </button>
          <button onClick={() => seedMut.mutate()} disabled={seedMut.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
            {seedMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
            Seed Controls
          </button>
          {seedMut.isSuccess && <span className="text-xs text-emerald-500">Created: {seedMut.data.created}</span>}
        </div>

        {showCreate && (
          <div className="border border-border rounded-lg p-4 space-y-3">
            <input value={name} onChange={e => setName(e.target.value)} placeholder="Control name"
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
            <textarea value={description} onChange={e => setDescription(e.target.value)} placeholder="Description" rows={2}
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm resize-none" />
            <div className="grid grid-cols-3 gap-2">
              <select value={controlType} onChange={e => setControlType(e.target.value)}
                className="bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="DETECTIVE">Detective</option>
                <option value="PREVENTIVE">Preventive</option>
                <option value="COMPENSATING">Compensating</option>
              </select>
              <select value={frequency} onChange={e => setFrequency(e.target.value)}
                className="bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="DAILY">Daily</option>
                <option value="WEEKLY">Weekly</option>
                <option value="MONTHLY">Monthly</option>
                <option value="QUARTERLY">Quarterly</option>
                <option value="AD_HOC">Ad Hoc</option>
              </select>
              <input value={soxId} onChange={e => setSoxId(e.target.value)} placeholder="SOX Control ID"
                className="bg-background border border-border rounded px-2 py-1.5 text-sm" />
            </div>
            <div className="flex justify-end gap-2">
              <button onClick={() => setShowCreate(false)} className="px-3 py-1.5 text-sm text-muted-foreground">Cancel</button>
              <button
                onClick={() => createMut.mutate({ name, description, control_type: controlType, frequency, sox_control_id: soxId || undefined }, {
                  onSuccess: () => { setShowCreate(false); setName(''); setDescription(''); setSoxId('') },
                })}
                disabled={!name || createMut.isPending}
                className="px-3 py-1.5 text-sm bg-primary text-primary-foreground rounded hover:bg-primary/90 disabled:opacity-50">
                Create
              </button>
            </div>
          </div>
        )}

        {!controls?.items.length ? (
          <p className="text-sm text-muted-foreground">No mitigating controls defined. Click "Seed Controls" to load built-in controls.</p>
        ) : (
          <div className="space-y-1">
            {controls.items.map(c => (
              <div key={c.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg">
                <div>
                  <p className="text-sm font-medium">{c.name}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{c.control_type}</span>
                    <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{c.frequency}</span>
                    {c.sox_control_id && <span className="text-[10px] font-mono text-muted-foreground">{c.sox_control_id}</span>}
                    <ComplianceTagBadges resourceType="mitigating_control" resourceId={c.id} />
                  </div>
                </div>
                <button onClick={() => deleteMut.mutate(c.id)}
                  className="p-1 rounded text-muted-foreground hover:text-destructive hover:bg-destructive/10">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

const FRAMEWORK_OPTIONS = ['SOX', 'ITGC', 'GDPR', 'HIPAA', 'ISO27001'] as const

function ComplianceTagsSection() {
  const { data: tags } = useDFSecureComplianceTags()
  const createMut = useDFSecureCreateComplianceTag()
  const deleteMut = useDFSecureDeleteComplianceTag()
  const seedMut = useDFSecureSeedComplianceTags()
  const [showCreate, setShowCreate] = useState(false)
  const [framework, setFramework] = useState<string>('SOX')
  const [controlId, setControlId] = useState('')
  const [controlName, setControlName] = useState('')
  const [description, setDescription] = useState('')
  const [filterFramework, setFilterFramework] = useState<string>('')

  const filtered = filterFramework
    ? tags?.items.filter(t => t.framework === filterFramework)
    : tags?.items

  return (
    <div>
      <h3 className="text-lg font-semibold flex items-center gap-2 mb-3">
        <Tag className="w-5 h-5" />
        Compliance Tags
      </h3>
      <div className="bg-card border border-border rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2 flex-wrap">
          <button onClick={() => setShowCreate(!showCreate)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
            <Plus className="w-4 h-4" /> New Tag
          </button>
          <button onClick={() => seedMut.mutate()} disabled={seedMut.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
            {seedMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
            Seed Tags
          </button>
          {seedMut.isSuccess && <span className="text-xs text-emerald-500">Created: {seedMut.data.created}</span>}
          <select value={filterFramework} onChange={e => setFilterFramework(e.target.value)}
            className="ml-auto bg-background border border-border rounded px-2 py-1.5 text-sm min-w-[130px]">
            <option value="">All Frameworks</option>
            {FRAMEWORK_OPTIONS.map(f => <option key={f} value={f}>{f}</option>)}
          </select>
        </div>

        {showCreate && (
          <div className="border border-border rounded-lg p-4 space-y-3">
            <div className="grid grid-cols-2 gap-2">
              <select value={framework} onChange={e => setFramework(e.target.value)}
                className="bg-background border border-border rounded px-2 py-1.5 text-sm">
                {FRAMEWORK_OPTIONS.map(f => <option key={f} value={f}>{f}</option>)}
              </select>
              <input value={controlId} onChange={e => setControlId(e.target.value)} placeholder="Control ID (e.g. AC-01)"
                className="bg-background border border-border rounded px-2 py-1.5 text-sm" />
            </div>
            <input value={controlName} onChange={e => setControlName(e.target.value)} placeholder="Control name"
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
            <textarea value={description} onChange={e => setDescription(e.target.value)} placeholder="Description (optional)" rows={2}
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm resize-none" />
            <div className="flex justify-end gap-2">
              <button onClick={() => setShowCreate(false)} className="px-3 py-1.5 text-sm text-muted-foreground">Cancel</button>
              <button
                onClick={() => createMut.mutate({ framework, control_id: controlId, control_name: controlName, description: description || undefined }, {
                  onSuccess: () => { setShowCreate(false); setControlId(''); setControlName(''); setDescription('') },
                })}
                disabled={!controlId || !controlName || createMut.isPending}
                className="px-3 py-1.5 text-sm bg-primary text-primary-foreground rounded hover:bg-primary/90 disabled:opacity-50">
                Create
              </button>
            </div>
          </div>
        )}

        {!filtered?.length ? (
          <p className="text-sm text-muted-foreground">No compliance tags defined. Click "Seed Tags" to load built-in SOX/ITGC/GDPR/HIPAA/ISO27001 controls.</p>
        ) : (
          <div className="space-y-1">
            {filtered.map(t => (
              <div key={t.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg">
                <div>
                  <p className="text-sm font-medium">{t.control_name}</p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                      t.framework === 'SOX' ? 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300' :
                      t.framework === 'ITGC' ? 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300' :
                      t.framework === 'GDPR' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300' :
                      t.framework === 'HIPAA' ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300' :
                      'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300'
                    }`}>{t.framework}</span>
                    <span className="text-[10px] font-mono text-muted-foreground">{t.control_id}</span>
                    {t.resource_type && (
                      <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">
                        {t.resource_type}:{(t.resource_id || '').slice(0, 8)}
                      </span>
                    )}
                  </div>
                </div>
                <button onClick={() => deleteMut.mutate(t.id)}
                  className="p-1 rounded text-muted-foreground hover:text-destructive hover:bg-destructive/10">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function ConnectionSecurityConfig({ connections }: { connections: ConnectionResponse[] }) {
  const qc = useQueryClient()

  const handleUpdate = async (id: string, data: Record<string, unknown>) => {
    try {
      await updateConnection(id, data as Partial<ConnectionCreateInput>)
      qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
      toast({ title: 'Connection updated', description: 'Security settings saved.' })
    } catch {
      toast({ title: 'Update failed', variant: 'destructive' })
    }
  }

  return (
    <div>
      <h3 className="text-lg font-semibold flex items-center gap-2 mb-3">
        <UserMinus className="w-5 h-5" />
        JML Leaver & DFNexus Integration
      </h3>
      <div className="bg-card border border-border rounded-xl p-5 space-y-4">
        <p className="text-sm text-muted-foreground">
          Configure leaver detection mode and DFNexus issue tracking per connection.
        </p>
        {connections.map(conn => {
          const mode = (conn as unknown as Record<string, unknown>).leaver_revocation_mode as string || 'MANUAL_REVIEW'
          const govEnabled = (conn as unknown as Record<string, unknown>).create_governance_issues !== false

          return (
            <div key={conn.id} className="border border-border rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold">{conn.name}</p>
                  <p className="text-xs text-muted-foreground">{conn.environment || 'No environment'}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Continuous Monitoring (Phase 1 deferred 1.5.9) */}
                <div>
                  <label className="text-xs text-muted-foreground font-medium block mb-1">
                    <Activity className="w-3 h-3 inline mr-1" />
                    Continuous Monitoring
                  </label>
                  <div className="flex items-center gap-3 mt-1.5">
                    <button
                      onClick={() => handleUpdate(conn.id, { monitoring_enabled: !(conn.monitoring_enabled ?? false) })}
                      className={`relative w-10 h-5 rounded-full transition-colors ${conn.monitoring_enabled ? 'bg-primary' : 'bg-muted'}`}
                    >
                      <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${conn.monitoring_enabled ? 'left-5' : 'left-0.5'}`} />
                    </button>
                    <span className="text-sm">{conn.monitoring_enabled ? 'Enabled' : 'Disabled'}</span>
                  </div>
                  {conn.monitoring_enabled && (
                    <div className="mt-2">
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Check interval (minutes)</label>
                      <select
                        value={conn.monitoring_interval_minutes ?? 30}
                        onChange={e => handleUpdate(conn.id, { monitoring_interval_minutes: Number(e.target.value) })}
                        className="bg-background border border-border rounded px-2 py-1 text-sm w-full"
                      >
                        <option value={15}>15 min</option>
                        <option value={30}>30 min</option>
                        <option value={60}>1 hour</option>
                        <option value={120}>2 hours</option>
                        <option value={360}>6 hours</option>
                        <option value={720}>12 hours</option>
                        <option value={1440}>24 hours</option>
                      </select>
                    </div>
                  )}
                </div>

                {/* Leaver Revocation Mode */}
                <div>
                  <label className="text-xs text-muted-foreground font-medium block mb-1">
                    <UserMinus className="w-3 h-3 inline mr-1" />
                    Leaver Revocation Mode
                  </label>
                  <select
                    value={mode}
                    onChange={e => handleUpdate(conn.id, { leaver_revocation_mode: e.target.value })}
                    className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm"
                  >
                    <option value="AUTO_REVOKE">Auto-Revoke (revoke all roles immediately)</option>
                    <option value="MANUAL_REVIEW">Manual Review (flag and notify)</option>
                    <option value="RETAIN">Retain (keep roles, acknowledge risk)</option>
                  </select>
                </div>

                {/* Governance Issue Toggle */}
                <div>
                  <label className="text-xs text-muted-foreground font-medium block mb-1">
                    <Scale className="w-3 h-3 inline mr-1" />
                    DFNexus Issue Tracking
                  </label>
                  <div className="flex items-center gap-3 mt-1.5">
                    <button
                      onClick={() => handleUpdate(conn.id, { create_governance_issues: !govEnabled })}
                      className={`relative w-10 h-5 rounded-full transition-colors ${govEnabled ? 'bg-primary' : 'bg-muted'}`}
                    >
                      <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${govEnabled ? 'left-5' : 'left-0.5'}`} />
                    </button>
                    <span className="text-sm">{govEnabled ? 'Enabled' : 'Disabled'}</span>
                  </div>
                  <p className="text-[10px] text-muted-foreground mt-1">
                    Auto-create DFNexus issues for approvals, violations, monitoring alerts, and leavers
                  </p>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
