/**
 * DFSecure Users Tab — Browse discovered Oracle Fusion users.
 * Uses OracleDataGrid for consistent data viewing.
 */
import { useState, useMemo } from 'react'
import { Users, RefreshCw, Loader2, Download, AlertTriangle, ShieldOff, ShieldCheck, FlaskConical, GitBranch, Brain, X } from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureUsers,
  useDFSecureDiscoverUsers,
  useDFSecureLeavers,
  useDFSecureRevokeLeaver,
  useDFSecureRetainLeaver,
  useDFSecureRoleAssignments,
  useDFSecureBatchAssessRisk,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'
import { SoDSimulationPanel } from './SoDSection'
import { RoleHierarchySideSheet } from './RoleMatrixTab'
import AIRiskPanel from './AIRiskPanel'

const LIFECYCLE_BADGE: Record<string, { color: string; label: string }> = {
  ACTIVE: { color: 'bg-emerald-500/20 text-emerald-400', label: 'Active' },
  LEAVER_DETECTED: { color: 'bg-amber-500/20 text-amber-400', label: 'Leaver Detected' },
  ROLES_REVOKED: { color: 'bg-red-500/20 text-red-400', label: 'Roles Revoked' },
  ARCHIVED: { color: 'bg-zinc-500/20 text-zinc-400', label: 'Archived' },
}

