/**
 * DFSecure — Webhook Configuration Panel
 * CRUD for webhook endpoints with event type selection and test button.
 */
import { useState } from 'react'
import { Webhook, Plus, Trash2, Zap, CheckCircle, XCircle, Loader2 } from 'lucide-react'
import {
  useDFSecureWebhooks,
  useDFSecureCreateWebhook,
  useDFSecureUpdateWebhook,
  useDFSecureDeleteWebhook,
  useDFSecureTestWebhook,
  useDFSecureWebhookEventTypes,
} from '../../hooks/useDFSecure'

const STATUS_BADGE: Record<string, string> = {
  active: 'bg-emerald-500/15 text-emerald-600',
  inactive: 'bg-zinc-500/15 text-zinc-500',
  failing: 'bg-red-500/15 text-red-600',
}

export default function WebhookConfigPanel() {
  const { data: webhooks, isLoading } = useDFSecureWebhooks()
  const { data: eventTypesData } = useDFSecureWebhookEventTypes()
  const createMutation = useDFSecureCreateWebhook()
  const updateMutation = useDFSecureUpdateWebhook()
  const deleteMutation = useDFSecureDeleteWebhook()
  const testMutation = useDFSecureTestWebhook()
  const [showForm, setShowForm] = useState(false)
  const [formName, setFormName] = useState('')
  const [formUrl, setFormUrl] = useState('')
  const [formSecret, setFormSecret] = useState('')
  const [formEvents, setFormEvents] = useState<string[]>([])
  const [testResult, setTestResult] = useState<{ id: string; success: boolean; msg: string } | null>(null)

  const eventTypes = eventTypesData?.event_types || []

  const handleCreate = () => {
    if (!formName || !formUrl || formEvents.length === 0) return
    createMutation.mutate(
      { name: formName, url: formUrl, secret: formSecret || undefined, event_types: formEvents },
      { onSuccess: () => { setShowForm(false); setFormName(''); setFormUrl(''); setFormSecret(''); setFormEvents([]) } },
    )
  }

  const toggleEvent = (evt: string) => {
    setFormEvents(prev => prev.includes(evt) ? prev.filter(e => e !== evt) : [...prev, evt])
  }

  const handleTest = (id: string) => {
    testMutation.mutate(id, {
      onSuccess: (data) => setTestResult({ id, success: data.success, msg: data.error || `Status ${data.status_code}` }),
    })
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <Webhook className="w-4 h-4 text-primary" />
          Webhook Connectors
        </h3>
        <button
          onClick={() => setShowForm(true)}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground hover:bg-primary/90"
        >
          <Plus className="w-3.5 h-3.5" /> Add Webhook
        </button>
      </div>

      {/* Create Form */}
      {showForm && (
        <div className="border border-border rounded-lg p-4 bg-card space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input
              value={formName} onChange={e => setFormName(e.target.value)}
              placeholder="Webhook name" className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
            />
            <input
              value={formUrl} onChange={e => setFormUrl(e.target.value)}
              placeholder="https://hooks.example.com/..." className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
            />
          </div>
          <input
            value={formSecret} onChange={e => setFormSecret(e.target.value)}
            placeholder="Signing secret (optional)" className="w-full px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
          />
          <div>
            <p className="text-xs font-medium text-muted-foreground mb-1.5">Subscribe to events:</p>
            <div className="flex flex-wrap gap-1.5">
              {eventTypes.map(evt => (
                <button
                  key={evt}
                  onClick={() => toggleEvent(evt)}
                  className={`px-2 py-0.5 text-xs rounded-full border transition-colors ${
                    formEvents.includes(evt) ? 'bg-primary text-primary-foreground border-primary' : 'border-border text-muted-foreground hover:border-foreground'
                  }`}
                >
                  {evt}
                </button>
              ))}
            </div>
          </div>
          <div className="flex gap-2">
            <button onClick={handleCreate} disabled={createMutation.isPending || !formName || !formUrl || formEvents.length === 0}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
              {createMutation.isPending ? 'Creating...' : 'Create'}
            </button>
            <button onClick={() => setShowForm(false)} className="px-3 py-1.5 text-xs rounded-lg border border-border hover:bg-muted">Cancel</button>
          </div>
        </div>
      )}

      {/* Webhook List */}
      {isLoading ? (
        <div className="text-sm text-muted-foreground py-8 text-center"><Loader2 className="w-5 h-5 animate-spin inline mr-2" />Loading...</div>
      ) : !webhooks?.items.length ? (
        <div className="text-sm text-muted-foreground py-8 text-center">No webhooks configured</div>
      ) : (
        <div className="space-y-2">
          {webhooks.items.map(w => {
            const status = !w.is_active ? 'inactive' : w.failure_count >= 3 ? 'failing' : 'active'
            const badgeClass = STATUS_BADGE[status]
            return (
              <div key={w.id} className="border border-border rounded-lg p-3 bg-card flex items-center justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm">{w.name}</span>
                    <span className={`px-1.5 py-0.5 text-[10px] font-semibold rounded ${badgeClass}`}>{status}</span>
                  </div>
                  <p className="text-xs text-muted-foreground truncate mt-0.5">{w.url}</p>
                  <div className="flex gap-1 mt-1">
                    {w.event_types.map(e => (
                      <span key={e} className="px-1.5 py-0.5 text-[9px] bg-muted rounded">{e}</span>
                    ))}
                  </div>
                  {w.last_triggered_at && (
                    <p className="text-[10px] text-muted-foreground mt-1">
                      Last triggered: {new Date(w.last_triggered_at).toLocaleString()} — Status: {w.last_status_code || 'N/A'}
                    </p>
                  )}
                  {testResult?.id === w.id && (
                    <p className={`text-xs mt-1 ${testResult.success ? 'text-emerald-500' : 'text-red-500'}`}>
                      {testResult.success ? <CheckCircle className="w-3 h-3 inline mr-1" /> : <XCircle className="w-3 h-3 inline mr-1" />}
                      Test: {testResult.msg}
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-1.5 ml-3">
                  <button
                    onClick={() => handleTest(w.id)}
                    disabled={testMutation.isPending}
                    className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted"
                    title="Test webhook"
                  >
                    <Zap className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => updateMutation.mutate({ id: w.id, data: { is_active: !w.is_active } })}
                    className={`px-2 py-0.5 text-[10px] rounded ${w.is_active ? 'bg-emerald-500/15 text-emerald-600' : 'bg-zinc-500/15 text-zinc-500'}`}
                  >
                    {w.is_active ? 'Active' : 'Disabled'}
                  </button>
                  <button
                    onClick={() => { if (confirm('Delete this webhook?')) deleteMutation.mutate(w.id) }}
                    className="p-1.5 rounded-lg text-red-400 hover:text-red-500 hover:bg-red-500/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
