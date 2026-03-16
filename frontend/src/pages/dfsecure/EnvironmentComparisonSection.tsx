/**
 * DFSecure — Environment Comparison Section
 * Compare role assignments between two Oracle Fusion connections (e.g., DEV vs PROD).
 */
import { useState, useMemo } from 'react'
import { ArrowLeftRight, Loader2, CheckCircle, AlertTriangle } from 'lucide-react'
import { useDFSecureConnections, useDFSecureCompareEnvironments } from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

export default function EnvironmentComparisonSection() {
  const [sourceId, setSourceId] = useState('')
  const [targetId, setTargetId] = useState('')
  const [usernameFilter, setUsernameFilter] = useState('')

  const { data: connections } = useDFSecureConnections()
  const compareMut = useDFSecureCompareEnvironments()

  const handleCompare = () => {
    if (!sourceId || !targetId) return
    compareMut.mutate({
      source_connection_id: sourceId,
      target_connection_id: targetId,
      username_filter: usernameFilter || undefined,
    })
  }

  const result = compareMut.data
  const connMap = useMemo(() => {
    const m = new Map<string, string>()
    connections?.items?.forEach(c => m.set(c.id, c.name))
    return m
  }, [connections])

  const diffRows = useMemo(() => {
    if (!result?.differences) return []
    return result.differences.map((d, i) => ({
      id: String(i),
      username: d.username,
      only_in_source: d.only_in_source.join(', ') || '—',
      only_in_target: d.only_in_target.join(', ') || '—',
      common_roles: d.common_roles.length,
      source_count: d.source_role_count,
      target_count: d.target_role_count,
    }))
  }, [result])

  return (
    <div className="space-y-4">
      {/* Controls */}
      <div className="bg-card border border-border rounded-xl p-4 space-y-3">
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <ArrowLeftRight className="w-4 h-4" /> Environment Comparison
        </h3>
        <p className="text-xs text-muted-foreground">
          Compare role assignments between two Oracle Fusion connections using locally discovered data.
        </p>
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Source Environment</label>
            <select value={sourceId} onChange={e => setSourceId(e.target.value)}
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
              <option value="">Select source...</option>
              {connections?.items?.filter(c => c.id !== targetId).map(c => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Target Environment</label>
            <select value={targetId} onChange={e => setTargetId(e.target.value)}
              className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm">
              <option value="">Select target...</option>
              {connections?.items?.filter(c => c.id !== sourceId).map(c => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted-foreground block mb-1">Username Filter (optional)</label>
            <input value={usernameFilter} onChange={e => setUsernameFilter(e.target.value)}
              placeholder="e.g. john" className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
          </div>
        </div>
        <button onClick={handleCompare} disabled={!sourceId || !targetId || compareMut.isPending}
          className="flex items-center gap-1.5 px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
          {compareMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowLeftRight className="w-4 h-4" />}
          Compare
        </button>
        {compareMut.isError && (
          <p className="text-xs text-destructive">{(compareMut.error as Error).message}</p>
        )}
      </div>

      {/* Results */}
      {result && (
        <div className="space-y-3">
          {/* Summary cards */}
          <div className="grid grid-cols-4 gap-3">
            <div className="bg-card border border-border rounded-lg p-3 text-center">
              <div className="text-2xl font-bold">{result.summary.users_compared}</div>
              <div className="text-xs text-muted-foreground">Users Compared</div>
            </div>
            <div className="bg-card border border-border rounded-lg p-3 text-center">
              <div className="text-2xl font-bold text-emerald-500 flex items-center justify-center gap-1">
                <CheckCircle className="w-5 h-5" /> {result.summary.users_matching}
              </div>
              <div className="text-xs text-muted-foreground">Matching</div>
            </div>
            <div className="bg-card border border-border rounded-lg p-3 text-center">
              <div className="text-2xl font-bold text-yellow-500 flex items-center justify-center gap-1">
                <AlertTriangle className="w-5 h-5" /> {result.summary.users_different}
              </div>
              <div className="text-xs text-muted-foreground">Different</div>
            </div>
            <div className="bg-card border border-border rounded-lg p-3 text-center">
              <div className="text-xs text-muted-foreground">
                {connMap.get(result.source_connection_id) || 'Source'} vs {connMap.get(result.target_connection_id) || 'Target'}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                {new Date(result.compared_at).toLocaleString()}
              </div>
            </div>
          </div>

          {/* Differences grid */}
          {diffRows.length > 0 ? (
            <OracleDataGrid
              rows={diffRows}
              columns={['username', 'only_in_source', 'only_in_target', 'common_roles', 'source_count', 'target_count']}
              totalRows={diffRows.length}
              isLoading={false}
              defaultPageSize={50}
            />
          ) : (
            <div className="text-center text-emerald-500 py-8">
              <CheckCircle className="w-8 h-8 mx-auto mb-2" />
              <p className="text-sm font-medium">All users match between environments</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
