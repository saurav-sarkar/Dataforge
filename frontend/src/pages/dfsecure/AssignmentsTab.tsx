/**
 * DFSecure — Assignments Tab
 * Sub-tabs: Individual Assignments | Bulk Operations
 * Uses OracleDataGrid for the assignments table.
 */
import { useState, useMemo } from 'react'
import { KeyRound, Plus, Shield, Package, RefreshCw, Copy, UserCog, FileSpreadsheet, Clock, AlertTriangle, Timer, Ghost, Trash2, Flame, Database } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureConnections,
  useDFSecureUsers,
  useDFSecureRoleAssignments,
  useDFSecureAssignRole,
  useDFSecureProvisionForEntity,
  useDFSecureCopyRolesFromUser,
  useDFSecureRoles,
  useDFSecureRoleProfiles,
  useDFSecureApplyProfile,
  useDFSecureDormantAssignments,
  useDFSecureDormantCount,
  useDFSecureBulkRemoveDormant,
} from '../../hooks/useDFSecure'
import { preCheckSoD } from '../../lib/dfsecure-api'
import type { SoDPreCheckResponse } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'
import BulkOperationsSection from './BulkOperationsSection'
import ElevatedAccessPanel from './ElevatedAccessPanel'
import EBSImportPanel from './EBSImportPanel'

/** Format expiry for display. Returns a countdown string + color class. */
function formatExpiry(expiresAt: string | undefined, expiredBySystem: boolean | undefined): { label: string; color: string } | null {
  if (!expiresAt) return null
  if (expiredBySystem) return { label: 'Expired (auto)', color: 'text-red-400 bg-red-500/10' }
  const now = Date.now()
  const exp = new Date(expiresAt).getTime()
  const diff = exp - now
  if (diff <= 0) return { label: 'Expired', color: 'text-red-400 bg-red-500/10' }
  const days = Math.floor(diff / 86400000)
  if (days > 7) return { label: `${days}d remaining`, color: 'text-muted-foreground bg-muted' }
  if (days >= 1) return { label: `${days}d remaining`, color: 'text-amber-400 bg-amber-500/10' }
  const hours = Math.floor(diff / 3600000)
  return { label: `${hours}h remaining`, color: 'text-red-400 bg-red-500/10' }
}

type AssignSubTab = 'individual' | 'bulk' | 'elevated' | 'ebs'

const ASSIGN_SUB_TABS: { id: AssignSubTab; label: string; icon: React.ReactNode }[] = [
  { id: 'individual', label: 'Individual', icon: <KeyRound className="w-3.5 h-3.5" /> },
  { id: 'bulk', label: 'Bulk Operations', icon: <FileSpreadsheet className="w-3.5 h-3.5" /> },
  { id: 'elevated', label: 'Elevated Access', icon: <Flame className="w-3.5 h-3.5" /> },
  { id: 'ebs', label: 'EBS Import', icon: <Database className="w-3.5 h-3.5" /> },
]

