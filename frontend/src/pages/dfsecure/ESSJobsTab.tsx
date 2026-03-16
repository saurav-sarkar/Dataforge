/**
 * DFSecure — ESS Jobs Tab
 * Submit and monitor Oracle Fusion ESS security sync jobs.
 * Uses OracleDataGrid for job history.
 */
import { useState, useMemo } from 'react'
import { Play, RefreshCw } from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureESSJobs,
  useDFSecureSubmitESSJob,
  useDFSecureESSJobTemplates,
} from '../../hooks/useDFSecure'
import OracleDataGrid from '../../components/OracleDataGrid'

export default function ESSJobsTab() {
  const [connectionId, setConnectionId] = useState('')
  const [selectedJobType, setSelectedJobType] = useState('')

  const { data: connections } = useDFSecureConnections()
  const { data: jobs, isLoading, refetch } = useDFSecureESSJobs({ connection_id: connectionId || undefined })
  const { data: templates } = useDFSecureESSJobTemplates()
  const submitMutation = useDFSecureSubmitESSJob()
  const templateItems = templates?.items || []

  function handleSubmit() {
    if (!connectionId || !selectedJobType) return
    submitMutation.mutate(
      { connection_id: connectionId, job_type: selectedJobType },
      { onSuccess: () => setSelectedJobType('') }
    )
  }

  const categories = [...new Set(templateItems.map(t => t.category))]

  const rows = useMemo(() => {
    if (!jobs?.items) return []
    return jobs.items.map(j => ({
      id: j.id,
      job_type: j.job_type,
      status: j.status,
      ess_request_id: j.ess_request_id ?? '—',
      submitted_at: j.submitted_at ? new Date(j.submitted_at).toLocaleString() : '—',
      completed_at: j.completed_at ? new Date(j.completed_at).toLocaleString() : '—',
      result_message: j.result_message || '—',
    }))
  }, [jobs])

  return (
    <div className="space-y-4">
      {/* Submit Panel */}
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-sm font-semibold mb-3 flex items-center gap-2">
          <Play className="w-4 h-4" />
          Submit ESS Job
        </h3>
        <div className="flex items-end gap-3">
          <div className="flex-1">
            <label className="text-xs text-muted-foreground block mb-1">Connection</label>
            <select value={connectionId} onChange={e => setConnectionId(e.target.value)} className="w-full bg-background border border-border rounded px-3 py-2 text-sm">
              <option value="">Select connection...</option>
              {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div className="flex-1">
            <label className="text-xs text-muted-foreground block mb-1">Job Type</label>
            <select value={selectedJobType} onChange={e => setSelectedJobType(e.target.value)} className="w-full bg-background border border-border rounded px-3 py-2 text-sm">
              <option value="">Select job...</option>
              {categories.map(cat => (
                <optgroup key={cat} label={cat}>
                  {templateItems.filter(t => t.category === cat).map(t => (
                    <option key={t.job_type} value={t.job_type}>{t.description}</option>
                  ))}
                </optgroup>
              ))}
            </select>
          </div>
          <button
            onClick={handleSubmit}
            disabled={!connectionId || !selectedJobType || submitMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            {submitMutation.isPending ? 'Submitting...' : 'Submit'}
          </button>
        </div>
        {submitMutation.isError && <p className="text-red-500 text-xs mt-2">{(submitMutation.error as Error).message}</p>}
      </div>

      {/* Job History Grid */}
      {!jobs?.items?.length && !isLoading ? (
        <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
          <Play className="w-10 h-10 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No ESS jobs submitted yet</p>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['job_type', 'status', 'ess_request_id', 'submitted_at', 'completed_at', 'result_message']}
          totalRows={jobs?.total || rows.length}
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
