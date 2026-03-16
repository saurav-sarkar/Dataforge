/**
 * DFSecure — Scans Tab
 * Sub-tabs: Compliance Scans | Environment Comparison | Access Reviews
 * Uses OracleDataGrid for scan history and results tables.
 */
import { useState, useMemo } from 'react'
import {
  Play,
  RefreshCw,
  AlertTriangle,
  ArrowLeft,
  ScanSearch,
  Download,
  ArrowLeftRight,
  ClipboardCheck,
  Activity,
  CheckCircle,
  Eye,
} from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureScans,
  useDFSecureScan,
  useDFSecureScanResults,
  useDFSecureCreateScan,
  useDFSecureScanDashboard,
  useDFSecureMonitoringEvents,
  useDFSecureAcknowledgeMonitoringEvent,
  useDFSecureMonitoringDashboard,
} from '../../hooks/useDFSecure'
import { exportScanCSV, exportScanPDF, exportScanXLSX } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'
import EnvironmentComparisonSection from './EnvironmentComparisonSection'
import AccessReviewsSection from './AccessReviewsSection'

type ScanSubTab = 'compliance' | 'comparison' | 'reviews' | 'monitoring'
type ViewMode = 'list' | 'detail'

const SCAN_SUB_TABS: { id: ScanSubTab; label: string; icon: React.ReactNode }[] = [
  { id: 'compliance', label: 'Compliance Scans', icon: <ScanSearch className="w-3.5 h-3.5" /> },
  { id: 'comparison', label: 'Env Comparison', icon: <ArrowLeftRight className="w-3.5 h-3.5" /> },
  { id: 'reviews', label: 'Access Reviews', icon: <ClipboardCheck className="w-3.5 h-3.5" /> },
  { id: 'monitoring', label: 'Monitoring', icon: <Activity className="w-3.5 h-3.5" /> },
]

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    COMPLETED: 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20',
    RUNNING: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
    PENDING: 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20',
    FAILED: 'bg-red-500/10 text-red-500 border-red-500/20',
  }
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full border ${map[status] || 'bg-muted text-muted-foreground'}`}>
      {status}
    </span>
  )
}

function ScanDashboardCards({ connectionId }: { connectionId?: string }) {
  const { data: dashboard } = useDFSecureScanDashboard(connectionId)

  if (!dashboard || dashboard.total_scans === 0) return null

  const rate = dashboard.compliance_rate
  const rateColor = rate >= 90 ? 'text-emerald-500' : rate >= 70 ? 'text-yellow-500' : 'text-red-500'

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
      <div className="bg-card border border-border rounded-lg p-4">
        <p className="text-xs text-muted-foreground mb-1">Total Scans</p>
        <p className="text-xl font-bold">{dashboard.total_scans}</p>
      </div>
      <div className="bg-card border border-border rounded-lg p-4">
        <p className="text-xs text-muted-foreground mb-1">Users Scanned</p>
        <p className="text-xl font-bold">{dashboard.total_users_scanned}</p>
      </div>
      <div className="bg-card border border-border rounded-lg p-4">
        <p className="text-xs text-muted-foreground mb-1">Compliance Rate</p>
        <p className={`text-xl font-bold ${rateColor}`}>{rate.toFixed(1)}%</p>
      </div>
      <div className="bg-card border border-border rounded-lg p-4">
        <p className="text-xs text-muted-foreground mb-1">Non-Compliant</p>
        <p className="text-xl font-bold text-red-500">{dashboard.users_non_compliant}</p>
      </div>
    </div>
  )
}

function ScanResultsView({ scanId }: { scanId: string }) {
  const { data: scan } = useDFSecureScan(scanId)

  const { data: results, isLoading } = useDFSecureScanResults(scanId, {
    limit: 500,
  })

  const rows = useMemo(() => {
    if (!results?.items) return []
    return results.items.map(r => ({
      id: r.id,
      entity_code: r.entity_code,
      operation_type: r.operation_type || '—',
      required_role_code: r.required_role_code,
      has_role: r.has_role ? 'Yes' : 'No',
      has_data_access: r.has_data_access ? 'Yes' : 'No',
      compliance_status: r.compliance_status,
      recommendation: r.recommendation || '—',
    }))
  }, [results])

  if (!scan) return null

  return (
    <div className="space-y-4">
      {/* Scan Summary */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <div className="bg-card border border-border rounded-lg p-3">
          <p className="text-xs text-muted-foreground">Status</p>
          <div className="mt-1"><StatusBadge status={scan.status} /></div>
        </div>
        <div className="bg-card border border-border rounded-lg p-3">
          <p className="text-xs text-muted-foreground">Type</p>
          <p className="text-sm font-semibold mt-1">{scan.scan_type}</p>
        </div>
        <div className="bg-card border border-border rounded-lg p-3">
          <p className="text-xs text-muted-foreground">Users</p>
          <p className="text-sm font-semibold mt-1">{scan.total_users ?? '—'}</p>
        </div>
        <div className="bg-card border border-border rounded-lg p-3">
          <p className="text-xs text-muted-foreground">Compliant</p>
          <p className="text-sm font-semibold text-emerald-500 mt-1">{scan.users_compliant ?? '—'}</p>
        </div>
        <div className="bg-card border border-border rounded-lg p-3">
          <p className="text-xs text-muted-foreground">Non-Compliant</p>
          <p className="text-sm font-semibold text-red-500 mt-1">{scan.users_non_compliant ?? '—'}</p>
        </div>
      </div>

      {scan.error_message && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-500 text-sm rounded-lg p-3 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          {scan.error_message}
        </div>
      )}

      {/* Results Grid */}
      {scan.status === 'COMPLETED' && (
        <OracleDataGrid
          rows={rows}
          columns={['entity_code', 'operation_type', 'required_role_code', 'has_role', 'has_data_access', 'compliance_status', 'recommendation']}
          totalRows={results?.total || rows.length}
          isLoading={isLoading}
          toolbarExtra={
            <div className="flex items-center gap-1.5">
              <a href={exportScanCSV(scanId)} target="_blank" rel="noopener noreferrer"
                className="flex items-center gap-1 px-2.5 py-1.5 text-xs rounded-lg border border-border hover:bg-muted/50">
                <Download className="w-3.5 h-3.5" /> CSV
              </a>
              <a href={exportScanXLSX(scanId)} target="_blank" rel="noopener noreferrer"
                className="flex items-center gap-1 px-2.5 py-1.5 text-xs rounded-lg border border-border hover:bg-muted/50">
                <Download className="w-3.5 h-3.5" /> XLSX
              </a>
              <a href={exportScanPDF(scanId)} target="_blank" rel="noopener noreferrer"
                className="flex items-center gap-1 px-2.5 py-1.5 text-xs rounded-lg border border-border hover:bg-muted/50">
                <Download className="w-3.5 h-3.5" /> PDF
              </a>
            </div>
          }
          defaultPageSize={100}
        />
      )}
    </div>
  )
}

function ComplianceScansSection() {
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  const [selectedScanId, setSelectedScanId] = useState<string>()
  const [selectedConnectionId, setSelectedConnectionId] = useState<string>('')
  const [scanType, setScanType] = useState<string>('FULL')

  const { data: connections } = useDFSecureConnections()
  const { data: scans, isLoading, refetch } = useDFSecureScans({
    connection_id: selectedConnectionId || undefined,
  })
  const createScanMutation = useDFSecureCreateScan()

  const connItems = connections?.items || []

  function handleStartScan() {
    if (!selectedConnectionId) return
    createScanMutation.mutate(
      { connection_id: selectedConnectionId, scan_type: scanType },
      {
        onSuccess: (data) => {
          setSelectedScanId(data.scan_id)
          setViewMode('detail')
        },
      }
    )
  }

  const scanRows = useMemo(() => {
    if (!scans?.items) return []
    return scans.items.map(s => ({
      id: s.id,
      status: s.status,
      scan_type: s.scan_type,
      total_users: s.total_users ?? '—',
      users_compliant: s.users_compliant ?? '—',
      users_non_compliant: s.users_non_compliant ?? '—',
      started_at: s.started_at ? new Date(s.started_at).toLocaleString() : '—',
    }))
  }, [scans])

  if (viewMode === 'detail' && selectedScanId) {
    return (
      <div className="space-y-4">
        <button
          onClick={() => { setViewMode('list'); setSelectedScanId(undefined) }}
          className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to scan list
        </button>
        <ScanResultsView scanId={selectedScanId} />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <ScanDashboardCards connectionId={selectedConnectionId || undefined} />

      {/* Start Scan Panel */}
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
          <ScanSearch className="w-4 h-4" />
          Start Compliance Scan
        </h3>
        <div className="flex items-end gap-3">
          <div className="flex-1">
            <label className="text-xs text-muted-foreground mb-1 block">Connection</label>
            <select
              value={selectedConnectionId}
              onChange={e => setSelectedConnectionId(e.target.value)}
              className="w-full bg-background border border-border rounded px-3 py-2 text-sm"
            >
              <option value="">Select connection...</option>
              {connItems.map(c => (
                <option key={c.id} value={c.id}>{c.name} ({c.environment || 'default'})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted-foreground mb-1 block">Scan Type</label>
            <select
              value={scanType}
              onChange={e => setScanType(e.target.value)}
              className="bg-background border border-border rounded px-3 py-2 text-sm"
            >
              <option value="FULL">Full Scan</option>
              <option value="ENTITY">Entity Scan</option>
              <option value="USER">User Scan</option>
            </select>
          </div>
          <button
            onClick={handleStartScan}
            disabled={!selectedConnectionId || createScanMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Play className="w-4 h-4" />
            {createScanMutation.isPending ? 'Starting...' : 'Start Scan'}
          </button>
        </div>
        {createScanMutation.isError && (
          <p className="text-red-500 text-xs mt-2">{(createScanMutation.error as Error).message}</p>
        )}
      </div>

      {/* Scan History - OracleDataGrid */}
      {!scans?.items.length && !isLoading ? (
        <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
          <ScanSearch className="w-10 h-10 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No scans yet. Start your first compliance scan above.</p>
        </div>
      ) : (
        <OracleDataGrid
          rows={scanRows}
          columns={['status', 'scan_type', 'total_users', 'users_compliant', 'users_non_compliant', 'started_at']}
          totalRows={scans?.total || scanRows.length}
          isLoading={isLoading}
          toolbarExtra={
            <button onClick={() => refetch()} className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted/50">
              <RefreshCw className="w-4 h-4" />
            </button>
          }
          defaultPageSize={50}
        />
      )}
    </div>
  )
}

export default function ScansTab() {
  const [subTab, setSubTab] = useState<ScanSubTab>('compliance')

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-1 border-b border-border pb-0">
        {SCAN_SUB_TABS.map(tab => (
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

      {subTab === 'compliance' && <ComplianceScansSection />}
      {subTab === 'comparison' && <EnvironmentComparisonSection />}
      {subTab === 'reviews' && <AccessReviewsSection />}
      {subTab === 'monitoring' && <MonitoringSection />}
    </div>
  )
}

function MonitoringSection() {
  const { data: connections } = useDFSecureConnections()
  const [connectionId, setConnectionId] = useState('')
  const [eventType, setEventType] = useState('')
  const [authFilter, setAuthFilter] = useState<string>('')
  const { data: events, isLoading } = useDFSecureMonitoringEvents({
    connection_id: connectionId || undefined,
    event_type: eventType || undefined,
    is_authorized: authFilter === '' ? undefined : authFilter === 'true',
  })
  const { data: dashboard } = useDFSecureMonitoringDashboard(connectionId || undefined)
  const ackMut = useDFSecureAcknowledgeMonitoringEvent()

  const rows = useMemo(() => {
    if (!events?.items) return []
    return events.items.map(e => ({
      id: e.id,
      event_type: e.event_type,
      username: e.username,
      detail: e.detail?.role_code ? String(e.detail.role_code) : '—',
      is_authorized: e.is_authorized === true ? 'Authorized' : e.is_authorized === false ? 'Unauthorized' : 'Unknown',
      governance_issue: e.governance_issue_number || '—',
      acknowledged: e.acknowledged_by ? 'Yes' : 'No',
      detected_at: new Date(e.detected_at).toLocaleString(),
    }))
  }, [events])

  const eventTypeColor: Record<string, string> = {
    ROLE_ADDED: 'text-emerald-500',
    ROLE_REMOVED: 'text-red-500',
    USER_CREATED: 'text-blue-500',
    USER_SUSPENDED: 'text-yellow-500',
  }

  return (
    <div className="space-y-4">
      {/* Dashboard cards */}
      {dashboard && (
        <div className="grid grid-cols-3 gap-3">
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Events (24h)</p>
            <p className="text-xl font-bold">{dashboard.total_events_24h}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Unauthorized</p>
            <p className="text-xl font-bold text-red-500">{dashboard.unauthorized_24h}</p>
          </div>
          <div className="bg-card border border-border rounded-lg p-3">
            <p className="text-xs text-muted-foreground">Unacknowledged</p>
            <p className="text-xl font-bold text-yellow-500">{dashboard.unacknowledged_24h}</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex items-center gap-2">
        <select value={connectionId} onChange={e => setConnectionId(e.target.value)}
          className="bg-background border border-border rounded px-3 py-1.5 text-sm">
          <option value="">All connections</option>
          {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select value={eventType} onChange={e => setEventType(e.target.value)}
          className="bg-background border border-border rounded px-3 py-1.5 text-sm">
          <option value="">All types</option>
          <option value="ROLE_ADDED">Role Added</option>
          <option value="ROLE_REMOVED">Role Removed</option>
          <option value="USER_CREATED">User Created</option>
          <option value="USER_SUSPENDED">User Suspended</option>
        </select>
        <select value={authFilter} onChange={e => setAuthFilter(e.target.value)}
          className="bg-background border border-border rounded px-3 py-1.5 text-sm">
          <option value="">All</option>
          <option value="true">Authorized</option>
          <option value="false">Unauthorized</option>
        </select>
      </div>

      {/* Events grid */}
      {!events?.items?.length && !isLoading ? (
        <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
          <Activity className="w-10 h-10 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No monitoring events</p>
          <p className="text-xs mt-1">Enable monitoring on a connection in Settings to start detecting changes</p>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['event_type', 'username', 'detail', 'is_authorized', 'governance_issue', 'acknowledged', 'detected_at']}
          totalRows={events?.total || rows.length}
          isLoading={isLoading}
          defaultPageSize={25}
        />
      )}

      {/* Event timeline with acknowledge buttons */}
      {events?.items && events.items.length > 0 && (
        <div className="space-y-1">
          {events.items.map(e => (
            <div key={e.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg bg-card">
              <div className="flex items-center gap-2 text-xs">
                <span className={`font-medium ${eventTypeColor[e.event_type] || ''}`}>{e.event_type.replace(/_/g, ' ')}</span>
                <span className="text-muted-foreground">{e.username}</span>
                {e.detail && 'role_code' in e.detail && <span className="font-mono text-muted-foreground">{String(e.detail.role_code)}</span>}
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${e.is_authorized === false ? 'bg-red-500/10 text-red-500' : e.is_authorized === true ? 'bg-emerald-500/10 text-emerald-500' : 'bg-gray-500/10 text-gray-400'}`}>
                  {e.is_authorized === true ? 'Authorized' : e.is_authorized === false ? 'Unauthorized' : 'Unknown'}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-muted-foreground">{new Date(e.detected_at).toLocaleString()}</span>
                {!e.acknowledged_by ? (
                  <button onClick={() => ackMut.mutate(e.id)}
                    className="flex items-center gap-1 px-2 py-1 text-[10px] rounded bg-muted text-muted-foreground hover:text-foreground">
                    <Eye className="w-3 h-3" /> Acknowledge
                  </button>
                ) : (
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
