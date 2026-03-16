/**
 * DFSecure — Oracle Fusion Security Manager
 * Main page with tabbed layout.
 */
import { useState, useRef, useEffect } from 'react'
import { Shield, Users, Grid3X3, KeyRound, Database, ScanSearch, Play, CheckCircle, FileText, Settings, Bell, X, CheckCheck, AlertTriangle, Scale, Ghost, HandHelping, Flame, Brain, ShieldAlert } from 'lucide-react'
import {
  useDFSecureHealth, useDFSecureConnections, useDFSecureScanDashboard, useDFSecureApprovalDashboard,
  useDFSecureUnreadCount, useDFSecureNotificationsList, useDFSecureMarkNotificationRead, useDFSecureMarkAllRead,
  useDFSecureLeaverStats, useDFSecureGovernanceStats, useDFSecureDormantCount, useDFSecureActiveElevatedCount,
  useDFSecureRiskStats,
} from '../hooks/useDFSecure'
import { useDFSecureSSE } from '../hooks/useDFSecureNotifications'
import type { DFSecureTab } from '../lib/dfsecure-types'
import SettingsTab from './dfsecure/SettingsTab'
import AnalyticsDashboard from './dfsecure/AnalyticsDashboard'
import UsersTab from './dfsecure/UsersTab'
import RoleMatrixTab from './dfsecure/RoleMatrixTab'
import ScansTab from './dfsecure/ScansTab'
import AssignmentsTab from './dfsecure/AssignmentsTab'
import DataAccessTab from './dfsecure/DataAccessTab'
import ESSJobsTab from './dfsecure/ESSJobsTab'
import ApprovalsTab from './dfsecure/ApprovalsTab'
import AuditTrailTab from './dfsecure/AuditTrailTab'
import RequestAccessTab from './dfsecure/RequestAccessTab'

const tabs: { id: DFSecureTab; label: string; icon: React.ElementType }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: Shield },
  { id: 'users', label: 'Users', icon: Users },
  { id: 'role-matrix', label: 'Role Matrix', icon: Grid3X3 },
  { id: 'assignments', label: 'Assignments', icon: KeyRound },
  { id: 'data-access', label: 'Data Access', icon: Database },
  { id: 'scans', label: 'Scans', icon: ScanSearch },
  { id: 'ess-jobs', label: 'ESS Jobs', icon: Play },
  { id: 'approvals', label: 'Approvals', icon: CheckCircle },
  { id: 'audit-trail', label: 'Audit Trail', icon: FileText },
  { id: 'request-access', label: 'Request Access', icon: HandHelping },
  { id: 'settings', label: 'Settings', icon: Settings },
]

