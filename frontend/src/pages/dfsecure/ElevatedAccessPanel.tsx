/**
 * DFSecure — Elevated/Firefighter Access Panel
 * Request temporary elevated roles, view active sessions with countdowns, and review history.
 */
import { useState, useEffect } from 'react'
import {
  Flame, Clock, X, Send, Loader2, ShieldAlert, History, AlertTriangle,
  CheckCircle, XCircle, Timer,
} from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureActiveElevatedSessions,
  useDFSecureElevatedHistory,
  useDFSecureRequestElevatedAccess,
  useDFSecureRevokeElevatedSession,
  useDFSecureUsers,
  useDFSecureRoles,
} from '../../hooks/useDFSecure'
import type { ElevatedAccessSession } from '../../hooks/useDFSecure'

const DURATION_OPTIONS = [
  { value: 1, label: '1 hour' },
  { value: 2, label: '2 hours' },
  { value: 4, label: '4 hours' },
  { value: 8, label: '8 hours' },
  { value: 12, label: '12 hours' },
  { value: 24, label: '24 hours' },
]

export default function ElevatedAccessPanel() {
  const [connectionId, setConnectionId] = useState<string>('')
  const [showRequestForm, setShowRequestForm] = useState(false)
  const [view, setView] = useState<'active' | 'history'>('active')
  const { data: connections } = useDFSecureConnections()
  const { data: activeSessions } = useDFSecureActiveElevatedSessions(connectionId || undefined)
  const { data: history } = useDFSecureElevatedHistory({
    connection_id: connectionId || undefined,
  })

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-orange-500">
            <Flame className="w-5 h-5" />
            <h3 className="text-lg font-semibold">Elevated Access</h3>
          </div>
          <select
            value={connectionId}
            onChange={e => setConnectionId(e.target.value)}
            className="bg-card border border-border rounded-lg px-3 py-1.5 text-sm"
          >
            <option value="">All Connections</option>
            {connections?.items.map(c => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex rounded-lg border border-border overflow-hidden">
            <button
              onClick={() => setView('active')}
              className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium transition-colors ${view === 'active' ? 'bg-primary text-primary-foreground' : 'bg-card text-muted-foreground'}`}
            >
              <ShieldAlert className="w-3.5 h-3.5" /> Active ({activeSessions?.total ?? 0})
            </button>
            <button
              onClick={() => setView('history')}
              className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium transition-colors ${view === 'history' ? 'bg-primary text-primary-foreground' : 'bg-card text-muted-foreground'}`}
            >
              <History className="w-3.5 h-3.5" /> History
            </button>
          </div>
          <button
            onClick={() => setShowRequestForm(true)}
            className="flex items-center gap-2 px-4 py-1.5 bg-orange-500 text-white rounded-lg text-sm font-medium hover:bg-orange-600 transition-colors"
          >
            <Flame className="w-4 h-4" /> Request Access
          </button>
        </div>
      </div>

      {/* Active Sessions */}
      {view === 'active' && (
        <ActiveSessionsList sessions={activeSessions?.items || []} />
      )}

      {/* History */}
      {view === 'history' && (
        <HistoryList items={history?.items || []} />
      )}

      {/* Request Form Modal */}
      {showRequestForm && (
        <RequestFormModal
          connectionId={connectionId}
          onClose={() => setShowRequestForm(false)}
          onSubmitted={() => setShowRequestForm(false)}
        />
      )}
    </div>
  )
}

/* ── Active Sessions with Countdown ──────────────── */

