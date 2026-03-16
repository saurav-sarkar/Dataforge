/**
 * DFSecure — SoD Rules Section (sub-tab of Role Matrix)
 * Browse, create, edit, delete Segregation of Duties conflict rules. Seed from built-in data.
 */
import { useState, useMemo, useCallback } from 'react'
import { ShieldAlert, Plus, Loader2, Sprout, Pencil, Trash2, FlaskConical, CheckCircle, AlertTriangle, Wrench, Shield, Tag } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureSoDRules,
  useDFSecureCreateSoDRule,
  useDFSecureUpdateSoDRule,
  useDFSecureDeleteSoDRule,
  useDFSecureSeedSoDRules,
  useDFSecureConnections,
  useDFSecureUsers,
  useDFSecureSoDViolations,
  useDFSecureAssignRemediation,
  useDFSecureMitigatingControls,
  useDFSecureSimulateSoD,
  useDFSecureRoles,
  useDFSecureTagsForResource,
} from '../../hooks/useDFSecure'
import { preCheckSoD } from '../../lib/dfsecure-api'
import type { SoDRuleResponse, SoDRuleCreateInput, SoDPreCheckResponse, SoDSimulateResponse } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'

const SEVERITY_OPTIONS = ['HIGH', 'MEDIUM', 'LOW']
const CATEGORY_OPTIONS = ['FINANCIAL', 'PROCUREMENT', 'HCM', 'INVENTORY', 'GENERAL']

const EMPTY_RULE: SoDRuleCreateInput = {
  name: '',
  role_code_a: '',
  role_code_b: '',
  severity: 'HIGH',
  category: 'FINANCIAL',
}