function DashboardTab({ projectId, onNavigate }: { projectId?: string; onNavigate?: (tab: DFSecureTab) => void }) {
  const { data: health, isError } = useDFSecureHealth()
  const { data: connections } = useDFSecureConnections()
  const { data: scanDashboard } = useDFSecureScanDashboard()
  const { data: leaverStats } = useDFSecureLeaverStats()
  const { data: govStats } = useDFSecureGovernanceStats(projectId || '')
  const { data: dormantCount } = useDFSecureDormantCount()
  const { data: elevatedCount } = useDFSecureActiveElevatedCount()
  const { data: riskStats } = useDFSecureRiskStats()

  const connCount = connections?.total || 0
  const activeConns = connections?.items.filter(c => c.last_test_status === 'SUCCESS').length || 0
  const hasScans = scanDashboard && scanDashboard.total_scans > 0
  const complianceRate = hasScans ? scanDashboard.compliance_rate : null
  const rateColor = complianceRate !== null
    ? complianceRate >= 90 ? 'text-emerald-500' : complianceRate >= 70 ? 'text-yellow-500' : 'text-red-500'
    : ''

  return (
    <div className="space-y-6">
      {/* Health Status Card */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <div className={`w-3 h-3 rounded-full ${isError ? 'bg-red-500' : health?.status === 'ok' ? 'bg-emerald-500' : 'bg-yellow-500'}`} />
            <span className="text-sm font-medium text-muted-foreground">Service Status</span>
          </div>
          <p className="text-2xl font-bold">{isError ? 'Offline' : health?.status === 'ok' ? 'Online' : 'Degraded'}</p>
          <p className="text-xs text-muted-foreground mt-1">v{health?.version || '—'}</p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Settings className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm font-medium text-muted-foreground">Connections</span>
          </div>
          <p className="text-2xl font-bold">{connCount}</p>
          <p className="text-xs text-muted-foreground mt-1">{activeConns} verified</p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <ScanSearch className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm font-medium text-muted-foreground">Compliance Rate</span>
          </div>
          <p className={`text-2xl font-bold ${rateColor}`}>
            {complianceRate !== null ? `${complianceRate.toFixed(1)}%` : '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {hasScans ? `${scanDashboard.total_scans} scan${scanDashboard.total_scans > 1 ? 's' : ''} run` : 'No scans yet'}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Users className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm font-medium text-muted-foreground">Users Scanned</span>
          </div>
          <p className="text-2xl font-bold">{hasScans ? scanDashboard.total_users_scanned : '—'}</p>
          <p className="text-xs text-muted-foreground mt-1">
            {hasScans
              ? `${scanDashboard.users_compliant} compliant / ${scanDashboard.users_non_compliant} non-compliant`
              : 'Discover users first'}
          </p>
        </div>
      </div>

      {/* JML + Governance + Dormant + Elevated Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            <span className="text-sm font-medium text-muted-foreground">Lifecycle Status</span>
          </div>
          <p className={`text-2xl font-bold ${(leaverStats?.total_pending_review || 0) > 0 ? 'text-amber-500' : ''}`}>
            {leaverStats?.total_pending_review ?? '—'}
            <span className="text-sm font-normal text-muted-foreground ml-1">pending</span>
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {leaverStats
              ? `${leaverStats.leaver_detected} leaver${leaverStats.leaver_detected !== 1 ? 's' : ''} · ${leaverStats.mover ?? 0} mover${(leaverStats.mover ?? 0) !== 1 ? 's' : ''} · ${leaverStats.roles_revoked} revoked · ${leaverStats.archived} archived`
              : 'No lifecycle data'}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Scale className="w-4 h-4 text-blue-500" />
            <span className="text-sm font-medium text-muted-foreground">Open DFNexus Issues</span>
          </div>
          <p className={`text-2xl font-bold ${(govStats?.critical || 0) > 0 ? 'text-red-500' : ''}`}>
            {govStats?.open ?? '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {govStats ? `${govStats.total} total, ${govStats.critical} critical` : 'No project linked'}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Ghost className="w-4 h-4 text-amber-500" />
            <span className="text-sm font-medium text-muted-foreground">Dormant Roles</span>
          </div>
          <p className={`text-2xl font-bold ${(dormantCount?.count || 0) > 0 ? 'text-amber-500' : ''}`}>
            {dormantCount?.count ?? '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {(dormantCount?.count || 0) > 0 ? (
              <button onClick={() => onNavigate?.('assignments')} className="text-primary hover:underline">
                Review dormant assignments
              </button>
            ) : (
              'No dormant roles detected'
            )}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Flame className="w-4 h-4 text-orange-500" />
            <span className="text-sm font-medium text-muted-foreground">Elevated Sessions</span>
          </div>
          <p className={`text-2xl font-bold ${(elevatedCount?.count || 0) > 0 ? 'text-orange-500' : ''}`}>
            {elevatedCount?.count ?? '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {(elevatedCount?.count || 0) > 0 ? (
              <button onClick={() => onNavigate?.('assignments')} className="text-primary hover:underline">
                View active sessions
              </button>
            ) : (
              'No active firefighter access'
            )}
          </p>
        </div>
      </div>

      {/* AI Risk + Intelligence Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Brain className="w-4 h-4 text-violet-500" />
            <span className="text-sm font-medium text-muted-foreground">Avg. Risk Score</span>
          </div>
          <p className={`text-2xl font-bold tabular-nums ${
            riskStats?.average_score != null
              ? riskStats.average_score <= 40 ? 'text-emerald-500' : riskStats.average_score <= 60 ? 'text-amber-500' : 'text-red-500'
              : ''
          }`}>
            {riskStats?.average_score != null ? riskStats.average_score.toFixed(0) : '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {riskStats?.total_assessed ? `${riskStats.total_assessed} user${riskStats.total_assessed !== 1 ? 's' : ''} assessed` : 'Run AI Risk Assess to start'}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <ShieldAlert className="w-4 h-4 text-red-500" />
            <span className="text-sm font-medium text-muted-foreground">High Risk Users</span>
          </div>
          <p className={`text-2xl font-bold ${(riskStats?.high_risk_count || 0) > 0 ? 'text-red-500' : ''}`}>
            {riskStats?.high_risk_count ?? '—'}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {riskStats?.critical_count ? `${riskStats.critical_count} critical` : 'Score > 60'}
          </p>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <div className="flex items-center gap-3 mb-2">
            <Brain className="w-4 h-4 text-violet-500" />
            <span className="text-sm font-medium text-muted-foreground">Risk Distribution</span>
          </div>
          {riskStats?.distribution ? (
            <div className="flex gap-1 mt-1">
              {[
                { key: 'low', color: 'bg-emerald-500', label: 'L' },
                { key: 'moderate', color: 'bg-blue-500', label: 'M' },
                { key: 'elevated', color: 'bg-amber-500', label: 'E' },
                { key: 'high', color: 'bg-orange-500', label: 'H' },
                { key: 'critical', color: 'bg-red-500', label: 'C' },
              ].map(b => {
                const count = riskStats.distribution[b.key as keyof typeof riskStats.distribution] || 0
                return (
                  <div key={b.key} className="flex-1 text-center">
                    <div className={`h-6 rounded ${b.color} flex items-center justify-center text-[10px] font-bold text-white`}>
                      {count}
                    </div>
                    <div className="text-[9px] text-muted-foreground mt-0.5">{b.label}</div>
                  </div>
                )
              })}
            </div>
          ) : (
            <p className="text-2xl font-bold">—</p>
          )}
          <p className="text-xs text-muted-foreground mt-1">Low · Mod · Elev · High · Crit</p>
        </div>
      </div>

      {/* Getting Started */}
      <div className="bg-card border border-border rounded-xl p-6">
        <h3 className="text-lg font-semibold mb-3">Getting Started</h3>
        <ol className="space-y-2 text-sm text-muted-foreground">
          <li className="flex items-start gap-2">
            <span className="font-bold text-primary">1.</span>
            <span>Configure an Oracle Fusion connection (or link from DFMiner)</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="font-bold text-primary">2.</span>
            <span>Discover Oracle Fusion users and roles</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="font-bold text-primary">3.</span>
            <span>Run a compliance scan to check role assignments</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="font-bold text-primary">4.</span>
            <span>Assign missing roles and data access through the approval workflow</span>
          </li>
        </ol>
      </div>
    </div>
  )
}

function NotificationDropdown() {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const { data: unread } = useDFSecureUnreadCount()
  const { data: notifications } = useDFSecureNotificationsList({ limit: 10 })
  const markRead = useDFSecureMarkNotificationRead()
  const markAllRead = useDFSecureMarkAllRead()
  const count = unread?.count || 0

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClick)
    return () => document.removeEventListener('mousedown', handleClick)
  }, [])

  const typeIcon: Record<string, string> = {
    APPROVAL_PENDING: 'bg-yellow-500/10 text-yellow-500',
    APPROVAL_DECIDED: 'bg-emerald-500/10 text-emerald-500',
    EXPIRY_WARNING: 'bg-amber-500/10 text-amber-500',
    SOD_VIOLATION: 'bg-red-500/10 text-red-500',
    SCAN_COMPLETE: 'bg-blue-500/10 text-blue-500',
    ASSIGNMENT_EXPIRED: 'bg-gray-500/10 text-gray-400',
    MONITORING_ALERT: 'bg-red-500/10 text-red-400',
  }

  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="relative p-2 text-muted-foreground hover:text-foreground transition-colors"
      >
        <Bell className="w-5 h-5" />
        {count > 0 && (
          <span className="absolute -top-0.5 -right-0.5 px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-red-500 text-white min-w-[18px] text-center leading-none">
            {count > 99 ? '99+' : count}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-full mt-2 w-96 bg-card border border-border rounded-xl shadow-2xl z-50 overflow-hidden">
          <div className="flex items-center justify-between px-4 py-3 border-b border-border">
            <h4 className="text-sm font-semibold">Notifications</h4>
            {count > 0 && (
              <button
                onClick={() => markAllRead.mutate()}
                className="flex items-center gap-1 text-xs text-primary hover:underline"
              >
                <CheckCheck className="w-3 h-3" /> Mark all read
              </button>
            )}
          </div>
          <div className="max-h-80 overflow-y-auto">
            {!notifications?.items.length ? (
              <div className="p-6 text-center text-sm text-muted-foreground">No notifications</div>
            ) : (
              notifications.items.map(n => (
                <div
                  key={n.id}
                  className={`flex items-start gap-3 px-4 py-3 border-b border-border/50 hover:bg-muted/30 cursor-pointer transition-colors ${!n.is_read ? 'bg-primary/5' : ''}`}
                  onClick={() => { if (!n.is_read) markRead.mutate(n.id) }}
                >
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${typeIcon[n.notification_type] || 'bg-muted text-muted-foreground'}`}>
                    <Bell className="w-3.5 h-3.5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm ${!n.is_read ? 'font-semibold' : 'font-medium text-muted-foreground'}`}>{n.title}</p>
                    <p className="text-xs text-muted-foreground mt-0.5 truncate">{n.message}</p>
                    <p className="text-[10px] text-muted-foreground/60 mt-1">{new Date(n.created_at).toLocaleString()}</p>
                  </div>
                  {!n.is_read && <div className="w-2 h-2 rounded-full bg-primary mt-2 flex-shrink-0" />}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function ToastOverlay({ toasts, onDismiss }: { toasts: { id: string; title: string; message: string; type: string }[]; onDismiss: (id: string) => void }) {
  if (!toasts.length) return null
  return (
    <div className="fixed bottom-4 right-4 z-[100] space-y-2 max-w-sm">
      {toasts.map(t => (
        <div key={t.id} className="bg-card border border-border rounded-lg shadow-lg p-3 flex items-start gap-3 animate-in slide-in-from-right">
          <Bell className="w-4 h-4 text-primary mt-0.5 flex-shrink-0" />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium">{t.title}</p>
            <p className="text-xs text-muted-foreground truncate">{t.message}</p>
          </div>
          <button onClick={() => onDismiss(t.id)} className="text-muted-foreground hover:text-foreground">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ))}
    </div>
  )
}

function DashboardWithAnalytics({ onNavigate }: { onNavigate: (tab: DFSecureTab) => void }) {
  const [view, setView] = useState<'overview' | 'analytics'>('overview')
  return (
    <div className="space-y-4">
      <div className="flex gap-1 bg-muted rounded-lg p-0.5 w-fit">
        <button
          onClick={() => setView('overview')}
          className={`px-4 py-1.5 text-xs font-medium rounded-md transition-colors ${
            view === 'overview' ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
          }`}
        >
          Overview
        </button>
        <button
          onClick={() => setView('analytics')}
          className={`px-4 py-1.5 text-xs font-medium rounded-md transition-colors ${
            view === 'analytics' ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
          }`}
        >
          Analytics
        </button>
      </div>
      {view === 'overview' ? <DashboardTab onNavigate={onNavigate} /> : <AnalyticsDashboard />}
    </div>
  )
}

export default function DFSecurePage() {
  const [activeTab, setActiveTab] = useState<DFSecureTab>('dashboard')
  const { data: approvalDashboard } = useDFSecureApprovalDashboard()
  const pendingCount = approvalDashboard?.pending_count || 0
  const { toasts, dismissToast } = useDFSecureSSE()

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            <span style={{ color: '#3b82f6' }}>DF</span>
            <span style={{ color: '#22c55e' }}>Secure</span>
          </h1>
          <p className="text-sm text-muted-foreground">Oracle Fusion Security Manager</p>
        </div>
        <NotificationDropdown />
      </div>

      {/* Tab Bar */}
      <div className="border-b border-border mb-4">
        <div className="flex gap-1 overflow-x-auto">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-3 py-2 text-sm font-medium border-b-2 transition-colors whitespace-nowrap
                ${activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
                }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
              {tab.id === 'approvals' && pendingCount > 0 && (
                <span className="ml-1 px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-yellow-500 text-white min-w-[18px] text-center">
                  {pendingCount}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-auto">
        {activeTab === 'dashboard' && (
          <DashboardWithAnalytics onNavigate={setActiveTab} />
        )}
        {activeTab === 'users' && <UsersTab />}
        {activeTab === 'role-matrix' && <RoleMatrixTab />}
        {activeTab === 'assignments' && <AssignmentsTab />}
        {activeTab === 'data-access' && <DataAccessTab />}
        {activeTab === 'scans' && <ScansTab />}
        {activeTab === 'ess-jobs' && <ESSJobsTab />}
        {activeTab === 'approvals' && <ApprovalsTab />}
        {activeTab === 'audit-trail' && <AuditTrailTab />}
        {activeTab === 'request-access' && <RequestAccessTab />}
        {activeTab === 'settings' && <SettingsTab />}
      </div>

      {/* Toast Notifications */}
      <ToastOverlay toasts={toasts} onDismiss={dismissToast} />
    </div>
  )
}