function ActiveSessionsList({ sessions }: { sessions: ElevatedAccessSession[] }) {
  const revokeMut = useDFSecureRevokeElevatedSession()

  if (!sessions.length) {
    return (
      <div className="text-center py-12 text-muted-foreground text-sm">
        No active elevated access sessions.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {sessions.map(s => (
        <div key={s.id} className="bg-card border border-orange-500/30 rounded-xl p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <Flame className="w-4 h-4 text-orange-500" />
                <span className="text-sm font-semibold">{s.role_codes.join(', ')}</span>
                <span className="px-2 py-0.5 text-[10px] bg-orange-500/10 text-orange-500 font-medium rounded-full">
                  ACTIVE
                </span>
              </div>
              <p className="text-xs text-muted-foreground">
                User: {s.fusion_user_id} · Duration: {s.duration_hours}h
                {s.ticket_reference && <> · Ticket: {s.ticket_reference}</>}
              </p>
              <p className="text-xs text-muted-foreground mt-1 truncate">
                {s.justification}
              </p>
              <div className="mt-2">
                <CountdownTimer expiresAt={s.expires_at} />
              </div>
            </div>
            <button
              onClick={() => revokeMut.mutate(s.id)}
              disabled={revokeMut.isPending}
              className="flex-shrink-0 flex items-center gap-1.5 px-3 py-1.5 text-xs border border-red-500/30 text-red-500 rounded-lg hover:bg-red-500/10 transition-colors"
            >
              <XCircle className="w-3.5 h-3.5" /> Revoke
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}

function CountdownTimer({ expiresAt }: { expiresAt?: string | null }) {
  const [remaining, setRemaining] = useState('')
  const [isUrgent, setIsUrgent] = useState(false)

  useEffect(() => {
    if (!expiresAt) return

    const update = () => {
      const diff = new Date(expiresAt).getTime() - Date.now()
      if (diff <= 0) {
        setRemaining('Expired')
        setIsUrgent(true)
        return
      }
      const h = Math.floor(diff / 3600000)
      const m = Math.floor((diff % 3600000) / 60000)
      const s = Math.floor((diff % 60000) / 1000)
      setRemaining(`${h}h ${m}m ${s}s`)
      setIsUrgent(diff < 900000) // < 15 min
    }

    update()
    const interval = setInterval(update, 1000)
    return () => clearInterval(interval)
  }, [expiresAt])

  if (!expiresAt) return null

  return (
    <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-mono font-medium ${isUrgent ? 'bg-red-500/10 text-red-500' : 'bg-orange-500/10 text-orange-500'}`}>
      <Timer className="w-3.5 h-3.5" />
      {remaining}
    </div>
  )
}

/* ── History ─────────────────────────────────────── */

function HistoryList({ items }: { items: ElevatedAccessSession[] }) {
  const statusConfig: Record<string, { color: string; icon: React.ElementType }> = {
    ACTIVE: { color: 'bg-orange-500/10 text-orange-500', icon: Flame },
    EXPIRED: { color: 'bg-gray-500/10 text-gray-400', icon: Clock },
    REVOKED: { color: 'bg-red-500/10 text-red-500', icon: XCircle },
    PENDING_APPROVAL: { color: 'bg-yellow-500/10 text-yellow-500', icon: AlertTriangle },
    APPROVED: { color: 'bg-emerald-500/10 text-emerald-500', icon: CheckCircle },
  }

  if (!items.length) {
    return <div className="text-center py-12 text-muted-foreground text-sm">No elevated access history.</div>
  }

  return (
    <div className="space-y-2">
      {items.map(s => {
        const cfg = statusConfig[s.status] || statusConfig.EXPIRED
        const StatusIcon = cfg.icon
        return (
          <div key={s.id} className="bg-card border border-border rounded-xl p-4">
            <div className="flex items-center gap-2 mb-1">
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 text-[10px] font-medium rounded-full ${cfg.color}`}>
                <StatusIcon className="w-3 h-3" /> {s.status}
              </span>
              <span className="text-sm font-medium">{s.role_codes.join(', ')}</span>
              <span className="text-xs text-muted-foreground ml-auto">{s.duration_hours}h</span>
            </div>
            <p className="text-xs text-muted-foreground truncate">{s.justification}</p>
            <div className="flex items-center gap-3 mt-1.5 text-[10px] text-muted-foreground/60">
              <span>Requested: {new Date(s.created_at).toLocaleString()}</span>
              {s.started_at && <span>Started: {new Date(s.started_at).toLocaleString()}</span>}
              {s.ended_at && <span>Ended: {new Date(s.ended_at).toLocaleString()}</span>}
              {s.ended_reason && <span>({s.ended_reason})</span>}
            </div>
          </div>
        )
      })}
    </div>
  )
}

/* ── Request Form Modal ──────────────────────────── */