export default function UsersTab() {
  const { data: connections } = useDFSecureConnections()
  const [selectedConn, setSelectedConn] = useState<string>('')
  const discoverMutation = useDFSecureDiscoverUsers()
  const revokeMutation = useDFSecureRevokeLeaver()
  const retainMutation = useDFSecureRetainLeaver()
  const [whatIfUserId, setWhatIfUserId] = useState<string | null>(null)
  const [expandHierarchyUserId, setExpandHierarchyUserId] = useState<string | null>(null)
  const [hierarchyRole, setHierarchyRole] = useState<{ roleId: string; roleCode: string; roleName: string } | null>(null)
  const [riskPanelUserId, setRiskPanelUserId] = useState<string | null>(null)
  const batchAssessMutation = useDFSecureBatchAssessRisk()

  const { data: usersData, isLoading, refetch } = useDFSecureUsers(
    selectedConn || undefined,
    { limit: 500 }
  )

  const { data: leaversData } = useDFSecureLeavers(
    selectedConn ? { connection_id: selectedConn, lifecycle_status: 'LEAVER_DETECTED' } : undefined,
  )

  const handleDiscover = () => {
    if (!selectedConn) return
    discoverMutation.mutate({ connection_id: selectedConn })
  }

  const rows = useMemo(() => {
    if (!usersData?.items) return []
    return usersData.items.map(user => {
      const lifecycle = (user as unknown as Record<string, unknown>).lifecycle_status as string || 'ACTIVE'
      const badge = LIFECYCLE_BADGE[lifecycle] || LIFECYCLE_BADGE.ACTIVE
      const riskScore = (user as unknown as Record<string, unknown>).risk_score as number | null
      return {
        id: user.id,
        username: user.username,
        display_name: user.display_name || '—',
        email: user.email || '—',
        user_category: user.user_category || '—',
        account_status: user.account_status || '—',
        lifecycle_status: badge.label,
        risk_score: riskScore != null ? `${riskScore}` : '—',
        _risk_score_raw: riskScore,
        person_number: user.person_number || '—',
        business_unit: user.business_unit || '—',
        last_synced_at: user.last_synced_at ? new Date(user.last_synced_at).toLocaleString() : '—',
      }
    })
  }, [usersData])

  if (!connections?.items.length) {
    return (
      <div className="flex items-center justify-center h-64 text-muted-foreground">
        <div className="text-center">
          <Users className="w-12 h-12 mx-auto mb-3 opacity-30" />
          <p className="text-lg font-medium">No connections configured</p>
          <p className="text-sm mt-1">Go to Settings to add an Oracle Fusion connection first</p>
        </div>
      </div>
    )
  }

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={selectedConn} onChange={e => setSelectedConn(e.target.value)}
        className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background min-w-[200px]">
        <option value="">Select connection...</option>
        {connections.items.map(c => (
          <option key={c.id} value={c.id}>{c.name} {c.environment ? `(${c.environment})` : ''}</option>
        ))}
      </select>

      <button onClick={handleDiscover} disabled={!selectedConn || discoverMutation.isPending}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
        {discoverMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
        Discover
      </button>

      {selectedConn && (
        <>
          <button onClick={() => refetch()} className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50">
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={() => batchAssessMutation.mutate(selectedConn)}
            disabled={batchAssessMutation.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-violet-600 text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {batchAssessMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
            AI Risk Assess
          </button>
        </>
      )}
    </div>
  )

  if (!selectedConn) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">{toolbar}</div>
        <div className="text-center text-muted-foreground py-12">Select a connection to view users</div>
      </div>
    )
  }

  const pendingLeavers = leaversData?.items || []

  return (
    <div className="space-y-2">
      {discoverMutation.isSuccess && (
        <div className="px-3 py-2 text-sm bg-emerald-500/10 text-emerald-600 border border-emerald-500/20 rounded-lg">
          User discovery started successfully. Results will appear shortly — refresh the page to see discovered users.
        </div>
      )}

      {/* Leaver alert banner */}
      {pendingLeavers.length > 0 && (
        <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg">
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className="w-5 h-5 text-amber-500" />
            <span className="font-medium text-amber-400">
              {pendingLeavers.length} Leaver(s) Detected — Active roles require action
            </span>
          </div>
          <div className="space-y-1.5 ml-7">
            {pendingLeavers.slice(0, 5).map(u => (
              <div key={u.id} className="flex items-center justify-between text-sm">
                <span>
                  <span className="font-medium">{u.username}</span>
                  <span className="text-muted-foreground ml-2">({u.account_status}) — {u.active_role_count} active role(s)</span>
                </span>
                <div className="flex gap-1.5">
                  <button
                    onClick={() => revokeMutation.mutate(u.id)}
                    disabled={revokeMutation.isPending}
                    className="flex items-center gap-1 px-2 py-0.5 text-xs rounded bg-red-500/20 text-red-400 hover:bg-red-500/30"
                  >
                    <ShieldOff className="w-3 h-3" /> Revoke All
                  </button>
                  <button
                    onClick={() => retainMutation.mutate(u.id)}
                    disabled={retainMutation.isPending}
                    className="flex items-center gap-1 px-2 py-0.5 text-xs rounded bg-zinc-500/20 text-zinc-400 hover:bg-zinc-500/30"
                  >
                    <ShieldCheck className="w-3 h-3" /> Retain
                  </button>
                </div>
              </div>
            ))}
            {pendingLeavers.length > 5 && (
              <div className="text-xs text-muted-foreground">...and {pendingLeavers.length - 5} more</div>
            )}
          </div>
        </div>
      )}

      <OracleDataGrid
        rows={rows}
        columns={['username', 'display_name', 'email', 'user_category', 'account_status', 'lifecycle_status', 'risk_score', 'business_unit', 'last_synced_at']}
        totalRows={usersData?.total || rows.length}
        isLoading={isLoading}
        toolbarExtra={toolbar}
        defaultPageSize={100}
      />

      {/* AI Risk user picker */}
      {usersData?.items && usersData.items.length > 0 && (
        <div className="flex items-center gap-3 mt-4">
          <h4 className="text-sm font-semibold flex items-center gap-1.5">
            <Brain className="w-4 h-4 text-violet-500" />
            AI Risk Detail
          </h4>
          <select
            onChange={e => setRiskPanelUserId(e.target.value || null)}
            value={riskPanelUserId || ''}
            className="bg-background border border-border rounded px-2 py-1 text-sm min-w-[200px]"
          >
            <option value="">Select a user to assess...</option>
            {usersData.items.map(u => (
              <option key={u.id} value={u.id}>{u.username} — {u.display_name || u.email || ''}</option>
            ))}
          </select>
        </div>
      )}

      {/* What-If SoD Simulation */}
      {usersData?.items && usersData.items.length > 0 && (
        <div className="space-y-2 mt-4">
          <div className="flex items-center gap-3">
            <h4 className="text-sm font-semibold flex items-center gap-1.5">
              <FlaskConical className="w-4 h-4 text-violet-500" />
              SoD What-If Analysis
            </h4>
            {!whatIfUserId ? (
              <select onChange={e => setWhatIfUserId(e.target.value || null)} value={whatIfUserId || ''}
                className="bg-background border border-border rounded px-2 py-1 text-sm min-w-[200px]">
                <option value="">Select a user to simulate...</option>
                {usersData.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name || u.email || ''}</option>)}
              </select>
            ) : (
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">
                  User: <span className="font-medium text-foreground">{usersData.items.find(u => u.id === whatIfUserId)?.username}</span>
                </span>
                <button onClick={() => setWhatIfUserId(null)} className="text-xs text-muted-foreground hover:text-foreground underline">
                  Change
                </button>
              </div>
            )}
          </div>
          {whatIfUserId && (
            <SoDSimulationPanel prefillUserId={whatIfUserId} prefillConnectionId={selectedConn} />
          )}
        </div>
      )}

      {/* Expand Hierarchy for user's assigned roles */}
      {usersData?.items && usersData.items.length > 0 && (
        <div className="space-y-2 mt-4">
          <div className="flex items-center gap-3">
            <h4 className="text-sm font-semibold flex items-center gap-1.5">
              <GitBranch className="w-4 h-4 text-blue-500" />
              Expand Role Hierarchy
            </h4>
            {!expandHierarchyUserId ? (
              <select onChange={e => setExpandHierarchyUserId(e.target.value || null)} value={expandHierarchyUserId || ''}
                className="bg-background border border-border rounded px-2 py-1 text-sm min-w-[200px]">
                <option value="">Select a user to view roles...</option>
                {usersData.items.map(u => <option key={u.id} value={u.id}>{u.username} — {u.display_name || u.email || ''}</option>)}
              </select>
            ) : (
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">
                  User: <span className="font-medium text-foreground">{usersData.items.find(u => u.id === expandHierarchyUserId)?.username}</span>
                </span>
                <button onClick={() => setExpandHierarchyUserId(null)} className="text-xs text-muted-foreground hover:text-foreground underline">
                  Change
                </button>
              </div>
            )}
          </div>
          {expandHierarchyUserId && selectedConn && (
            <UserRoleHierarchyList userId={expandHierarchyUserId} connectionId={selectedConn} onViewHierarchy={setHierarchyRole} />
          )}
        </div>
      )}

      {/* Side Sheet for role hierarchy */}
      {hierarchyRole && selectedConn && (
        <RoleHierarchySideSheet
          roleId={hierarchyRole.roleId}
          roleCode={hierarchyRole.roleCode}
          roleName={hierarchyRole.roleName}
          connectionId={selectedConn}
          onClose={() => setHierarchyRole(null)}
        />
      )}

      {/* AI Risk Assessment Side Panel */}
      {riskPanelUserId && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div className="absolute inset-0 bg-black/40" onClick={() => setRiskPanelUserId(null)} />
          <div className="relative w-full max-w-lg bg-background border-l border-border shadow-2xl overflow-y-auto p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold flex items-center gap-2">
                <Brain className="w-5 h-5 text-violet-500" />
                AI Risk Assessment
              </h2>
              <button onClick={() => setRiskPanelUserId(null)} className="p-1 rounded hover:bg-muted">
                <X className="w-5 h-5" />
              </button>
            </div>
            <AIRiskPanel
              userId={riskPanelUserId}
              currentScore={(usersData?.items?.find(u => u.id === riskPanelUserId) as unknown as Record<string, unknown>)?.risk_score as number | null}
              assessedAt={(usersData?.items?.find(u => u.id === riskPanelUserId) as unknown as Record<string, unknown>)?.risk_assessed_at as string | null}
            />
          </div>
        </div>
      )}
    </div>
  )
}