function IndividualAssignmentsSection() {
  const [connectionId, setConnectionId] = useState('')
  const [showAssignDialog, setShowAssignDialog] = useState(false)
  const [showProvisionDialog, setShowProvisionDialog] = useState(false)
  const [showCopyDialog, setShowCopyDialog] = useState(false)
  const [showApplyProfileDialog, setShowApplyProfileDialog] = useState(false)
  const [selectedUserId, setSelectedUserId] = useState('')
  const [selectedRoleCode, setSelectedRoleCode] = useState('')
  const [selectedProfileId, setSelectedProfileId] = useState('')
  const [entityCode, setEntityCode] = useState('')
  const [justification, setJustification] = useState('')
  const [sourceUserId, setSourceUserId] = useState('')
  const [targetUserId, setTargetUserId] = useState('')
  // v2 — Time-Bound
  const [isPermanent, setIsPermanent] = useState(true)
  const [expiresAt, setExpiresAt] = useState('')
  const [expiryAction, setExpiryAction] = useState<'REMOVE' | 'NOTIFY_ONLY'>('REMOVE')
  // v2 — SoD Pre-Check
  const [sodCheck, setSodCheck] = useState<SoDPreCheckResponse | null>(null)
  const [sodChecking, setSodChecking] = useState(false)
  // v2 — Extend
  const [extendingId, setExtendingId] = useState<string | null>(null)
  const [extendDate, setExtendDate] = useState('')
  // v2 Phase 2 — Dormant
  const [showDormantOnly, setShowDormantOnly] = useState(false)
  const [selectedDormant, setSelectedDormant] = useState<Set<string>>(new Set())

  const { data: connections } = useDFSecureConnections()
  const { data: assignments, isLoading, refetch } = useDFSecureRoleAssignments({ connection_id: connectionId || undefined })
  const { data: users } = useDFSecureUsers(connectionId || undefined)
  const { data: roles } = useDFSecureRoles()
  const { data: profiles } = useDFSecureRoleProfiles()
  const assignMutation = useDFSecureAssignRole()
  const provisionMutation = useDFSecureProvisionForEntity()
  const copyMutation = useDFSecureCopyRolesFromUser()
  const applyProfileMutation = useDFSecureApplyProfile()
  const { data: dormantData } = useDFSecureDormantAssignments({ connection_id: connectionId || undefined, limit: 200 })
  const { data: dormantCount } = useDFSecureDormantCount(connectionId || undefined)
  const bulkRemoveDormant = useDFSecureBulkRemoveDormant()

  // v2 — SoD pre-check on role selection
  async function runSodCheck(userId: string, roleCode: string) {
    if (!userId || !roleCode) { setSodCheck(null); return }
    setSodChecking(true)
    try {
      const result = await preCheckSoD(userId, roleCode, connectionId || undefined)
      setSodCheck(result)
    } catch { setSodCheck(null) }
    finally { setSodChecking(false) }
  }

  function handleAssign() {
    if (!connectionId || !selectedUserId || !selectedRoleCode) return
    const payload: Parameters<typeof assignMutation.mutate>[0] = {
      connection_id: connectionId,
      fusion_user_id: selectedUserId,
      role_code: selectedRoleCode,
      justification,
    }
    if (!isPermanent && expiresAt) {
      payload.expires_at = new Date(expiresAt).toISOString()
      payload.expiry_action = expiryAction
    }
    assignMutation.mutate(payload, {
      onSuccess: () => {
        setShowAssignDialog(false); setJustification(''); setSelectedUserId(''); setSelectedRoleCode('')
        setIsPermanent(true); setExpiresAt(''); setSodCheck(null)
        toast({ title: 'Role assignment submitted', description: `${selectedRoleCode} submitted through Railguard` })
      },
    })
  }

  function handleProvision() {
    if (!connectionId || !selectedUserId || !entityCode) return
    const payload: Parameters<typeof provisionMutation.mutate>[0] = {
      connection_id: connectionId,
      fusion_user_id: selectedUserId,
      entity_code: entityCode,
      justification,
    }
    if (!isPermanent && expiresAt) {
      payload.expires_at = new Date(expiresAt).toISOString()
      payload.expiry_action = expiryAction
    }
    provisionMutation.mutate(payload, {
      onSuccess: () => { setShowProvisionDialog(false); setJustification(''); setSelectedUserId(''); setEntityCode(''); setIsPermanent(true); setExpiresAt('') },
    })
  }

  function handleCopyRoles() {
    if (!connectionId || !sourceUserId || !targetUserId) return
    const payload: Parameters<typeof copyMutation.mutate>[0] = {
      connection_id: connectionId,
      source_fusion_user_id: sourceUserId,
      target_fusion_user_id: targetUserId,
      justification,
    }
    if (!isPermanent && expiresAt) {
      payload.expires_at = new Date(expiresAt).toISOString()
      payload.expiry_action = expiryAction
    }
    copyMutation.mutate(payload, {
      onSuccess: () => { setShowCopyDialog(false); setJustification(''); setSourceUserId(''); setTargetUserId(''); setIsPermanent(true); setExpiresAt('') },
    })
  }

  function handleApplyProfile() {
    if (!connectionId || !selectedUserId || !selectedProfileId) return
    applyProfileMutation.mutate(
      { connection_id: connectionId, fusion_user_id: selectedUserId, profile_id: selectedProfileId, justification },
      { onSuccess: () => { setShowApplyProfileDialog(false); setJustification(''); setSelectedUserId(''); setSelectedProfileId('') } }
    )
  }

  const selectedProfile = profiles?.items?.find(p => p.id === selectedProfileId)

  const dormantIds = useMemo(() => new Set(dormantData?.items?.map(d => d.id) || []), [dormantData])

  const rows = useMemo(() => {
    if (!assignments?.items) return []
    let items = assignments.items
    if (showDormantOnly) {
      items = items.filter(a => dormantIds.has(a.id))
    }
    return items.map(a => {
      const expiry = formatExpiry(a.expires_at, a.expired_by_system)
      const isDormant = dormantIds.has(a.id)
      return {
        id: a.id,
        role_code: a.role_code,
        fusion_user_id: a.fusion_user_id,
        assignment_status: isDormant ? `${a.assignment_status} (Dormant)` : a.assignment_status,
        assigned_at: a.assigned_at ? new Date(a.assigned_at).toLocaleDateString() : '—',
        assigned_by: a.assigned_by || '—',
        expires: expiry ? expiry.label : 'Permanent',
        _expiry_color: expiry?.color,
        _has_expiry: !!a.expires_at,
        _raw_expires_at: a.expires_at,
        _is_dormant: isDormant,
      }
    })
  }, [assignments, dormantIds, showDormantOnly])

  // v2 — Expiring soon count
  const expiringSoonCount = useMemo(() => {
    if (!assignments?.items) return 0
    const now = Date.now()
    const horizon = now + 7 * 86400000
    return assignments.items.filter(a =>
      a.expires_at && a.assignment_status === 'ASSIGNED' &&
      new Date(a.expires_at).getTime() > now && new Date(a.expires_at).getTime() <= horizon
    ).length
  }, [assignments])

  const toolbar = (
    <div className="flex items-center gap-2">
      <select
        value={connectionId}
        onChange={e => setConnectionId(e.target.value)}
        className="bg-background border border-border rounded px-3 py-1.5 text-sm"
      >
        <option value="">Select connection...</option>
        {connections?.items.map(c => (
          <option key={c.id} value={c.id}>{c.name}</option>
        ))}
      </select>
      <button
        onClick={() => setShowAssignDialog(true)}
        disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50"
      >
        <Plus className="w-4 h-4" />
        Assign Role
      </button>
      <button
        onClick={() => setShowApplyProfileDialog(true)}
        disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 bg-secondary text-secondary-foreground rounded-lg text-sm font-medium hover:bg-secondary/80 disabled:opacity-50"
      >
        <UserCog className="w-4 h-4" />
        Apply Profile
      </button>
      <button
        onClick={() => setShowCopyDialog(true)}
        disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 border border-border rounded-lg text-sm font-medium hover:bg-muted/50 disabled:opacity-50"
      >
        <Copy className="w-4 h-4" />
        Copy Roles
      </button>
      <button
        onClick={() => setShowProvisionDialog(true)}
        disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 border border-border rounded-lg text-sm font-medium hover:bg-muted/50 disabled:opacity-50"
      >
        <Package className="w-4 h-4" />
        Provision Entity
      </button>
      {(dormantCount?.count || 0) > 0 && (
        <button
          onClick={() => setShowDormantOnly(!showDormantOnly)}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border transition-colors ${
            showDormantOnly
              ? 'bg-amber-500/10 border-amber-500/30 text-amber-500'
              : 'border-border hover:bg-muted/50'
          }`}
        >
          <Ghost className="w-4 h-4" />
          Dormant
          <span className="px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-amber-500 text-white min-w-[18px] text-center">
            {dormantCount?.count}
          </span>
        </button>
      )}
      <button onClick={() => refetch()} className="p-1.5 text-muted-foreground hover:text-foreground">
        <RefreshCw className="w-4 h-4" />
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      {/* Assign Dialog */}
      {showAssignDialog && (
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <KeyRound className="w-4 h-4" />
            Assign Role
            <span aria-label="Railguarded"><Shield className="w-3 h-3 text-yellow-500 ml-1" /></span>
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-muted-foreground block mb-1">User</label>
              <select value={selectedUserId} onChange={e => { setSelectedUserId(e.target.value); if (selectedRoleCode) runSodCheck(e.target.value, selectedRoleCode) }} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select user...</option>
                {users?.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Role</label>
              <select value={selectedRoleCode} onChange={e => { setSelectedRoleCode(e.target.value); runSodCheck(selectedUserId, e.target.value) }} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select role...</option>
                {roles?.items.map(r => <option key={r.id} value={r.role_code}>{r.role_code} — {r.role_name}</option>)}
              </select>
            </div>
          </div>

          {/* v2 — SoD Pre-Check Warning */}
          {sodChecking && <p className="text-xs text-muted-foreground flex items-center gap-1"><RefreshCw className="w-3 h-3 animate-spin" /> Checking SoD conflicts...</p>}
          {sodCheck?.would_violate && (
            <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 space-y-1">
              <div className="flex items-center gap-1.5 text-amber-500 text-xs font-semibold">
                <AlertTriangle className="w-3.5 h-3.5" />
                SoD Conflict Warning — {sodCheck.conflicts.length} rule(s) violated
              </div>
              {sodCheck.conflicts.map((c, i) => (
                <div key={i} className="text-xs text-amber-400/80 ml-5">
                  <span className={`inline-block px-1 py-0.5 rounded text-[10px] font-medium mr-1 ${c.severity === 'HIGH' ? 'bg-red-500/10 text-red-400' : c.severity === 'MEDIUM' ? 'bg-yellow-500/10 text-yellow-400' : 'bg-blue-500/10 text-blue-400'}`}>{c.severity}</span>
                  {c.rule_name}: <span className="font-mono">{c.role_code_a}</span> <span className="text-amber-500 font-medium mx-0.5">vs</span> <span className="font-mono">{c.role_code_b}</span>
                </div>
              ))}
              <p className="text-[10px] text-amber-500/60 ml-5 mt-1">Assignment may still proceed if policy is set to WARN mode. Approver will see this conflict.</p>
            </div>
          )}

          {/* v2 — Time-Bound / Permanent Toggle */}
          <div className="space-y-2">
            <div className="flex items-center gap-3">
              <label className="text-xs text-muted-foreground flex items-center gap-1"><Clock className="w-3 h-3" /> Duration</label>
              <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                <input type="radio" checked={isPermanent} onChange={() => setIsPermanent(true)} className="accent-primary" /> Permanent
              </label>
              <label className="flex items-center gap-1.5 text-xs cursor-pointer">
                <input type="radio" checked={!isPermanent} onChange={() => setIsPermanent(false)} className="accent-primary" /> Time-Bound
              </label>
            </div>
            {!isPermanent && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-muted-foreground block mb-1">Expires At</label>
                  <input type="datetime-local" value={expiresAt} onChange={e => setExpiresAt(e.target.value)}
                    min={new Date().toISOString().slice(0, 16)}
                    className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground block mb-1">On Expiry</label>
                  <select value={expiryAction} onChange={e => setExpiryAction(e.target.value as 'REMOVE' | 'NOTIFY_ONLY')} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                    <option value="REMOVE">Auto-Remove Role</option>
                    <option value="NOTIFY_ONLY">Notify Only (keep role)</option>
                  </select>
                </div>
              </div>
            )}
          </div>

          <div>
            <label className="text-xs text-muted-foreground block mb-1">Justification</label>
            <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Why is this role needed?" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleAssign} disabled={assignMutation.isPending} className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm font-medium hover:bg-primary/90 disabled:opacity-50">
              {assignMutation.isPending ? 'Submitting...' : 'Submit'}
            </button>
            <button onClick={() => { setShowAssignDialog(false); setSodCheck(null) }} className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm">Cancel</button>
          </div>
          {assignMutation.isError && <p className="text-red-500 text-xs">{(assignMutation.error as Error).message}</p>}
        </div>
      )}

      {/* Copy Roles Dialog */}
      {showCopyDialog && (
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Copy className="w-4 h-4" />
            Copy Roles from User
            <span aria-label="Railguarded"><Shield className="w-3 h-3 text-yellow-500 ml-1" /></span>
          </h3>
          <p className="text-xs text-muted-foreground">
            Copy all assigned roles from a source user to a target user. Existing roles on the target user will be skipped.
            Each role goes through Railguard approval.
          </p>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Copy FROM (Source User)</label>
              <select value={sourceUserId} onChange={e => setSourceUserId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select source user...</option>
                {users?.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Copy TO (Target User)</label>
              <select value={targetUserId} onChange={e => setTargetUserId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select target user...</option>
                {users?.items.filter(u => u.id !== sourceUserId).map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Justification</label>
            <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Reason for copying roles" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleCopyRoles} disabled={copyMutation.isPending || !sourceUserId || !targetUserId} className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm font-medium hover:bg-primary/90 disabled:opacity-50">
              {copyMutation.isPending ? 'Copying...' : 'Copy Roles'}
            </button>
            <button onClick={() => setShowCopyDialog(false)} className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm">Cancel</button>
          </div>
          {copyMutation.isSuccess && (
            <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 text-xs rounded p-2">
              Copied {copyMutation.data.roles_copied} role(s) from source to target user.
            </div>
          )}
          {copyMutation.isError && <p className="text-red-500 text-xs">{(copyMutation.error as Error).message}</p>}
        </div>
      )}

      {/* Apply Profile Dialog */}
      {showApplyProfileDialog && (
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <UserCog className="w-4 h-4" />
            Apply Role Profile
            <span aria-label="Railguarded"><Shield className="w-3 h-3 text-yellow-500 ml-1" /></span>
          </h3>
          <p className="text-xs text-muted-foreground">
            Apply a pre-defined role profile to a user. All roles in the profile will be individually submitted through Railguard.
          </p>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-muted-foreground block mb-1">User</label>
              <select value={selectedUserId} onChange={e => setSelectedUserId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select user...</option>
                {users?.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Role Profile</label>
              <select value={selectedProfileId} onChange={e => setSelectedProfileId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select profile...</option>
                {profiles?.items?.filter(p => p.is_active).map(p => (
                  <option key={p.id} value={p.id}>{p.name} ({p.module}) — {p.items.length} roles</option>
                ))}
              </select>
            </div>
          </div>
          {selectedProfile && (
            <div className="bg-muted/30 border border-border/50 rounded-lg p-3 text-xs space-y-1">
              <div className="font-medium text-foreground">{selectedProfile.name}</div>
              {selectedProfile.description && <p className="text-muted-foreground">{selectedProfile.description}</p>}
              <div className="flex flex-wrap gap-1 mt-1">
                {selectedProfile.items.map((item, i) => (
                  <span key={i} className="px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{item.role_code}</span>
                ))}
              </div>
              {selectedProfile.data_access.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1">
                  <span className="text-muted-foreground font-medium">Data Access:</span>
                  {selectedProfile.data_access.map((da, i) => (
                    <span key={i} className="px-1.5 py-0.5 bg-blue-500/10 rounded text-blue-400">{da.security_context}</span>
                  ))}
                </div>
              )}
            </div>
          )}
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Justification</label>
            <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Reason for applying this profile" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleApplyProfile} disabled={applyProfileMutation.isPending || !selectedUserId || !selectedProfileId} className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm font-medium hover:bg-primary/90 disabled:opacity-50">
              {applyProfileMutation.isPending ? 'Applying...' : 'Apply Profile'}
            </button>
            <button onClick={() => setShowApplyProfileDialog(false)} className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm">Cancel</button>
          </div>
          {applyProfileMutation.isSuccess && (
            <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 text-xs rounded p-2">
              Profile "{applyProfileMutation.data.profile_name}" applied: {applyProfileMutation.data.roles_submitted} role(s) submitted, {applyProfileMutation.data.data_access_submitted} data access submitted.
            </div>
          )}
          {applyProfileMutation.isError && <p className="text-red-500 text-xs">{(applyProfileMutation.error as Error).message}</p>}
        </div>
      )}

      {/* Provision Dialog */}
      {showProvisionDialog && (
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Package className="w-4 h-4" />
            Provision All Roles for Entity
            <span aria-label="High-risk: Railguarded"><Shield className="w-3 h-3 text-red-500 ml-1" /></span>
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-muted-foreground block mb-1">User</label>
              <select value={selectedUserId} onChange={e => setSelectedUserId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select user...</option>
                {users?.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Entity Code</label>
              <input value={entityCode} onChange={e => setEntityCode(e.target.value)} placeholder="e.g., AP_INVOICES" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
            </div>
          </div>
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Justification</label>
            <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Reason for bulk provisioning" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleProvision} disabled={provisionMutation.isPending} className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm font-medium hover:bg-primary/90 disabled:opacity-50">
              {provisionMutation.isPending ? 'Submitting...' : 'Submit'}
            </button>
            <button onClick={() => setShowProvisionDialog(false)} className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm">Cancel</button>
          </div>
          {provisionMutation.isError && <p className="text-red-500 text-xs">{(provisionMutation.error as Error).message}</p>}
        </div>
      )}

      {/* v2 — Expiring Soon Card */}
      {expiringSoonCount > 0 && (
        <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/20 rounded-lg px-4 py-2">
          <Timer className="w-4 h-4 text-amber-500" />
          <span className="text-sm text-amber-500 font-medium">{expiringSoonCount} role assignment{expiringSoonCount > 1 ? 's' : ''} expiring within 7 days</span>
        </div>
      )}

      {/* Dormant Roles Panel */}
      {showDormantOnly && dormantData?.items && dormantData.items.length > 0 && (
        <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Ghost className="w-5 h-5 text-amber-500" />
              <span className="font-medium text-amber-400">
                {dormantData.total} Dormant Role Assignment{dormantData.total > 1 ? 's' : ''}
              </span>
              <span className="text-xs text-muted-foreground">— assigned but not required by any entity mapping</span>
            </div>
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-1.5 text-xs text-muted-foreground cursor-pointer">
                <input
                  type="checkbox"
                  checked={selectedDormant.size === dormantData.items.length}
                  onChange={e => {
                    if (e.target.checked) setSelectedDormant(new Set(dormantData.items.map(d => d.id)))
                    else setSelectedDormant(new Set())
                  }}
                  className="accent-amber-500"
                />
                Select all
              </label>
              <button
                onClick={() => {
                  if (selectedDormant.size === 0) return
                  bulkRemoveDormant.mutate(Array.from(selectedDormant), {
                    onSuccess: (result) => {
                      toast({
                        title: 'Dormant removal submitted',
                        description: `${result.submitted} removal(s) submitted through Railguard`,
                      })
                      setSelectedDormant(new Set())
                    },
                  })
                }}
                disabled={selectedDormant.size === 0 || bulkRemoveDormant.isPending}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 disabled:opacity-50"
              >
                <Trash2 className="w-3 h-3" />
                {bulkRemoveDormant.isPending ? 'Submitting...' : `Request Removal (${selectedDormant.size})`}
              </button>
            </div>
          </div>
          <div className="space-y-1 max-h-[200px] overflow-auto">
            {dormantData.items.map(d => (
              <div key={d.id} className="flex items-center gap-2 text-xs px-2 py-1 rounded hover:bg-amber-500/10">
                <input
                  type="checkbox"
                  checked={selectedDormant.has(d.id)}
                  onChange={e => {
                    const next = new Set(selectedDormant)
                    if (e.target.checked) next.add(d.id)
                    else next.delete(d.id)
                    setSelectedDormant(next)
                  }}
                  className="accent-amber-500"
                />
                <span className="font-mono text-foreground">{d.role_code}</span>
                <span className="text-muted-foreground">user: {d.fusion_user_id?.slice(0, 8)}...</span>
                {d.dormant_since && <span className="text-muted-foreground">since {d.dormant_since}</span>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Assignments Grid */}
      {!assignments?.items?.length && !isLoading ? (
        <div className="space-y-2">
          <div className="flex items-center gap-3">{toolbar}</div>
          <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
            <KeyRound className="w-10 h-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">No role assignments yet</p>
          </div>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['role_code', 'fusion_user_id', 'assignment_status', 'assigned_at', 'assigned_by', 'expires']}
          totalRows={assignments?.total || rows.length}
          isLoading={isLoading}
          toolbarExtra={toolbar}
          defaultPageSize={50}
        />
      )}

      {/* v2 — Extend Expiry Dialog */}
      {extendingId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-card border border-border rounded-xl p-6 w-[400px] shadow-xl">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><Clock className="w-4 h-4" /> Extend Role Assignment</h3>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">New Expiry Date</label>
              <input type="datetime-local" value={extendDate} onChange={e => setExtendDate(e.target.value)}
                min={new Date().toISOString().slice(0, 16)}
                className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
            </div>
            <div className="flex justify-end gap-2 mt-4">
              <button onClick={() => { setExtendingId(null); setExtendDate('') }} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
              <button
                disabled={!extendDate}
                onClick={() => {
                  // Re-assign with new expiry (extend = update expires_at)
                  const assignment = assignments?.items?.find(a => a.id === extendingId)
                  if (assignment && connectionId) {
                    assignMutation.mutate({
                      connection_id: connectionId,
                      fusion_user_id: assignment.fusion_user_id,
                      role_code: assignment.role_code,
                      justification: `Extended expiry to ${extendDate}`,
                      expires_at: new Date(extendDate).toISOString(),
                      expiry_action: 'REMOVE',
                    }, {
                      onSuccess: () => {
                        setExtendingId(null); setExtendDate('')
                        toast({ title: 'Expiry extended', description: `Role expiry updated to ${new Date(extendDate).toLocaleDateString()}` })
                      },
                    })
                  }
                }}
                className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
              >
                Extend
              </button>
            </div>
          </div>
        </div>
      )}

      {/* v2 — Expiry action buttons per row */}
      {assignments?.items && assignments.items.some(a => a.expires_at && a.assignment_status === 'ASSIGNED') && (
        <div className="mt-2 space-y-1">
          {assignments.items.filter(a => a.expires_at && a.assignment_status === 'ASSIGNED').map(a => {
            const exp = formatExpiry(a.expires_at, a.expired_by_system)
            if (!exp) return null
            return (
              <div key={a.id} className="flex items-center justify-between px-3 py-1.5 border border-border rounded-lg bg-card hover:bg-muted/20">
                <div className="flex items-center gap-2 text-xs">
                  <Clock className="w-3 h-3 text-muted-foreground" />
                  <span className="font-mono">{a.role_code}</span>
                  <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${exp.color}`}>{exp.label}</span>
                  <span className="text-muted-foreground">({a.expiry_action || 'REMOVE'})</span>
                </div>
                <button onClick={() => { setExtendingId(a.id); setExtendDate('') }}
                  className="text-xs text-primary hover:underline flex items-center gap-1">
                  <RefreshCw className="w-3 h-3" /> Extend
                </button>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default function AssignmentsTab() {
  const [subTab, setSubTab] = useState<AssignSubTab>('individual')

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-1 border-b border-border pb-0">
        {ASSIGN_SUB_TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`flex items-center gap-1.5 px-3 py-2 text-sm font-medium border-b-2 transition-colors ${
              subTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {subTab === 'individual' && <IndividualAssignmentsSection />}
      {subTab === 'bulk' && <BulkOperationsSection />}
      {subTab === 'elevated' && <ElevatedAccessPanel />}
      {subTab === 'ebs' && <EBSImportPanel />}
    </div>
  )
}