function RequestFormModal({
  connectionId,
  onClose,
  onSubmitted,
}: {
  connectionId: string
  onClose: () => void
  onSubmitted: () => void
}) {
  const [selectedConnId, setSelectedConnId] = useState(connectionId || '')
  const [fusionUserId, setFusionUserId] = useState('')
  const [userSearch, setUserSearch] = useState('')
  const [showUserDropdown, setShowUserDropdown] = useState(false)
  const [selectedRoles, setSelectedRoles] = useState<string[]>([])
  const [roleSearch, setRoleSearch] = useState('')
  const [justification, setJustification] = useState('')
  const [durationHours, setDurationHours] = useState(4)
  const [ticketRef, setTicketRef] = useState('')

  const { data: connections } = useDFSecureConnections()
  const effectiveConnId = selectedConnId || connections?.items[0]?.id || ''
  const { data: users } = useDFSecureUsers(effectiveConnId || undefined, { search: userSearch || undefined, limit: 15 })
  const { data: roles } = useDFSecureRoles({ search: roleSearch || undefined })
  const submitMut = useDFSecureRequestElevatedAccess()

  const handleSubmit = () => {
    if (!effectiveConnId || !fusionUserId || !justification || selectedRoles.length === 0) return
    submitMut.mutate({
      connection_id: effectiveConnId,
      fusion_user_id: fusionUserId,
      role_codes: selectedRoles,
      justification,
      duration_hours: durationHours,
      ticket_reference: ticketRef || null,
    }, {
      onSuccess: () => onSubmitted(),
    })
  }

  const toggleRole = (code: string) => {
    setSelectedRoles(prev =>
      prev.includes(code) ? prev.filter(r => r !== code) : [...prev, code]
    )
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4" onClick={onClose}>
      <div className="bg-card border border-border rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-border">
          <div className="flex items-center gap-2 text-orange-500">
            <Flame className="w-5 h-5" />
            <h3 className="text-lg font-semibold">Request Elevated Access</h3>
          </div>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground"><X className="w-5 h-5" /></button>
        </div>

        <div className="p-4 space-y-4">
          {/* Connection */}
          {!connectionId && (
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Connection</label>
              <select
                value={selectedConnId}
                onChange={e => setSelectedConnId(e.target.value)}
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
              >
                <option value="">Select...</option>
                {connections?.items.map(c => (
                  <option key={c.id} value={c.id}>{c.name} ({c.environment})</option>
                ))}
              </select>
            </div>
          )}

          {/* Target User */}
          <div className="relative">
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Target User</label>
            <input
              value={userSearch}
              onChange={e => { setUserSearch(e.target.value); setShowUserDropdown(true) }}
              onFocus={() => setShowUserDropdown(true)}
              placeholder="Search user..."
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
            />
            {fusionUserId && <p className="text-xs text-emerald-500 mt-1">Selected: {fusionUserId}</p>}
            {showUserDropdown && users?.items && users.items.length > 0 && (
              <div className="absolute z-10 top-full mt-1 w-full bg-card border border-border rounded-lg shadow-lg max-h-32 overflow-y-auto">
                {users.items.map(u => (
                  <button
                    key={u.id}
                    onClick={() => { setFusionUserId(u.id); setUserSearch(u.username); setShowUserDropdown(false) }}
                    className="w-full text-left px-3 py-1.5 text-sm hover:bg-muted/50"
                  >
                    <span className="font-medium">{u.username}</span>
                    {u.display_name && <span className="text-muted-foreground ml-2">{u.display_name}</span>}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Role Selection */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Elevated Roles</label>
            <input
              value={roleSearch}
              onChange={e => setRoleSearch(e.target.value)}
              placeholder="Search roles..."
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm mb-2"
            />
            {selectedRoles.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mb-2">
                {selectedRoles.map(r => (
                  <span key={r} className="inline-flex items-center gap-1 px-2 py-0.5 text-xs bg-orange-500/10 text-orange-500 rounded-full">
                    {r}
                    <button onClick={() => toggleRole(r)}><X className="w-2.5 h-2.5" /></button>
                  </span>
                ))}
              </div>
            )}
            <div className="max-h-32 overflow-y-auto border border-border rounded-lg">
              {roles?.items.slice(0, 20).map(r => (
                <button
                  key={r.id}
                  onClick={() => toggleRole(r.role_code)}
                  className={`w-full text-left px-3 py-1.5 text-sm border-b border-border/50 last:border-0 transition-colors ${selectedRoles.includes(r.role_code) ? 'bg-orange-500/10' : 'hover:bg-muted/30'}`}
                >
                  <span className="font-medium">{r.role_code}</span>
                  <span className="text-muted-foreground ml-2 text-xs">{r.role_name}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Duration */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Duration</label>
            <div className="flex flex-wrap gap-2">
              {DURATION_OPTIONS.map(d => (
                <button
                  key={d.value}
                  onClick={() => setDurationHours(d.value)}
                  className={`px-3 py-1.5 text-xs rounded-lg border transition-colors ${durationHours === d.value ? 'border-orange-500 bg-orange-500/10 text-orange-500 font-medium' : 'border-border text-muted-foreground hover:border-muted-foreground/30'}`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          {/* Justification */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Justification *</label>
            <textarea
              value={justification}
              onChange={e => setJustification(e.target.value)}
              rows={2}
              placeholder="Business reason for elevated access..."
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm resize-none"
            />
          </div>

          {/* Ticket Reference */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Ticket Reference (optional)</label>
            <input
              value={ticketRef}
              onChange={e => setTicketRef(e.target.value)}
              placeholder="e.g. INC0012345 or JIRA-123"
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
            />
          </div>

          {/* Warning */}
          <div className="flex items-start gap-2 p-3 bg-orange-500/5 border border-orange-500/20 rounded-lg">
            <AlertTriangle className="w-4 h-4 text-orange-500 mt-0.5 flex-shrink-0" />
            <p className="text-xs text-orange-500">
              Elevated access requires dual approval and is fully audit-logged. Sessions auto-expire after the selected duration.
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t border-border">
          <button onClick={onClose} className="px-4 py-2 text-sm text-muted-foreground hover:text-foreground">Cancel</button>
          <button
            onClick={handleSubmit}
            disabled={!effectiveConnId || !fusionUserId || !justification || selectedRoles.length === 0 || submitMut.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-orange-500 text-white rounded-lg text-sm font-medium hover:bg-orange-600 disabled:opacity-50 transition-colors"
          >
            {submitMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Submit Request
          </button>
        </div>
        {submitMut.isError && (
          <div className="px-4 pb-3 text-xs text-red-500">{(submitMut.error as Error).message}</div>
        )}
      </div>
    </div>
  )
}
