/**
 * DFSecure — Approvals Tab
 * View and manage Railguard approval requests.
 * Uses OracleDataGrid for the approvals list.
 */
import { useState, useMemo } from 'react'
import {
  CheckCircle, XCircle, Shield, MessageSquare,
  ArrowLeft, RefreshCw, AlertTriangle, ShieldAlert,
  Layers, Clock,
} from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureApprovals,
  useDFSecureApproval,
  useDFSecureApprovalDashboard,
  useDFSecureApproveRequest,
  useDFSecureRejectRequest,
  useDFSecureCancelApproval,
  useDFSecureApprovalComments,
  useDFSecureAddComment,
  useDFSecureStageDecisions,
  useDFSecureApprovalStages,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    PENDING_APPROVAL: 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20',
    APPROVED: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20',
    AUTO_APPROVED: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    REJECTED: 'bg-red-500/10 text-red-500 border-red-500/20',
    EXECUTING: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
    EXECUTED: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20',
    EXECUTION_FAILED: 'bg-red-500/10 text-red-500 border-red-500/20',
    EXPIRED: 'bg-gray-500/10 text-gray-400 border-gray-500/20',
    CANCELLED: 'bg-gray-500/10 text-gray-400 border-gray-500/20',
    CHANGES_REQUESTED: 'bg-orange-500/10 text-orange-500 border-orange-500/20',
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full border ${map[status] || 'bg-muted text-muted-foreground'}`}>
      {status.replace(/_/g, ' ')}
    </span>
  )
}

function RiskBadge({ level }: { level: string }) {
  const map: Record<string, string> = {
    HIGH: 'text-red-500', MEDIUM: 'text-yellow-500', LOW: 'text-emerald-500',
  }
  return <span className={`text-xs font-bold ${map[level] || ''}`}>{level}</span>
}

function StageProgressBar({ currentStage, totalStages, policyId, requestId }: {
  currentStage: number
  totalStages: number
  policyId: string | null
  requestId: string
}) {
  const { data: stagesData } = useDFSecureApprovalStages(policyId || undefined)
  const { data: decisionsData } = useDFSecureStageDecisions(requestId)

  const stages = stagesData?.items || []
  const decisions = decisionsData?.items || []

  // Build stage info from configured stages or generate generic ones
  const stageList = stages.length > 0
    ? stages.map(s => ({ order: s.stage_order, name: s.stage_name, id: s.id }))
    : Array.from({ length: totalStages }, (_, i) => ({ order: i + 1, name: `Stage ${i + 1}`, id: null }))

  return (
    <div className="bg-card border border-border rounded-xl p-4 space-y-3">
      <h4 className="text-xs font-semibold flex items-center gap-1.5 text-muted-foreground">
        <Layers className="w-3.5 h-3.5" /> Approval Progress — Stage {currentStage} of {totalStages}
      </h4>

      {/* Stage dots/bar */}
      <div className="flex items-center gap-1">
        {stageList.map((stage, idx) => {
          const stageDecisions = decisions.filter(d => d.stage_order === stage.order)
          const isApproved = stageDecisions.some(d => d.decision === 'APPROVED' || d.decision === 'AUTO_ADVANCED')
          const isRejected = stageDecisions.some(d => d.decision === 'REJECTED')
          const isCurrent = stage.order === currentStage
          const isPast = stage.order < currentStage

          return (
            <div key={stage.order} className="flex items-center gap-1 flex-1">
              <div className="flex flex-col items-center flex-1">
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 ${
                  isRejected ? 'border-red-500 bg-red-500/20 text-red-400' :
                  isApproved || isPast ? 'border-emerald-500 bg-emerald-500/20 text-emerald-400' :
                  isCurrent ? 'border-primary bg-primary/20 text-primary' :
                  'border-border bg-muted/30 text-muted-foreground'
                }`}>
                  {isRejected ? <XCircle className="w-3.5 h-3.5" /> :
                   isApproved || isPast ? <CheckCircle className="w-3.5 h-3.5" /> :
                   stage.order}
                </div>
                <span className={`text-[10px] mt-1 text-center leading-tight ${isCurrent ? 'font-medium text-foreground' : 'text-muted-foreground'}`}>
                  {stage.name}
                </span>
              </div>
              {idx < stageList.length - 1 && (
                <div className={`h-0.5 flex-1 mt-[-14px] ${isPast || isApproved ? 'bg-emerald-500' : 'bg-border'}`} />
              )}
            </div>
          )
        })}
      </div>

      {/* Stage decision history */}
      {decisions.length > 0 && (
        <div className="space-y-1 pt-2 border-t border-border/50">
          <p className="text-[10px] text-muted-foreground font-medium uppercase tracking-wider">Stage Decisions</p>
          {decisions.map(d => (
            <div key={d.id} className="flex items-center gap-2 text-xs">
              <span className={`w-1.5 h-1.5 rounded-full ${
                d.decision === 'APPROVED' ? 'bg-emerald-500' :
                d.decision === 'REJECTED' ? 'bg-red-500' :
                'bg-amber-500'
              }`} />
              <span className="font-medium">{d.stage_name}</span>
              <span className={`text-[10px] px-1.5 py-0.5 rounded ${
                d.decision === 'APPROVED' ? 'bg-emerald-500/10 text-emerald-400' :
                d.decision === 'REJECTED' ? 'bg-red-500/10 text-red-400' :
                'bg-amber-500/10 text-amber-400'
              }`}>{d.decision.replace(/_/g, ' ')}</span>
              {d.decided_by && <span className="text-muted-foreground font-mono">{d.decided_by.slice(0, 8)}...</span>}
              <span className="text-muted-foreground ml-auto flex items-center gap-1">
                <Clock className="w-3 h-3" />{new Date(d.decided_at).toLocaleString()}
              </span>
              {d.comment && <span className="text-muted-foreground italic max-w-[200px] truncate">"{d.comment}"</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function ApprovalDetail({ requestId, onBack }: { requestId: string; onBack: () => void }) {
  const { data: req } = useDFSecureApproval(requestId)
  const { data: commentsData } = useDFSecureApprovalComments(requestId)
  const approveMutation = useDFSecureApproveRequest()
  const rejectMutation = useDFSecureRejectRequest()
  const cancelMutation = useDFSecureCancelApproval()
  const addCommentMutation = useDFSecureAddComment()
  const [comment, setComment] = useState('')
  const [rejectReason, setRejectReason] = useState('')
  const [showReject, setShowReject] = useState(false)
  const [sodOverrideJustification, setSodOverrideJustification] = useState('')

  if (!req) return null

  const comments = commentsData?.items || []
  const isPending = req.status === 'PENDING_APPROVAL'

  return (
    <div className="space-y-4">
      <button onClick={onBack} className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="w-4 h-4" /> Back to approvals
      </button>

      {/* Header */}
      <div className="bg-card border border-border rounded-xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold">{req.request_type.replace(/_/g, ' ')}</h3>
            <p className="text-xs text-muted-foreground mt-0.5">{req.target_summary || 'No summary'}</p>
          </div>
          <div className="flex items-center gap-2">
            {req.governance_issue_number && (
              <span className="inline-flex items-center px-2 py-0.5 text-xs font-mono font-medium rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                {req.governance_issue_number}
              </span>
            )}
            <RiskBadge level={req.risk_level} />
            <StatusBadge status={req.status} />
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <div><span className="text-muted-foreground">Requester:</span> <span className="font-mono ml-1">{req.requester_id.slice(0, 8)}...</span></div>
          <div><span className="text-muted-foreground">Created:</span> <span className="ml-1">{new Date(req.created_at).toLocaleString()}</span></div>
          {req.approved_by && <div><span className="text-muted-foreground">Approved by:</span> <span className="font-mono ml-1">{req.approved_by.slice(0, 8)}...</span></div>}
          {req.rejected_by && <div><span className="text-muted-foreground">Rejected by:</span> <span className="font-mono ml-1">{req.rejected_by.slice(0, 8)}...</span></div>}
        </div>

        {req.justification && (
          <div className="bg-muted/50 rounded p-3 text-xs">
            <span className="text-muted-foreground font-medium">Justification:</span> {req.justification}
          </div>
        )}

        {req.rejection_reason && (
          <div className="bg-red-500/10 border border-red-500/20 rounded p-3 text-xs text-red-500">
            <AlertTriangle className="w-3 h-3 inline mr-1" /> {req.rejection_reason}
          </div>
        )}

        {req.execution_error && (
          <div className="bg-red-500/10 border border-red-500/20 rounded p-3 text-xs text-red-500">
            Execution error: {req.execution_error}
          </div>
        )}

        {/* v2 — SoD Conflicts Section */}
        {req.sod_conflicts && typeof req.sod_conflicts === 'object' && Array.isArray(req.sod_conflicts) && (req.sod_conflicts as unknown[]).length > 0 && (
          <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-4 space-y-2">
            <div className="flex items-center gap-2 text-amber-500 text-xs font-semibold">
              <ShieldAlert className="w-4 h-4" />
              SoD Conflicts Detected — {(req.sod_conflicts as unknown[]).length} rule(s)
            </div>
            {(req.sod_conflicts as Record<string, unknown>[]).map((c, i) => (
              <div key={i} className="flex items-center gap-2 text-xs text-amber-400/80 ml-6">
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${c.severity === 'HIGH' ? 'bg-red-500/10 text-red-400' : c.severity === 'MEDIUM' ? 'bg-yellow-500/10 text-yellow-400' : 'bg-blue-500/10 text-blue-400'}`}>
                  {String(c.severity)}
                </span>
                <span>{String(c.rule_name)}</span>
                <span className="font-mono text-[10px]">{String(c.role_code_a)}</span>
                <span className="text-amber-500 font-bold">vs</span>
                <span className="font-mono text-[10px]">{String(c.role_code_b)}</span>
              </div>
            ))}
            {isPending && (
              <div className="mt-2 ml-6">
                <label className="text-xs text-amber-500 block mb-1">Override Justification (required to approve despite SoD conflicts)</label>
                <input value={sodOverrideJustification} onChange={e => setSodOverrideJustification(e.target.value)}
                  placeholder="Explain why this SoD conflict is acceptable..."
                  className="w-full bg-background border border-amber-500/30 rounded px-2 py-1.5 text-sm" />
              </div>
            )}
            {req.sod_override_justification && (
              <div className="ml-6 mt-1 text-xs text-muted-foreground">
                <span className="font-medium">Override reason:</span> {req.sod_override_justification}
              </div>
            )}
          </div>
        )}

        {/* Multi-Stage Progress */}
        {req.total_stages > 1 && (
          <StageProgressBar
            currentStage={req.current_stage}
            totalStages={req.total_stages}
            policyId={req.policy_id || null}
            requestId={requestId}
          />
        )}

        {/* Actions */}
        {isPending && (
          <div className="flex gap-2 pt-2 border-t border-border">
            <button
              onClick={() => {
                const approveComment = req.sod_conflicts && Array.isArray(req.sod_conflicts) && (req.sod_conflicts as unknown[]).length > 0
                  ? `SoD Override: ${sodOverrideJustification}` : undefined
                approveMutation.mutate({ id: requestId, comment: approveComment })
              }}
              disabled={approveMutation.isPending || (req.sod_conflicts && Array.isArray(req.sod_conflicts) && (req.sod_conflicts as unknown[]).length > 0 && !sodOverrideJustification)}
              className="flex items-center gap-1 px-3 py-1.5 bg-emerald-600 text-white rounded text-sm font-medium hover:bg-emerald-700 disabled:opacity-50"
            >
              <CheckCircle className="w-4 h-4" />
              {approveMutation.isPending ? 'Approving...' : req.sod_conflicts && Array.isArray(req.sod_conflicts) && (req.sod_conflicts as unknown[]).length > 0 ? 'Approve (Override SoD)' : 'Approve'}
            </button>
            <button
              onClick={() => setShowReject(!showReject)}
              className="flex items-center gap-1 px-3 py-1.5 bg-red-600 text-white rounded text-sm font-medium hover:bg-red-700"
            >
              <XCircle className="w-4 h-4" />
              Reject
            </button>
            <button
              onClick={() => cancelMutation.mutate(requestId)}
              disabled={cancelMutation.isPending}
              className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm"
            >
              Cancel
            </button>
          </div>
        )}

        {showReject && (
          <div className="flex gap-2">
            <input
              value={rejectReason}
              onChange={e => setRejectReason(e.target.value)}
              placeholder="Rejection reason (required)"
              className="flex-1 bg-background border border-border rounded px-2 py-1.5 text-sm"
            />
            <button
              onClick={() => { rejectMutation.mutate({ id: requestId, reason: rejectReason }); setShowReject(false) }}
              disabled={!rejectReason || rejectMutation.isPending}
              className="px-3 py-1.5 bg-red-600 text-white rounded text-sm disabled:opacity-50"
            >
              Confirm Reject
            </button>
          </div>
        )}
      </div>

      {/* Comments */}
      <div className="bg-card border border-border rounded-xl p-5 space-y-3">
        <h4 className="text-sm font-semibold flex items-center gap-2">
          <MessageSquare className="w-4 h-4" /> Comments & Activity
        </h4>
        {comments.length === 0 && <p className="text-xs text-muted-foreground">No comments yet</p>}
        {comments.map(c => (
          <div key={c.id} className="border-l-2 border-border pl-3 py-1">
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <span className="font-mono">{c.user_id.slice(0, 8)}...</span>
              <StatusBadge status={c.action} />
              <span>{new Date(c.created_at).toLocaleString()}</span>
            </div>
            <p className="text-sm mt-0.5">{c.comment}</p>
          </div>
        ))}
        <div className="flex gap-2 pt-2">
          <input
            value={comment}
            onChange={e => setComment(e.target.value)}
            placeholder="Add a comment..."
            className="flex-1 bg-background border border-border rounded px-2 py-1.5 text-sm"
          />
          <button
            onClick={() => { addCommentMutation.mutate({ id: requestId, comment }); setComment('') }}
            disabled={!comment || addCommentMutation.isPending}
            className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  )
}

export default function ApprovalsTab() {
  const [connectionId, setConnectionId] = useState('')
  const [filterMode, setFilterMode] = useState<string>('')
  const [selectedId, setSelectedId] = useState<string>()

  const { data: connections } = useDFSecureConnections()
  const { data: dashboard } = useDFSecureApprovalDashboard(connectionId || undefined)
  const { data: approvals, isLoading, refetch } = useDFSecureApprovals({
    connection_id: connectionId || undefined,
    filter: filterMode || undefined,
  })

  const rows = useMemo(() => {
    if (!approvals?.items) return []
    return approvals.items.map(r => ({
      id: r.id,
      request_type: r.request_type,
      target_summary: r.target_summary || '—',
      risk_level: r.risk_level,
      status: r.status,
      stage: r.total_stages > 1 ? `${r.current_stage}/${r.total_stages}` : '—',
      governance_issue: r.governance_issue_number || '—',
      requester_id: r.requester_id.slice(0, 8) + '...',
      created_at: new Date(r.created_at).toLocaleString(),
    }))
  }, [approvals])

  if (selectedId) {
    return <ApprovalDetail requestId={selectedId} onBack={() => setSelectedId(undefined)} />
  }

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={connectionId} onChange={e => setConnectionId(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All connections</option>
        {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <select value={filterMode} onChange={e => setFilterMode(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All requests</option>
        <option value="my-requests">My requests</option>
        <option value="pending-my-approval">Pending my approval</option>
      </select>
      <button onClick={() => refetch()} className="p-1.5 text-muted-foreground hover:text-foreground">
        <RefreshCw className="w-4 h-4" />
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      {/* Dashboard Cards */}
      {dashboard && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Pending</p>
            <p className="text-xl font-bold text-yellow-500">{dashboard.pending_count}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">My Approvals</p>
            <p className="text-xl font-bold">{dashboard.my_pending_approvals}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">My Requests</p>
            <p className="text-xl font-bold">{dashboard.my_pending_requests}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Approved Today</p>
            <p className="text-xl font-bold text-emerald-500">{dashboard.approved_today}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Rejected Today</p>
            <p className="text-xl font-bold text-red-500">{dashboard.rejected_today}</p>
          </div>
        </div>
      )}

      {/* Approvals Grid */}
      {!approvals?.items?.length && !isLoading ? (
        <div className="space-y-2">
          <div className="flex items-center gap-3">{toolbar}</div>
          <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
            <Shield className="w-10 h-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">No approval requests</p>
          </div>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['request_type', 'target_summary', 'risk_level', 'status', 'stage', 'governance_issue', 'requester_id', 'created_at']}
          totalRows={approvals?.total || rows.length}
          isLoading={isLoading}
          toolbarExtra={toolbar}
          defaultPageSize={50}
        />
      )}
    </div>
  )
}
