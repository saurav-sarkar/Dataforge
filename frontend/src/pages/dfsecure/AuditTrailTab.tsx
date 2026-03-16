/**
 * DFSecure — Audit Trail Tab
 * Browse DFSecure audit logs with OracleDataGrid.
 */
import { useState, useMemo } from 'react'
import { RefreshCw } from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureAuditLogs,
  useDFSecureAuditActions,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

export default function AuditTrailTab() {
  const [connectionId, setConnectionId] = useState('')
  const [actionFilter, setActionFilter] = useState('')
  const [resourceType, setResourceType] = useState('')

  const { data: connections } = useDFSecureConnections()
  const { data: actionsData } = useDFSecureAuditActions()
  const { data: logs, isLoading, refetch } = useDFSecureAuditLogs({
    connection_id: connectionId || undefined,
    action: actionFilter || undefined,
    resource_type: resourceType || undefined,
    limit: 500,
  })

  const rows = useMemo(() => {
    if (!logs?.items) return []
    return logs.items.map(log => ({
      id: log.id,
      action: log.action,
      resource_type: log.resource_type || '—',
      resource_id: log.resource_id ? log.resource_id.slice(0, 8) + '...' : '—',
      user_id: log.user_id ? log.user_id.slice(0, 8) + '...' : '—',
      ip_address: log.ip_address || '—',
      detail: log.detail ? JSON.stringify(log.detail).slice(0, 80) : '—',
      created_at: new Date(log.created_at).toLocaleString(),
    }))
  }, [logs])

  const actions = actionsData?.actions || []

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={connectionId} onChange={e => setConnectionId(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All connections</option>
        {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <select value={actionFilter} onChange={e => setActionFilter(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All actions</option>
        {actions.map(a => <option key={a} value={a}>{a}</option>)}
      </select>
      <select value={resourceType} onChange={e => setResourceType(e.target.value)} className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">All resources</option>
        <option value="connection">Connection</option>
        <option value="security_scan">Security Scan</option>
        <option value="role_assignment">Role Assignment</option>
        <option value="data_access">Data Access</option>
        <option value="ess_job">ESS Job</option>
        <option value="approval_request">Approval Request</option>
        <option value="railguard_policy">Railguard Policy</option>
      </select>
      <button onClick={() => refetch()} className="p-1.5 text-muted-foreground hover:text-foreground">
        <RefreshCw className="w-4 h-4" />
      </button>
    </div>
  )

  return (
    <OracleDataGrid
      rows={rows}
      columns={['action', 'resource_type', 'resource_id', 'user_id', 'ip_address', 'detail', 'created_at']}
      totalRows={logs?.total || rows.length}
      isLoading={isLoading}
      toolbarExtra={toolbar}
      defaultPageSize={100}
    />
  )
}
