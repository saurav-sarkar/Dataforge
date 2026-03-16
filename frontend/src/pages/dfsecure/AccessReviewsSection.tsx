/**
 * DFSecure — Access Reviews (Recertification) Section
 * Create review campaigns, export worksheets, import sign-off results.
 */
import { useState, useRef, useMemo } from 'react'
import { ClipboardCheck, Plus, Download, Upload, Loader2 } from 'lucide-react'
import {
  useDFSecureConnections,
  useDFSecureAccessReviews,
  useDFSecureCreateAccessReview,
  useDFSecureImportReviewSignoff,
} from '../../hooks/useDFSecure'
import { exportReviewWorksheet } from '../../lib/dfsecure-api'
import type { AccessReviewCreateInput } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'

const STATUS_COLORS: Record<string, string> = {
  DRAFT: 'bg-muted text-muted-foreground',
  IN_PROGRESS: 'bg-blue-500/10 text-blue-400',
  COMPLETED: 'bg-emerald-500/10 text-emerald-500',
}

export default function AccessReviewsSection() {
  const [connectionId, setConnectionId] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [importReviewId, setImportReviewId] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const { data: connections } = useDFSecureConnections()
  const { data: reviews, isLoading } = useDFSecureAccessReviews(
    connectionId ? { connection_id: connectionId } : undefined
  )
  const createMut = useDFSecureCreateAccessReview()
  const importMut = useDFSecureImportReviewSignoff()

  // Create form state
  const [form, setForm] = useState<Omit<AccessReviewCreateInput, 'connection_id'>>({
    name: '',
    review_type: 'FULL',
    due_date: undefined,
    notes: undefined,
  })

  const handleCreate = () => {
    if (!connectionId || !form.name) return
    createMut.mutate({ connection_id: connectionId, ...form }, {
      onSuccess: () => {
        setShowCreate(false)
        setForm({ name: '', review_type: 'FULL', due_date: undefined, notes: undefined })
      },
    })
  }

  const handleImportFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !importReviewId) return
    importMut.mutate({ reviewId: importReviewId, file }, {
      onSuccess: () => setImportReviewId(null),
    })
    e.target.value = ''
  }

  const rows = useMemo(() => {
    if (!reviews?.items) return []
    return reviews.items.map(r => ({
      id: r.id,
      name: r.name,
      status: r.status,
      review_type: r.review_type,
      total_items: r.total_items,
      items_certified: r.items_certified,
      items_revoked: r.items_revoked,
      items_pending: r.items_pending,
      due_date: r.due_date || '—',
      created_at: new Date(r.created_at).toLocaleDateString(),
    }))
  }, [reviews])

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={connectionId} onChange={e => setConnectionId(e.target.value)}
        className="bg-background border border-border rounded px-3 py-1.5 text-sm">
        <option value="">Select connection...</option>
        {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <button onClick={() => setShowCreate(true)} disabled={!connectionId}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
        <Plus className="w-4 h-4" /> New Review
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      {/* Create dialog */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-card border border-border rounded-xl p-6 w-[480px] shadow-xl">
            <h3 className="text-lg font-semibold mb-4">New Access Review</h3>
            <div className="space-y-3">
              <div>
                <label className="text-xs font-medium text-muted-foreground">Review Name *</label>
                <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                  className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background"
                  placeholder="e.g. Q1 2026 Access Recertification" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-muted-foreground">Review Type</label>
                  <select value={form.review_type} onChange={e => setForm(f => ({ ...f, review_type: e.target.value }))}
                    className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                    <option value="FULL">Full</option>
                    <option value="MODULE">By Module</option>
                    <option value="USER">By User</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-medium text-muted-foreground">Due Date</label>
                  <input type="date" value={form.due_date || ''} onChange={e => setForm(f => ({ ...f, due_date: e.target.value || undefined }))}
                    className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" />
                </div>
              </div>
              <div>
                <label className="text-xs font-medium text-muted-foreground">Notes</label>
                <input value={form.notes || ''} onChange={e => setForm(f => ({ ...f, notes: e.target.value || undefined }))}
                  className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background"
                  placeholder="Optional notes" />
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-6">
              <button onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
              <button onClick={handleCreate} disabled={createMut.isPending || !form.name}
                className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
                {createMut.isPending ? 'Creating...' : 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Import file input (hidden) */}
      <input ref={fileRef} type="file" accept=".xlsx,.xls" onChange={handleImportFile} className="hidden" />

      {/* Import result feedback */}
      {importMut.isSuccess && (
        <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 text-xs rounded-lg p-3">
          Import complete: {importMut.data.certified} certified, {importMut.data.revoked} revoked
          {importMut.data.errors.length > 0 && `, ${importMut.data.errors.length} errors`}
        </div>
      )}
      {importMut.isError && (
        <div className="bg-destructive/10 border border-destructive/20 text-destructive text-xs rounded-lg p-3">
          {(importMut.error as Error).message}
        </div>
      )}

      {/* Grid */}
      {!isLoading && !reviews?.items?.length ? (
        <div className="space-y-2">
          <div className="flex items-center gap-3">{toolbar}</div>
          <div className="text-center text-muted-foreground py-12">
            <ClipboardCheck className="w-10 h-10 mx-auto mb-3 opacity-30" />
            <p className="font-medium">No access reviews</p>
            <p className="text-sm mt-1">Create a review campaign to start recertification</p>
          </div>
        </div>
      ) : (
        <OracleDataGrid
          rows={rows}
          columns={['name', 'status', 'review_type', 'total_items', 'items_certified', 'items_revoked', 'items_pending', 'due_date', 'created_at']}
          totalRows={reviews?.total || rows.length}
          isLoading={isLoading}
          toolbarExtra={toolbar}
          defaultPageSize={25}
        />
      )}

      {/* Review action cards */}
      {reviews?.items && reviews.items.length > 0 && (
        <div className="space-y-1">
          {reviews.items.map(r => (
            <div key={r.id} className="flex items-center justify-between px-3 py-2 border border-border rounded-lg bg-card">
              <div className="flex items-center gap-2">
                <ClipboardCheck className="w-3.5 h-3.5 text-primary" />
                <span className="text-sm font-medium">{r.name}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${STATUS_COLORS[r.status] || ''}`}>{r.status}</span>
                {r.due_date && <span className="text-xs text-muted-foreground">Due: {r.due_date}</span>}
              </div>
              <div className="flex items-center gap-2">
                {r.status !== 'COMPLETED' && (
                  <>
                    <a href={exportReviewWorksheet(r.id)} download
                      className="flex items-center gap-1 px-2 py-1 text-xs rounded border border-border hover:bg-muted/50">
                      <Download className="w-3 h-3" /> Export
                    </a>
                    <button onClick={() => { setImportReviewId(r.id); fileRef.current?.click() }}
                      disabled={importMut.isPending}
                      className="flex items-center gap-1 px-2 py-1 text-xs rounded border border-border hover:bg-muted/50 disabled:opacity-50">
                      {importMut.isPending && importReviewId === r.id
                        ? <Loader2 className="w-3 h-3 animate-spin" />
                        : <Upload className="w-3 h-3" />}
                      Import
                    </button>
                  </>
                )}
                <div className="text-xs text-muted-foreground">
                  {r.items_certified}/{r.total_items} certified
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