/** Shows a user's assigned roles with "Expand Hierarchy" buttons */
function UserRoleHierarchyList({
  userId,
  connectionId,
  onViewHierarchy,
}: {
  userId: string
  connectionId: string
  onViewHierarchy: (role: { roleId: string; roleCode: string; roleName: string }) => void
}) {
  const { data: assignments, isLoading } = useDFSecureRoleAssignments({
    connection_id: connectionId,
    fusion_user_id: userId,
    status: 'ASSIGNED',
  })

  if (isLoading) return <div className="text-sm text-muted-foreground py-2"><Loader2 className="w-4 h-4 animate-spin inline mr-1" />Loading assignments...</div>
  if (!assignments?.items?.length) return <div className="text-sm text-muted-foreground py-2">No active role assignments</div>

  return (
    <div className="border border-border rounded-lg bg-card overflow-hidden">
      <table className="w-full text-xs">
        <thead className="bg-muted/30">
          <tr>
            <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Role Code</th>
            <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Status</th>
            <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Assigned</th>
            <th className="px-3 py-1.5 w-24"></th>
          </tr>
        </thead>
        <tbody>
          {assignments.items.map(a => (
            <tr key={a.id} className="border-t border-border/50 hover:bg-muted/20">
              <td className="px-3 py-1.5 font-mono">{a.role_code}</td>
              <td className="px-3 py-1.5">{a.assignment_status}</td>
              <td className="px-3 py-1.5">{a.assigned_at ? new Date(a.assigned_at).toLocaleDateString() : '—'}</td>
              <td className="px-3 py-1.5 text-right">
                <button
                  onClick={() => onViewHierarchy({ roleId: a.role_id || a.id, roleCode: a.role_code, roleName: a.role_code })}
                  className="text-primary hover:underline flex items-center gap-1 text-xs ml-auto"
                >
                  <GitBranch className="w-3 h-3" /> Hierarchy
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
