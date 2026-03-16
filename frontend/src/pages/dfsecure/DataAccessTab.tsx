/**
 * DFSecure — Data Access Tab
 * Sub-tabs: Assignments | Policy Templates
 * Uses OracleDataGrid for the assignments table.
 */
import { useState, useMemo } from 'react'
import { Database, Plus, RefreshCw, Shield, BookOpen } from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureUsers,
  useDFSecureDataAccess,
  useDFSecureAssignDataAccess,
  useDFSecureSecurityContexts,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'
import DataSecurityTemplatesSection from './DataSecurityTemplatesSection'

type DASubTab = 'assignments' | 'templates'

const DA_SUB_TABS: { id: DASubTab; label: string; icon: React.ReactNode }[] = [
  { id: 'assignments', label: 'Assignments', icon: <Database className="w-3.5 h-3.5" /> },
  { id: 'templates', label: 'Policy Templates', icon: <BookOpen className="w-3.5 h-3.5" /> },
]

function DataAccessAssignmentsSection() {
  const [connectionId, setConnectionId] = useState('')
  const [showDialog, setShowDialog] = useState(false)
  const [selectedUserId, setSelectedUserId] = useState('')
  const [contextType, setContextType] = useState('BUSINESS_UNIT')
  const [securityValue, setSecurityValue] = useState('')
  const [justification, setJustification] = useState('')

  const { data: connections } = useDFSecureConnections()
  const { data: assignments, isLoading, refetch } = useDFSecureDataAccess({ connection_id: connectionId || undefined })
  const { data: users } = useDFSecureUsers(connectionId || undefined)
  const { data: contexts } = useDFSecureSecurityContexts(connectionId || undefined, contextType)
  const assignMutation = useDFSecureAssignDataAccess()

  function handleAssign() {
    if (!connectionId || !selectedUserId || !securityValue) return
    assignMutation.mutate(
      { connection_id: connectionId, fusion_user_id: selectedUserId, security_context: contextType, security_value: securityValue, justification },
      { onSuccess: () => { setShowDialog(false); setJustification(''); setSecurityValue('') } }
    )
  }

  const contextItems = contexts?.items || []

  const rows = useMemo(() => {
    if (!assignments?.items) return []
    return assignments.items.map(a => ({
      id: a.id,
      fusion_user_id: a.fusion_user_id,
      security_context: a.security_context,
      security_value: a.security_value,
      assignment_status: a.assignment_status,
      created_at: new Date(a.created_at).toLocaleDateString(),
    }))
  }, [assignments])

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={connectionId} onChange={e => setConnectionId(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">Select connection...</option>
        {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <button
        onClick={() => setShowDialog(true)}
        disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50"
      >
        <Plus className="w-4 h-4" />
        Assign Data Access
      </button>
      <button onClick={() => refetch()} className="p-1.5 text-muted-foreground hover:text-foreground">
        <RefreshCw className="w-4 h-4" />
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      {showDialog && (
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Database className="w-4 h-4" />
            Assign Data Access
            <span aria-label="Railguarded"><Shield className="w-3 h-3 text-yellow-500 ml-1" /></span>
          </h3>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="text-xs text-muted-foreground block mb-1">User</label>
              <select value={selectedUserId} onChange={e => setSelectedUserId(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="">Select user...</option>
                {users?.items.map(u => <option key={u.id} value={u.id}>{u.username}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Context Type</label>
              <select value={contextType} onChange={e => setContextType(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                <option value="BUSINESS_UNIT">Business Unit</option>
                <option value="LEDGER">Ledger</option>
                <option value="INVENTORY_ORG">Inventory Org</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-muted-foreground block mb-1">Value</label>
              {contextItems.length > 0 ? (
                <select value={securityValue} onChange={e => setSecurityValue(e.target.value)} className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
                  <option value="">Select...</option>
                  {contextItems.map((item, i) => (
                    <option key={i} value={String(item.name || item.code || '')}>{String(item.name || item.code || `Item ${i}`)}</option>
                  ))}
                </select>
              ) : (
                <input value={securityValue} onChange={e => setSecurityValue(e.target.value)} placeholder="Enter value" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
              )}
            </div>
          </div>
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Justification</label>
            <input value={justification} onChange={e => setJustification(e.target.value)} placeholder="Reason for data access" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleAssign} disabled={assignMutation.isPending} className="px-3 py-1.5 bg-primary text-primary-foreground rounded text-sm font-medium hover:bg-primary/90 disabled:opacity-50">
              {assignMutation.isPending ? 'Submitting...' : 'Submit'}
            </button>
            <button onClick={() => setShowDialog(false)} className="px-3 py-1.5 bg-muted text-muted-foreground rounded text-sm">Cancel</button>
          </div>
        </div>
      )}

      {/* Data Access Grid */}
      {!assignments?.items?.length && !isLoading ? (
        <div className="space-y-2">
          <div className="flex items-center gap-3">{toolbar}</div>
          <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
            <Database className="w-10 h-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">No data access assignments</p>
          </div>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['fusion_user_id', 'security_context', 'security_value', 'assignment_status', 'created_at']}
          totalRows={assignments?.total || rows.length}
          isLoading={isLoading}
          toolbarExtra={toolbar}
          defaultPageSize={50}
        />
      )}
    </div>
  )
}

export default function DataAccessTab() {
  const [subTab, setSubTab] = useState<DASubTab>('assignments')

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-1 border-b border-border pb-0">
        {DA_SUB_TABS.map(tab => (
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

      {subTab === 'assignments' && <DataAccessAssignmentsSection />}
      {subTab === 'templates' && <DataSecurityTemplatesSection />}
    </div>
  )
}
