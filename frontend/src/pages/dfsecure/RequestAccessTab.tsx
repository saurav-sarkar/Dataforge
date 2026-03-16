/**
 * DFSecure — Self-Service Access Request Tab
 * Role catalog browser, SoD pre-check, request submission, and My Requests tracker.
 */
import { useState } from 'react'
import {
  Search, ShoppingCart, Send, X, AlertTriangle, CheckCircle, Clock, XCircle,
  ChevronDown, Loader2, BookOpen, ListChecks,
} from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureRoleCatalog,
  useDFSecureSubmitAccessRequest,
  useDFSecureMyRequests,
  useDFSecureWithdrawRequest,
  useDFSecureSimulateSoD,
  useDFSecureUsers,
} from '../../hooks/useDFSecure'

type SubView = 'catalog' | 'my-requests'

export default function RequestAccessTab() {
  const [subView, setSubView] = useState<SubView>('catalog')
  const [connectionId, setConnectionId] = useState<string>('')
  const { data: connections } = useDFSecureConnections()

  return (
    <div className="space-y-4">
      {/* Connection picker + sub-navigation */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-2">
          <select
            value={connectionId}
            onChange={e => setConnectionId(e.target.value)}
            className="bg-card border border-border rounded-lg px-3 py-2 text-sm"
          >
            <option value="">All Connections</option>
            {connections?.items.map(c => (
              <option key={c.id} value={c.id}>{c.name} ({c.environment})</option>
            ))}
          </select>
        </div>
        <div className="flex rounded-lg border border-border overflow-hidden">
          <button
            onClick={() => setSubView('catalog')}
            className={`flex items-center gap-1.5 px-4 py-2 text-sm font-medium transition-colors ${subView === 'catalog' ? 'bg-primary text-primary-foreground' : 'bg-card text-muted-foreground hover:text-foreground'}`}
          >
            <BookOpen className="w-4 h-4" /> Role Catalog
          </button>
          <button
            onClick={() => setSubView('my-requests')}
            className={`flex items-center gap-1.5 px-4 py-2 text-sm font-medium transition-colors ${subView === 'my-requests' ? 'bg-primary text-primary-foreground' : 'bg-card text-muted-foreground hover:text-foreground'}`}
          >
            <ListChecks className="w-4 h-4" /> My Requests
          </button>
        </div>
      </div>

      {subView === 'catalog' && <CatalogView connectionId={connectionId} />}
      {subView === 'my-requests' && <MyRequestsView connectionId={connectionId} />}
    </div>
  )
}

/* ── Role Catalog + Request Form ──────────────────── */

function CatalogView({ connectionId }: { connectionId: string }) {
  const [search, setSearch] = useState('')
  const [moduleFilter, setModuleFilter] = useState('')
  const [cart, setCart] = useState<{ role_code: string; role_name: string }[]>([])
  const [showRequestForm, setShowRequestForm] = useState(false)

  const { data: catalog, isLoading } = useDFSecureRoleCatalog({
    search: search || undefined,
    module: moduleFilter || undefined,
    limit: 100,
  })

  const modules = [...new Set(catalog?.items.map(r => r.module).filter(Boolean) as string[])]

  const addToCart = (role_code: string, role_name: string) => {
    if (!cart.some(c => c.role_code === role_code)) {
      setCart([...cart, { role_code, role_name }])
    }
  }

  const removeFromCart = (role_code: string) => {
    setCart(cart.filter(c => c.role_code !== role_code))
  }

  return (
    <>
      {/* Search + Filter bar */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search roles by code, name, or description..."
            className="w-full bg-card border border-border rounded-lg pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select
          value={moduleFilter}
          onChange={e => setModuleFilter(e.target.value)}
          className="bg-card border border-border rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All Modules</option>
          {modules.map(m => <option key={m} value={m}>{m}</option>)}
        </select>
        {cart.length > 0 && (
          <button
            onClick={() => setShowRequestForm(true)}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
          >
            <ShoppingCart className="w-4 h-4" />
            Request {cart.length} Role{cart.length > 1 ? 's' : ''}
          </button>
        )}
      </div>

      {/* Cart chips */}
      {cart.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {cart.map(c => (
            <span key={c.role_code} className="inline-flex items-center gap-1.5 px-3 py-1 bg-primary/10 text-primary text-xs font-medium rounded-full">
              {c.role_code}
              <button onClick={() => removeFromCart(c.role_code)} className="hover:text-primary/70">
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Role catalog grid */}
      {isLoading ? (
        <div className="flex items-center justify-center py-12 text-muted-foreground">
          <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading catalog...
        </div>
      ) : !catalog?.items.length ? (
        <div className="text-center py-12 text-muted-foreground text-sm">
          {search ? 'No roles match your search.' : 'No roles in catalog. Seed requirements first.'}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {catalog.items.map(role => {
            const inCart = cart.some(c => c.role_code === role.role_code)
            return (
              <div
                key={role.id}
                className={`bg-card border rounded-xl p-4 transition-colors ${inCart ? 'border-primary bg-primary/5' : 'border-border hover:border-muted-foreground/30'}`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold truncate">{role.role_code}</p>
                    <p className="text-xs text-muted-foreground truncate">{role.role_name}</p>
                  </div>
                  <button
                    onClick={() => inCart ? removeFromCart(role.role_code) : addToCart(role.role_code, role.role_name)}
                    className={`flex-shrink-0 p-1.5 rounded-lg text-xs font-medium transition-colors ${inCart
                      ? 'bg-primary/10 text-primary hover:bg-primary/20'
                      : 'bg-muted text-muted-foreground hover:bg-muted/80'
                    }`}
                  >
                    {inCart ? <CheckCircle className="w-4 h-4" /> : <ShoppingCart className="w-4 h-4" />}
                  </button>
                </div>
                {role.description && (
                  <p className="text-xs text-muted-foreground mt-2 line-clamp-2">{role.description}</p>
                )}
                <div className="flex items-center gap-2 mt-2 flex-wrap">
                  {role.module && (
                    <span className="px-2 py-0.5 text-[10px] bg-muted text-muted-foreground rounded-full">{role.module}</span>
                  )}
                  {role.role_type && (
                    <span className="px-2 py-0.5 text-[10px] bg-muted text-muted-foreground rounded-full">{role.role_type}</span>
                  )}
                  {role.entity_codes.length > 0 && (
                    <span className="px-2 py-0.5 text-[10px] bg-blue-500/10 text-blue-500 rounded-full">
                      {role.entity_codes.length} entit{role.entity_codes.length === 1 ? 'y' : 'ies'}
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Request Form Modal */}
      {showRequestForm && (
        <RequestFormModal
          connectionId={connectionId}
          cart={cart}
          onClose={() => setShowRequestForm(false)}
          onSubmitted={() => { setCart([]); setShowRequestForm(false) }}
        />
      )}
    </>
  )
}

/* ── Request Form Modal (with SoD Pre-Check) ──────── */

function RequestFormModal({
  connectionId,
  cart,
  onClose,
  onSubmitted,
}: {
  connectionId: string
  cart: { role_code: string; role_name: string }[]
  onClose: () => void
  onSubmitted: () => void
}) {
  const [fusionUserId, setFusionUserId] = useState('')
  const [justification, setJustification] = useState('')
  const [expiresAt, setExpiresAt] = useState('')
  const [expiryAction, setExpiryAction] = useState<string>('REMOVE')
  const [userSearch, setUserSearch] = useState('')
  const [showUserDropdown, setShowUserDropdown] = useState(false)

  const { data: connections } = useDFSecureConnections()
  const [selectedConnId, setSelectedConnId] = useState(connectionId || '')
  const effectiveConnId = selectedConnId || connections?.items[0]?.id || ''

  const { data: users } = useDFSecureUsers(effectiveConnId || undefined, { search: userSearch || undefined, limit: 20 })
  const submitMut = useDFSecureSubmitAccessRequest()
  const sodSimulate = useDFSecureSimulateSoD()

  const roleCodes = cart.map(c => c.role_code)

  const runSoDCheck = () => {
    if (!fusionUserId) return
    sodSimulate.mutate({
      fusionUserId,
      proposedRoleCodes: roleCodes,
      connectionId: effectiveConnId || undefined,
    })
  }

  const handleSubmit = () => {
    if (!effectiveConnId || !fusionUserId || !justification || roleCodes.length === 0) return
    submitMut.mutate({
      connection_id: effectiveConnId,
      fusion_user_id: fusionUserId,
      role_codes: roleCodes,
      justification,
      expires_at: expiresAt || null,
      expiry_action: expiresAt ? expiryAction : null,
    }, {
      onSuccess: () => onSubmitted(),
    })
  }

  const sodData = sodSimulate.data
  const hasNewConflicts = sodData && sodData.new_conflict_count > 0

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4" onClick={onClose}>
      <div className="bg-card border border-border rounded-xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h3 className="text-lg font-semibold">Request Access</h3>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground"><X className="w-5 h-5" /></button>
        </div>

        <div className="p-4 space-y-4">
          {/* Connection (if not pre-selected) */}
          {!connectionId && (
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Connection</label>
              <select
                value={selectedConnId}
                onChange={e => setSelectedConnId(e.target.value)}
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
              >
                <option value="">Select connection...</option>
                {connections?.items.map(c => (
                  <option key={c.id} value={c.id}>{c.name} ({c.environment})</option>
                ))}
              </select>
            </div>
          )}

          {/* Target user */}
          <div className="relative">
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Target User</label>
            <input
              value={userSearch}
              onChange={e => { setUserSearch(e.target.value); setShowUserDropdown(true) }}
              onFocus={() => setShowUserDropdown(true)}
              placeholder="Search by username or name..."
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
            />
            {fusionUserId && (
              <p className="text-xs text-emerald-500 mt-1">Selected: {fusionUserId}</p>
            )}
            {showUserDropdown && users?.items && users.items.length > 0 && (
              <div className="absolute z-10 top-full mt-1 w-full bg-card border border-border rounded-lg shadow-lg max-h-40 overflow-y-auto">
                {users.items.map(u => (
                  <button
                    key={u.id}
                    onClick={() => {
                      setFusionUserId(u.id)
                      setUserSearch(u.username + (u.display_name ? ` (${u.display_name})` : ''))
                      setShowUserDropdown(false)
                    }}
                    className="w-full text-left px-3 py-2 text-sm hover:bg-muted/50 transition-colors"
                  >
                    <span className="font-medium">{u.username}</span>
                    {u.display_name && <span className="text-muted-foreground ml-2">{u.display_name}</span>}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Roles being requested */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Roles ({cart.length})</label>
            <div className="flex flex-wrap gap-1.5">
              {cart.map(c => (
                <span key={c.role_code} className="px-2 py-1 text-xs bg-primary/10 text-primary rounded-full">{c.role_code}</span>
              ))}
            </div>
          </div>

          {/* Justification */}
          <div>
            <label className="text-xs font-medium text-muted-foreground mb-1 block">Justification *</label>
            <textarea
              value={justification}
              onChange={e => setJustification(e.target.value)}
              rows={3}
              placeholder="Business reason for requesting these roles..."
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm resize-none"
            />
          </div>

          {/* Expiry (optional) */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground mb-1 block">Expires At (optional)</label>
              <input
                type="datetime-local"
                value={expiresAt}
                onChange={e => setExpiresAt(e.target.value)}
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
              />
            </div>
            {expiresAt && (
              <div>
                <label className="text-xs font-medium text-muted-foreground mb-1 block">On Expiry</label>
                <select
                  value={expiryAction}
                  onChange={e => setExpiryAction(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm"
                >
                  <option value="REMOVE">Auto-Remove</option>
                  <option value="NOTIFY_ONLY">Notify Only</option>
                </select>
              </div>
            )}
          </div>

          {/* SoD Pre-Check */}
          <div className="border border-border rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-medium text-muted-foreground">SoD Pre-Check</span>
              <button
                onClick={runSoDCheck}
                disabled={!fusionUserId || sodSimulate.isPending}
                className="text-xs px-3 py-1 bg-muted text-foreground rounded-lg hover:bg-muted/80 disabled:opacity-50 transition-colors"
              >
                {sodSimulate.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Run Check'}
              </button>
            </div>
            {sodData && (
              <div className={`rounded-lg p-2 text-xs ${hasNewConflicts ? 'bg-red-500/10 text-red-500' : 'bg-emerald-500/10 text-emerald-500'}`}>
                {hasNewConflicts ? (
                  <>
                    <div className="flex items-center gap-1.5 font-semibold mb-1">
                      <AlertTriangle className="w-3.5 h-3.5" />
                      {sodData.new_conflict_count} new SoD conflict{sodData.new_conflict_count > 1 ? 's' : ''} detected
                    </div>
                    <ul className="space-y-1 ml-5">
                      {sodData.new_conflicts.map((c, i) => (
                        <li key={i}>{c.rule_name}: {c.role_code_a} / {c.role_code_b} ({c.severity})</li>
                      ))}
                    </ul>
                  </>
                ) : (
                  <div className="flex items-center gap-1.5">
                    <CheckCircle className="w-3.5 h-3.5" /> No new SoD conflicts
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t border-border">
          <button onClick={onClose} className="px-4 py-2 text-sm text-muted-foreground hover:text-foreground transition-colors">
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={!effectiveConnId || !fusionUserId || !justification || submitMut.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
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

/* ── My Requests View ─────────────────────────────── */

function MyRequestsView({ connectionId }: { connectionId: string }) {
  const [statusFilter, setStatusFilter] = useState('')
  const { data, isLoading } = useDFSecureMyRequests({
    connection_id: connectionId || undefined,
    status: statusFilter || undefined,
  })
  const withdrawMut = useDFSecureWithdrawRequest()

  const statusColors: Record<string, string> = {
    PENDING: 'bg-yellow-500/10 text-yellow-500',
    APPROVED: 'bg-emerald-500/10 text-emerald-500',
    REJECTED: 'bg-red-500/10 text-red-500',
    CANCELLED: 'bg-gray-500/10 text-gray-400',
    WITHDRAWN: 'bg-gray-500/10 text-gray-400',
  }

  const statusIcons: Record<string, React.ElementType> = {
    PENDING: Clock,
    APPROVED: CheckCircle,
    REJECTED: XCircle,
    CANCELLED: X,
    WITHDRAWN: X,
  }

  const riskColors: Record<string, string> = {
    LOW: 'text-emerald-500',
    MEDIUM: 'text-yellow-500',
    HIGH: 'text-orange-500',
    CRITICAL: 'text-red-500',
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-3">
        <select
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
          className="bg-card border border-border rounded-lg px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="APPROVED">Approved</option>
          <option value="REJECTED">Rejected</option>
          <option value="CANCELLED">Cancelled</option>
        </select>
        <span className="text-xs text-muted-foreground">{data?.total ?? 0} request{(data?.total ?? 0) !== 1 ? 's' : ''}</span>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-12 text-muted-foreground">
          <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading...
        </div>
      ) : !data?.items.length ? (
        <div className="text-center py-12 text-muted-foreground text-sm">No requests found.</div>
      ) : (
        <div className="space-y-2">
          {data.items.map(req => {
            const StatusIcon = statusIcons[req.status] || Clock
            return (
              <div key={req.id} className="bg-card border border-border rounded-xl p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full ${statusColors[req.status] || 'bg-muted text-muted-foreground'}`}>
                        <StatusIcon className="w-3 h-3" /> {req.status}
                      </span>
                      <span className="text-xs text-muted-foreground">{req.request_type}</span>
                      <span className={`text-xs font-medium ${riskColors[req.risk_level] || ''}`}>{req.risk_level}</span>
                    </div>
                    {req.target_summary && (
                      <p className="text-sm font-medium truncate">{req.target_summary}</p>
                    )}
                    {req.justification && (
                      <p className="text-xs text-muted-foreground mt-1 truncate">{req.justification}</p>
                    )}
                    <div className="flex items-center gap-3 mt-2 text-[10px] text-muted-foreground/60">
                      <span>Created: {new Date(req.created_at).toLocaleString()}</span>
                      {req.total_stages > 1 && (
                        <span className="flex items-center gap-1">
                          <ChevronDown className="w-3 h-3" />
                          Stage {req.current_stage}/{req.total_stages}
                        </span>
                      )}
                    </div>
                  </div>
                  {req.status === 'PENDING' && (
                    <button
                      onClick={() => withdrawMut.mutate(req.id)}
                      disabled={withdrawMut.isPending}
                      className="flex-shrink-0 px-3 py-1.5 text-xs border border-border rounded-lg text-muted-foreground hover:text-foreground hover:border-red-500/50 transition-colors"
                    >
                      Withdraw
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
