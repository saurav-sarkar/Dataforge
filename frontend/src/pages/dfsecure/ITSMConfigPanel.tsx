/**
 * DFSecure — ITSM Configuration Panel
 * ServiceNow/Jira connector management in Settings tab.
 */
import { useState } from 'react'
import { Ticket, Plus, Trash2, Zap, Loader2 } from 'lucide-react'
import {
  useDFSecureITSMIntegrations,
  useDFSecureCreateITSM,
  useDFSecureDeleteITSM,
  useDFSecureTestITSM,
  useDFSecureConnections,
} from '../../hooks/useDFSecure'

export default function ITSMConfigPanel() {
  const { data: integrations, isLoading } = useDFSecureITSMIntegrations()
  const { data: connections } = useDFSecureConnections()
  const createMut = useDFSecureCreateITSM()
  const deleteMut = useDFSecureDeleteITSM()
  const testMut = useDFSecureTestITSM()
  const [showForm, setShowForm] = useState(false)
  const [connId, setConnId] = useState('')
  const [itsmType, setItsmType] = useState('SERVICENOW')
  const [baseUrl, setBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [projectKey, setProjectKey] = useState('')
  const [testResult, setTestResult] = useState<{ id: string; success: boolean; msg: string } | null>(null)

  const handleCreate = () => {
    if (!connId || !baseUrl) return
    createMut.mutate(
      { connection_id: connId, itsm_type: itsmType, base_url: baseUrl, api_key: apiKey || undefined, project_key: projectKey || undefined },
      { onSuccess: () => { setShowForm(false); setBaseUrl(''); setApiKey(''); setProjectKey('') } },
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <Ticket className="w-4 h-4 text-primary" />
          External ITSM Connectors
          <span className="text-[10px] bg-muted px-1.5 py-0.5 rounded text-muted-foreground">Optional</span>
        </h3>
        <button onClick={() => setShowForm(true)} className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
          <Plus className="w-3.5 h-3.5" /> Add ITSM
        </button>
      </div>

      {showForm && (
        <div className="border border-border rounded-lg p-4 bg-card space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <select value={connId} onChange={e => setConnId(e.target.value)} className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background">
              <option value="">Select connection...</option>
              {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <select value={itsmType} onChange={e => setItsmType(e.target.value)} className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background">
              <option value="SERVICENOW">ServiceNow</option>
              <option value="JIRA">Jira</option>
              <option value="AZURE_DEVOPS">Azure DevOps</option>
            </select>
          </div>
          <input value={baseUrl} onChange={e => setBaseUrl(e.target.value)} placeholder="Base URL (e.g., https://instance.service-now.com)" className="w-full px-3 py-1.5 text-sm border border-border rounded-lg bg-background" />
          <div className="grid grid-cols-2 gap-3">
            <input value={apiKey} onChange={e => setApiKey(e.target.value)} placeholder="API Key / Token" type="password" className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background" />
            <input value={projectKey} onChange={e => setProjectKey(e.target.value)} placeholder="Project Key (Jira only)" className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleCreate} disabled={createMut.isPending || !connId || !baseUrl} className="px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground disabled:opacity-50">
              {createMut.isPending ? 'Creating...' : 'Create'}
            </button>
            <button onClick={() => setShowForm(false)} className="px-3 py-1.5 text-xs rounded-lg border border-border hover:bg-muted">Cancel</button>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="text-sm text-muted-foreground py-6 text-center"><Loader2 className="w-5 h-5 animate-spin inline mr-2" />Loading...</div>
      ) : !integrations?.items.length ? (
        <div className="text-sm text-muted-foreground py-6 text-center">No ITSM integrations configured. This is optional for enterprise customers.</div>
      ) : (
        <div className="space-y-2">
          {integrations.items.map(i => (
            <div key={i.id} className="border border-border rounded-lg p-3 bg-card flex items-center justify-between">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="px-1.5 py-0.5 text-[10px] font-bold rounded bg-blue-500/15 text-blue-600">{i.itsm_type}</span>
                  <span className="text-sm font-medium truncate">{i.base_url}</span>
                  <span className={`px-1.5 py-0.5 text-[10px] rounded ${i.is_active ? 'bg-emerald-500/15 text-emerald-600' : 'bg-zinc-500/15 text-zinc-500'}`}>
                    {i.is_active ? 'Active' : 'Disabled'}
                  </span>
                </div>
                {i.project_key && <p className="text-xs text-muted-foreground mt-0.5">Project: {i.project_key}</p>}
                {testResult?.id === i.id && (
                  <p className={`text-xs mt-1 ${testResult.success ? 'text-emerald-500' : 'text-red-500'}`}>
                    Test: {testResult.success ? 'Connected' : testResult.msg}
                  </p>
                )}
              </div>
              <div className="flex gap-1.5 ml-3">
                <button onClick={() => testMut.mutate(i.id, { onSuccess: (r) => setTestResult({ id: i.id, success: r.success, msg: r.error || 'OK' }) })}
                  className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted" title="Test">
                  <Zap className="w-4 h-4" />
                </button>
                <button onClick={() => { if (confirm('Delete?')) deleteMut.mutate(i.id) }}
                  className="p-1.5 rounded-lg text-red-400 hover:text-red-500 hover:bg-red-500/10">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