function SoDRuleFormDialog({
  title,
  initial,
  saving,
  onSubmit,
  onClose,
}: {
  title: string
  initial: SoDRuleCreateInput
  saving: boolean
  onSubmit: (data: SoDRuleCreateInput) => void
  onClose: () => void
}) {
  const [form, setForm] = useState<SoDRuleCreateInput>({ ...initial })
  const set = (field: string, value: string) => setForm(prev => ({ ...prev, [field]: value }))

  const valid = form.name && form.role_code_a && form.role_code_b && form.role_code_a !== form.role_code_b

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card border border-border rounded-xl p-6 w-[520px] max-h-[85vh] overflow-auto shadow-xl">
        <h3 className="text-lg font-semibold mb-4">{title}</h3>
        <div className="space-y-3">
          <div>
            <label className="text-xs font-medium text-muted-foreground">Rule Name *</label>
            <input value={form.name} onChange={e => set('name', e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. AP Invoice Creator + AP Payment Approver" />
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Description</label>
            <input value={form.description || ''} onChange={e => set('description', e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Role Code A *</label>
              <input value={form.role_code_a} onChange={e => set('role_code_a', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. ORA_AP_INVOICES_MANAGER" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Role Code B *</label>
              <input value={form.role_code_b} onChange={e => set('role_code_b', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. ORA_AP_PAYMENT_MANAGER" />
            </div>
          </div>
          {form.role_code_a && form.role_code_b && form.role_code_a === form.role_code_b && (
            <p className="text-xs text-destructive">Role A and Role B must be different</p>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Severity</label>
              <select value={form.severity || 'HIGH'} onChange={e => set('severity', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                {SEVERITY_OPTIONS.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Category</label>
              <select value={form.category || 'FINANCIAL'} onChange={e => set('category', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                {CATEGORY_OPTIONS.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
          <button onClick={() => onSubmit(form)} disabled={saving || !valid}
            className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>
    </div>
  )
}

const SEVERITY_COLORS: Record<string, string> = {
  HIGH: 'bg-red-500/10 text-red-400',
  MEDIUM: 'bg-yellow-500/10 text-yellow-400',
  LOW: 'bg-blue-500/10 text-blue-400',
}

const FRAMEWORK_COLORS: Record<string, string> = {
  SOX: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  ITGC: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  GDPR: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300',
  HIPAA: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300',
  ISO27001: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
}

/** Inline compliance tag badges for a resource */
export function ComplianceTagBadges({ resourceType, resourceId }: { resourceType: string; resourceId: string }) {
  const { data } = useDFSecureTagsForResource(resourceType, resourceId)
  if (!data?.items?.length) return null
  return (
    <span className="inline-flex items-center gap-1 ml-1">
      <Tag className="w-3 h-3 text-muted-foreground" />
      {data.items.map(t => (
        <span key={t.id} className={`text-[9px] font-bold px-1 py-0.5 rounded ${FRAMEWORK_COLORS[t.framework] || 'bg-muted text-muted-foreground'}`}
          title={`${t.framework} ${t.control_id}: ${t.control_name}`}>
          {t.framework}:{t.control_id}
        </span>
      ))}
    </span>
  )
}

export default function SoDSection() {
  const [showCreate, setShowCreate] = useState(false)
  const [editing, setEditing] = useState<SoDRuleResponse | null>(null)

  const { data: rules, isLoading } = useDFSecureSoDRules()
  const createMut = useDFSecureCreateSoDRule()
  const updateMut = useDFSecureUpdateSoDRule()
  const deleteMut = useDFSecureDeleteSoDRule()
  const seedMut = useDFSecureSeedSoDRules()

  const rows = useMemo(() => {
    if (!rules?.items) return []
    return rules.items.map(r => ({
      id: r.id,
      name: r.name,
      role_code_a: r.role_code_a,
      role_code_b: r.role_code_b,
      severity: r.severity,
      category: r.category || '—',
      is_seeded: r.is_seeded ? 'Yes' : 'No',
      is_active: r.is_active ? 'Active' : 'Inactive',
    }))
  }, [rules])

  const toolbar = (
    <div className="flex items-center gap-2">
      <button onClick={() => setShowCreate(true)}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
        <Plus className="w-4 h-4" /> New Rule
      </button>
      <button onClick={() => seedMut.mutate()} disabled={seedMut.isPending}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
        {seedMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
        Seed Rules
      </button>
      {seedMut.isSuccess && <span className="text-xs text-emerald-600">Seeded: {seedMut.data.created} created, {seedMut.data.updated} updated</span>}
    </div>
  )

  if (!isLoading && !rules?.items?.length) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">{toolbar}</div>
        <div className="text-center text-muted-foreground py-12">
          <ShieldAlert className="w-10 h-10 mx-auto mb-3 opacity-30" />
          <p className="font-medium">No SoD rules</p>
          <p className="text-sm mt-1">Click "Seed Rules" to load built-in conflict rules, or create one manually</p>
        </div>
        {showCreate && <SoDRuleFormDialog title="New SoD Rule" initial={EMPTY_RULE} saving={createMut.isPending}
          onSubmit={d => createMut.mutate(d, { onSuccess: () => setShowCreate(false) })} onClose={() => setShowCreate(false)} />}
      </div>
    )
  }

  return (
    <>
      <OracleDataGrid
        rows={rows}
        columns={['name', 'role_code_a', 'role_code_b', 'severity', 'category', 'is_seeded', 'is_active']}
        totalRows={rules?.total || rows.length}
        isLoading={isLoading}
        toolbarExtra={toolbar}
        defaultPageSize={50}
      />

      {/* Detail cards with edit/delete */}
      {rules?.items && rules.items.length > 0 && (
        <div className="mt-2 space-y-1">
          {rules.items.map(r => (
            <div key={r.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg bg-card hover:bg-muted/20">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-3.5 h-3.5 text-destructive" />
                <span className="text-sm font-medium">{r.name}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${SEVERITY_COLORS[r.severity] || ''}`}>{r.severity}</span>
                {r.category && <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{r.category}</span>}
                <ComplianceTagBadges resourceType="sod_rule" resourceId={r.id} />
              </div>
              <div className="flex items-center gap-3">
                <span className="text-xs text-muted-foreground">{r.role_code_a} <span className="text-destructive font-medium mx-1">vs</span> {r.role_code_b}</span>
                <div className="flex items-center gap-1">
                  <button onClick={() => setEditing(r)}
                    className="p-1 rounded text-muted-foreground hover:text-primary hover:bg-muted/50" title="Edit">
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => {
                    deleteMut.mutate(r.id, {
                      onSuccess: () => toast({ title: 'SoD rule deleted', description: `"${r.name}" has been removed.` }),
                      onError: () => toast({ title: 'Delete failed', description: 'Could not delete SoD rule.', variant: 'destructive' }),
                    })
                  }}
                    className="p-1 rounded text-muted-foreground hover:text-destructive hover:bg-destructive/10" title="Delete">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showCreate && <SoDRuleFormDialog title="New SoD Rule" initial={EMPTY_RULE} saving={createMut.isPending}
        onSubmit={d => createMut.mutate(d, { onSuccess: () => setShowCreate(false) })} onClose={() => setShowCreate(false)} />}

      {editing && <SoDRuleFormDialog title="Edit SoD Rule" saving={updateMut.isPending}
        initial={{
          name: editing.name,
          description: editing.description || undefined,
          role_code_a: editing.role_code_a,
          role_code_b: editing.role_code_b,
          severity: editing.severity,
          category: editing.category || undefined,
        }}
        onSubmit={d => updateMut.mutate({ id: editing.id, data: d }, { onSuccess: () => setEditing(null) })}
        onClose={() => setEditing(null)}
      />}
    </>
  )
}

/** v2 — Test Assignment SoD Check (exported for use in RoleMatrixTab) */
export function SoDTestAssignment() {
  const { data: connections } = useDFSecureConnections()
  const [connectionId, setConnectionId] = useState('')
  const { data: users } = useDFSecureUsers(connectionId || undefined)
  const [userId, setUserId] = useState('')
  const [roleCode, setRoleCode] = useState('')
  const [checking, setChecking] = useState(false)
  const [result, setResult] = useState<SoDPreCheckResponse | null>(null)

  async function handleCheck() {
    if (!userId || !roleCode) return
    setChecking(true)
    setResult(null)
    try {
      const r = await preCheckSoD(userId, roleCode, connectionId || undefined)
      setResult(r)
    } catch (err) {
      toast({ title: 'SoD check failed', description: err instanceof Error ? err.message : 'Unknown error', variant: 'destructive' })
    } finally {
      setChecking(false)
    }
  }

  return (
    <div className="bg-card border border-border rounded-xl p-5 space-y-3">
      <h3 className="text-sm font-semibold flex items-center gap-2">
        <FlaskConical className="w-4 h-4" /> Test Assignment — SoD Pre-Check
      </h3>
      <p className="text-xs text-muted-foreground">
        Simulate assigning a role to a user and check if it would violate any SoD rules.
      </p>
      <div className="grid grid-cols-3 gap-3">
        <div>
          <label className="text-xs text-muted-foreground block mb-1">Connection</label>
          <select value={connectionId} onChange={e => { setConnectionId(e.target.value); setUserId('') }}
            className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
            <option value="">Any connection</option>
            {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-xs text-muted-foreground block mb-1">User</label>
          <select value={userId} onChange={e => setUserId(e.target.value)}
            className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
            <option value="">Select user...</option>
            {users?.items.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
          </select>
        </div>
        <div>
          <label className="text-xs text-muted-foreground block mb-1">Role Code to Assign</label>
          <input value={roleCode} onChange={e => setRoleCode(e.target.value)}
            placeholder="e.g. ORA_AP_INVOICES_MANAGER"
            className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
        </div>
      </div>
      <button onClick={handleCheck} disabled={checking || !userId || !roleCode}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
        {checking ? <Loader2 className="w-4 h-4 animate-spin" /> : <FlaskConical className="w-4 h-4" />}
        {checking ? 'Checking...' : 'Check SoD'}
      </button>

      {result && !result.would_violate && (
        <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-3 py-2">
          <CheckCircle className="w-4 h-4 text-emerald-500" />
          <span className="text-sm text-emerald-500 font-medium">No SoD conflicts — safe to assign</span>
        </div>
      )}
      {result?.would_violate && (
        <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 space-y-1">
          <div className="flex items-center gap-1.5 text-amber-500 text-xs font-semibold">
            <AlertTriangle className="w-3.5 h-3.5" />
            SoD Conflict — {result.conflicts.length} rule(s) would be violated
          </div>
          {result.conflicts.map((c, i) => (
            <div key={i} className="text-xs text-amber-400/80 ml-5">
              <span className={`inline-block px-1 py-0.5 rounded text-[10px] font-medium mr-1 ${c.severity === 'HIGH' ? 'bg-red-500/10 text-red-400' : c.severity === 'MEDIUM' ? 'bg-yellow-500/10 text-yellow-400' : 'bg-blue-500/10 text-blue-400'}`}>{c.severity}</span>
              {c.rule_name}: <span className="font-mono">{c.role_code_a}</span> <span className="text-amber-500 font-medium mx-0.5">vs</span> <span className="font-mono">{c.role_code_b}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

/** v2 — SoD Violations with Remediation Workflow */
const REMEDIATION_ACTIONS = [
  { value: 'REMOVE_ROLE_A', label: 'Remove Role A' },
  { value: 'REMOVE_ROLE_B', label: 'Remove Role B' },
  { value: 'ADD_MITIGATING_CONTROL', label: 'Add Mitigating Control' },
  { value: 'ACCEPT_RISK', label: 'Accept Risk' },
  { value: 'DEFER', label: 'Defer' },
]

const REMEDIATION_STATUS_COLORS: Record<string, string> = {
  OPEN: 'bg-red-500/10 text-red-500',
  IN_REMEDIATION: 'bg-yellow-500/10 text-yellow-500',
  REMEDIATED: 'bg-emerald-500/10 text-emerald-500',
  ACCEPTED: 'bg-blue-500/10 text-blue-500',
  DEFERRED: 'bg-gray-500/10 text-gray-400',
}

export function SoDViolationsSection() {
  const [statusFilter, setStatusFilter] = useState('')
  const { data: violations, isLoading } = useDFSecureSoDViolations({ status: statusFilter || undefined })
  const [remediating, setRemediating] = useState<string | null>(null)
  const [remAction, setRemAction] = useState('ACCEPT_RISK')
  const [remDeadline, setRemDeadline] = useState('')
  const [remJustification, setRemJustification] = useState('')
  const [remControlId, setRemControlId] = useState('')
  const assignMut = useDFSecureAssignRemediation()
  const { data: controls } = useDFSecureMitigatingControls()

  const rows = useMemo(() => {
    if (!violations?.items) return []
    return violations.items.map(v => ({
      id: v.id,
      role_code_a: v.role_code_a,
      role_code_b: v.role_code_b,
      severity: v.severity,
      remediation_status: v.remediation_status || 'OPEN',
      remediation_action: v.remediation_action || '—',
      governance_issue: v.governance_issue_number || '—',
    }))
  }, [violations])

  const openCount = violations?.items.filter(v => (v.remediation_status || 'OPEN') === 'OPEN').length || 0

  const handleRemediate = useCallback(() => {
    if (!remediating) return
    assignMut.mutate({
      violationId: remediating,
      data: {
        action: remAction,
        deadline: remDeadline || undefined,
        justification: remJustification || undefined,
        mitigating_control_id: remAction === 'ADD_MITIGATING_CONTROL' ? remControlId : undefined,
      },
    }, {
      onSuccess: () => {
        setRemediating(null)
        setRemAction('ACCEPT_RISK')
        setRemDeadline('')
        setRemJustification('')
        setRemControlId('')
        toast({ title: 'Remediation assigned', description: 'Action has been assigned to the violation.' })
      },
    })
  }, [remediating, remAction, remDeadline, remJustification, remControlId, assignMut])

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}
        className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All statuses</option>
        <option value="OPEN">Open</option>
        <option value="IN_REMEDIATION">In Remediation</option>
        <option value="REMEDIATED">Remediated</option>
        <option value="ACCEPTED">Accepted</option>
        <option value="DEFERRED">Deferred</option>
      </select>
      {openCount > 0 && (
        <span className="text-xs text-red-500 font-medium">{openCount} open violation{openCount > 1 ? 's' : ''}</span>
      )}
    </div>
  )

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold flex items-center gap-2">
        <Wrench className="w-4 h-4" /> SoD Violations & Remediation
      </h3>

      {!violations?.items?.length && !isLoading ? (
        <div className="bg-card border border-border rounded-xl p-8 text-center text-muted-foreground">
          <Shield className="w-8 h-8 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No SoD violations found</p>
        </div>
      ) : (
        <>
          <OracleDataGrid
            rows={rows}
            columns={['role_code_a', 'role_code_b', 'severity', 'remediation_status', 'remediation_action', 'governance_issue']}
            totalRows={violations?.total || rows.length}
            isLoading={isLoading}
            toolbarExtra={toolbar}
            defaultPageSize={25}
          />

          {/* Per-violation remediate buttons */}
          {violations?.items && violations.items.length > 0 && (
            <div className="space-y-1">
              {violations.items.map(v => (
                <div key={v.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg bg-card">
                  <div className="flex items-center gap-2 text-xs">
                    <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${SEVERITY_COLORS[v.severity] || ''}`}>{v.severity}</span>
                    <span className="font-mono">{v.role_code_a}</span>
                    <span className="text-red-500 font-medium">vs</span>
                    <span className="font-mono">{v.role_code_b}</span>
                    <span className={`ml-2 px-1.5 py-0.5 rounded text-[10px] font-medium ${REMEDIATION_STATUS_COLORS[v.remediation_status || 'OPEN'] || ''}`}>
                      {(v.remediation_status || 'OPEN').replace(/_/g, ' ')}
                    </span>
                  </div>
                  {(v.remediation_status || 'OPEN') === 'OPEN' && (
                    <button onClick={() => setRemediating(v.id)}
                      className="flex items-center gap-1 px-2 py-1 text-xs rounded bg-primary text-primary-foreground hover:bg-primary/90">
                      <Wrench className="w-3 h-3" /> Remediate
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* SoD Simulation (v2 Phase 2) */}
      <SoDSimulationPanel />

      {/* Remediation Dialog */}
      {remediating && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-card border border-border rounded-xl p-6 w-full max-w-md space-y-4">
            <h3 className="text-lg font-semibold">Assign Remediation Action</h3>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Action</label>
              <select value={remAction} onChange={e => setRemAction(e.target.value)}
                className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                {REMEDIATION_ACTIONS.map(a => <option key={a.value} value={a.value}>{a.label}</option>)}
              </select>
            </div>
            {remAction === 'ADD_MITIGATING_CONTROL' && (
              <div>
                <label className="text-xs text-muted-foreground block mb-1">Mitigating Control</label>
                <select value={remControlId} onChange={e => setRemControlId(e.target.value)}
                  className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                  <option value="">Select control...</option>
                  {controls?.items.map(c => <option key={c.id} value={c.id}>{c.name} {c.sox_control_id ? `(${c.sox_control_id})` : ''}</option>)}
                </select>
              </div>
            )}
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Deadline</label>
              <input type="date" value={remDeadline} onChange={e => setRemDeadline(e.target.value)}
                className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
            </div>
            {(remAction === 'ACCEPT_RISK' || remAction === 'DEFER') && (
              <div>
                <label className="text-xs text-muted-foreground block mb-1">Justification {remAction === 'ACCEPT_RISK' ? '(required)' : ''}</label>
                <textarea value={remJustification} onChange={e => setRemJustification(e.target.value)} rows={3}
                  placeholder="Explain why this risk is acceptable..."
                  className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm resize-none" />
              </div>
            )}
            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setRemediating(null)} className="px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground">Cancel</button>
              <button onClick={handleRemediate}
                disabled={assignMut.isPending || (remAction === 'ACCEPT_RISK' && !remJustification) || (remAction === 'ADD_MITIGATING_CONTROL' && !remControlId)}
                className="px-3 py-1.5 text-sm bg-primary text-primary-foreground rounded hover:bg-primary/90 disabled:opacity-50">
                {assignMut.isPending ? 'Assigning...' : 'Assign Action'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

/** v2 Phase 2 — SoD Simulation (What-If Analysis) */
export function SoDSimulationPanel({ prefillUserId, prefillConnectionId }: { prefillUserId?: string; prefillConnectionId?: string } = {}) {
  const { data: connections } = useDFSecureConnections()
  const [connectionId, setConnectionId] = useState(prefillConnectionId || '')
  const { data: users } = useDFSecureUsers(connectionId || undefined)
  const { data: roles } = useDFSecureRoles()
  const simulateMut = useDFSecureSimulateSoD()
  const [userId, setUserId] = useState(prefillUserId || '')
  const [selectedRoles, setSelectedRoles] = useState<string[]>([])
  const [roleInput, setRoleInput] = useState('')
  const [result, setResult] = useState<SoDSimulateResponse | null>(null)

  const addRole = (code: string) => {
    const trimmed = code.trim()
    if (trimmed && !selectedRoles.includes(trimmed)) {
      setSelectedRoles(prev => [...prev, trimmed])
    }
    setRoleInput('')
  }

  const removeRole = (code: string) => setSelectedRoles(prev => prev.filter(r => r !== code))

  const handleSimulate = () => {
    if (!userId || !selectedRoles.length) return
    simulateMut.mutate(
      { fusionUserId: userId, proposedRoleCodes: selectedRoles, connectionId: connectionId || undefined },
      {
        onSuccess: (data) => setResult(data),
        onError: (err) => toast({ title: 'Simulation failed', description: err instanceof Error ? err.message : 'Unknown error', variant: 'destructive' }),
      }
    )
  }

  return (
    <div className="bg-card border border-border rounded-xl p-5 space-y-3">
      <h3 className="text-sm font-semibold flex items-center gap-2">
        <FlaskConical className="w-4 h-4 text-violet-500" /> SoD Simulation — What-If Analysis
      </h3>
      <p className="text-xs text-muted-foreground">
        Propose multiple roles for a user and see all resulting SoD conflicts before making changes. Read-only — nothing is persisted.
      </p>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="text-xs text-muted-foreground block mb-1">Connection</label>
          <select value={connectionId} onChange={e => { setConnectionId(e.target.value); setUserId('') }}
            className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
            <option value="">Any connection</option>
            {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="text-xs text-muted-foreground block mb-1">User</label>
          <select value={userId} onChange={e => setUserId(e.target.value)}
            className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
            <option value="">Select user...</option>
            {users?.items.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
          </select>
        </div>
      </div>

      {/* Role picker */}
      <div>
        <label className="text-xs text-muted-foreground block mb-1">Proposed Roles to Add</label>
        <div className="flex items-center gap-2">
          <input
            value={roleInput}
            onChange={e => setRoleInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addRole(roleInput) } }}
            placeholder="Type role code or select from list..."
            className="flex-1 bg-background border border-border rounded px-2 py-1.5 text-sm"
            list="role-suggestions"
          />
          <datalist id="role-suggestions">
            {roles?.items.map(r => <option key={r.id} value={r.role_code}>{r.role_name}</option>)}
          </datalist>
          <button onClick={() => addRole(roleInput)} disabled={!roleInput.trim()}
            className="px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            <Plus className="w-4 h-4" />
          </button>
        </div>
        {selectedRoles.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mt-2">
            {selectedRoles.map(r => (
              <span key={r} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-violet-500/10 text-violet-500 text-xs font-mono">
                {r}
                <button onClick={() => removeRole(r)} className="hover:text-destructive">&times;</button>
              </span>
            ))}
          </div>
        )}
      </div>

      <button onClick={handleSimulate} disabled={simulateMut.isPending || !userId || !selectedRoles.length}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-violet-600 text-white hover:bg-violet-700 disabled:opacity-50">
        {simulateMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <FlaskConical className="w-4 h-4" />}
        {simulateMut.isPending ? 'Simulating...' : 'Run Simulation'}
      </button>

      {/* Results */}
      {result && !result.would_violate && (
        <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-3 py-2">
          <CheckCircle className="w-4 h-4 text-emerald-500" />
          <span className="text-sm text-emerald-500 font-medium">No SoD conflicts — all proposed roles are safe to assign</span>
        </div>
      )}

      {result?.would_violate && (
        <div className="space-y-3">
          <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 space-y-2">
            <div className="flex items-center gap-1.5 text-amber-500 text-xs font-semibold">
              <AlertTriangle className="w-3.5 h-3.5" />
              {result.total_conflicts} total conflict{result.total_conflicts > 1 ? 's' : ''} — {result.new_conflict_count} NEW from proposed roles
            </div>

            {result.new_conflicts.length > 0 && (
              <div className="space-y-1">
                <p className="text-[10px] font-semibold text-red-400 uppercase tracking-wide">New Conflicts (introduced by proposed roles)</p>
                {result.new_conflicts.map((c, i) => (
                  <div key={i} className="text-xs text-red-400/90 ml-4">
                    <span className={`inline-block px-1 py-0.5 rounded text-[10px] font-medium mr-1 ${SEVERITY_COLORS[c.severity] || ''}`}>{c.severity}</span>
                    {c.rule_name}: <span className="font-mono">{c.role_code_a}</span> <span className="text-red-500 font-medium mx-0.5">vs</span> <span className="font-mono">{c.role_code_b}</span>
                  </div>
                ))}
              </div>
            )}

            {result.conflicts.length > result.new_conflicts.length && (
              <div className="space-y-1 pt-1 border-t border-amber-500/20">
                <p className="text-[10px] font-semibold text-amber-400 uppercase tracking-wide">Pre-existing Conflicts</p>
                {result.conflicts
                  .filter(c => !result.new_conflicts.some(nc => nc.rule_id === c.rule_id && nc.role_code_a === c.role_code_a && nc.role_code_b === c.role_code_b))
                  .map((c, i) => (
                    <div key={i} className="text-xs text-amber-400/70 ml-4">
                      <span className={`inline-block px-1 py-0.5 rounded text-[10px] font-medium mr-1 ${SEVERITY_COLORS[c.severity] || ''}`}>{c.severity}</span>
                      {c.rule_name}: <span className="font-mono">{c.role_code_a}</span> <span className="text-amber-500 font-medium mx-0.5">vs</span> <span className="font-mono">{c.role_code_b}</span>
                    </div>
                  ))}
              </div>
            )}
          </div>

          <div className="text-xs text-muted-foreground">
            <span className="font-medium">Existing roles:</span> {result.existing_roles.length} | <span className="font-medium">Proposed:</span> {result.proposed_roles.length} | <span className="font-medium">Combined:</span> {result.combined_roles.length}
          </div>
        </div>
      )}
    </div>
  )
}
