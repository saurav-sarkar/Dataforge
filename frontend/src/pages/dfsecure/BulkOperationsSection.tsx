/**
 * DFSecure — Bulk Operations Section
 * Upload XLSX → preview → confirm → track progress for bulk role assignments.
 * Supports SSE progress streaming (7.12) with fallback to polling.
 */
import { useState, useRef, useMemo, useEffect } from 'react'
import { Upload, Download, FileSpreadsheet, Loader2, CheckCircle, XCircle, Clock, AlertTriangle } from 'lucide-react'
import {
  useDFSecureBulkOperations,
  useDFSecureBulkOperation,
  useDFSecurePreviewBulkUpload,
  useDFSecureConfirmBulkUpload,
  useDFSecureConnections,
} from '../../hooks/useDFSecure'
import { bulkTemplateUrl, bulkProgressUrl } from '../../lib/dfsecure-api'
import type { BulkUploadPreviewResponse } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'

/** 7.12 — SSE progress data shape */
interface BulkProgressEvent {
  status: string
  total_items: number
  items_processed: number
  items_succeeded: number
  items_failed: number
  percent: number
  result_summary?: Record<string, number>
}

/** 7.12 — Hook to consume bulk operation SSE progress stream */
function useBulkProgressSSE(operationId: string | undefined) {
  const [progress, setProgress] = useState<BulkProgressEvent | null>(null)
  const [isComplete, setIsComplete] = useState(false)

  useEffect(() => {
    if (!operationId) { setProgress(null); setIsComplete(false); return }

    const eventSource = new EventSource(bulkProgressUrl(operationId))

    eventSource.addEventListener('progress', (e) => {
      setProgress(JSON.parse(e.data))
    })

    eventSource.addEventListener('complete', (e) => {
      setProgress(JSON.parse(e.data))
      setIsComplete(true)
      eventSource.close()
    })

    eventSource.addEventListener('error', () => {
      setIsComplete(true)
      eventSource.close()
    })

    eventSource.onerror = () => {
      eventSource.close()
    }

    return () => eventSource.close()
  }, [operationId])

  return { progress, isComplete }
}

const STATUS_ICONS: Record<string, React.ReactNode> = {
  PENDING: <Clock className="w-3.5 h-3.5 text-muted-foreground" />,
  IN_PROGRESS: <Loader2 className="w-3.5 h-3.5 text-blue-400 animate-spin" />,
  COMPLETED: <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />,
  FAILED: <XCircle className="w-3.5 h-3.5 text-destructive" />,
}

export default function BulkOperationsSection() {
  const [connectionId, setConnectionId] = useState('')
  const [preview, setPreview] = useState<BulkUploadPreviewResponse | null>(null)
  const [justification, setJustification] = useState('')
  const [detailId, setDetailId] = useState<string | undefined>()
  const fileRef = useRef<HTMLInputElement>(null)

  const { data: connections } = useDFSecureConnections()
  const { data: operations, isLoading: opsLoading } = useDFSecureBulkOperations(
    connectionId ? { connection_id: connectionId } : undefined
  )
  const { data: detail } = useDFSecureBulkOperation(detailId)
  const { progress: sseProgress } = useBulkProgressSSE(
    detailId && detail?.status === 'IN_PROGRESS' ? detailId : undefined
  )
  const previewMut = useDFSecurePreviewBulkUpload()
  const confirmMut = useDFSecureConfirmBulkUpload()

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !connectionId) return
    previewMut.mutate({ connectionId, file }, {
      onSuccess: (data) => setPreview(data),
    })
    e.target.value = ''
  }

  const handleConfirm = () => {
    if (!preview || !connectionId) return
    const validRows = preview.rows
      .filter(r => r.valid)
      .map(r => ({ row_number: r.row_number, username: r.username, role_code: r.role_code, action: r.action, valid: true }))
    confirmMut.mutate({
      connection_id: connectionId,
      file_name: preview.file_name,
      rows: validRows,
      justification: justification || undefined,
    }, {
      onSuccess: (op) => {
        setPreview(null)
        setJustification('')
        setDetailId(op.id)
      },
    })
  }

  const opRows = useMemo(() => {
    if (!operations?.items) return []
    return operations.items.map(op => ({
      id: op.id,
      source_file_name: op.source_file_name || '—',
      status: op.status,
      total_items: op.total_items,
      items_succeeded: op.items_succeeded,
      items_failed: op.items_failed,
      created_at: new Date(op.created_at).toLocaleString(),
    }))
  }, [operations])

  const detailRows = useMemo(() => {
    if (!detail?.items) return []
    return detail.items.map(item => ({
      id: item.id,
      username: item.username,
      role_code: item.role_code,
      action: item.action,
      status: item.status,
      error_message: item.error_message || '—',
    }))
  }, [detail])

  return (
    <div className="space-y-4">
      {/* Controls */}
      <div className="flex items-center gap-2 flex-wrap">
        <select value={connectionId} onChange={e => { setConnectionId(e.target.value); setPreview(null); setDetailId(undefined) }}
          className="bg-background border border-border rounded px-3 py-1.5 text-sm">
          <option value="">Select connection...</option>
          {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>

        <input ref={fileRef} type="file" accept=".xlsx,.xls" onChange={handleFileSelect} className="hidden" />
        <button onClick={() => fileRef.current?.click()} disabled={!connectionId || previewMut.isPending}
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
          {previewMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          Upload XLSX
        </button>

        <a href={bulkTemplateUrl()} download
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50">
          <Download className="w-4 h-4" /> Template
        </a>
      </div>

      {previewMut.isError && (
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-3 text-sm text-destructive">
          {(previewMut.error as Error).message}
        </div>
      )}

      {/* Preview panel */}
      {preview && (
        <div className="bg-card border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              <FileSpreadsheet className="w-4 h-4" /> Preview: {preview.file_name}
            </h3>
            <div className="flex items-center gap-3 text-xs">
              <span className="text-emerald-500">{preview.valid_rows} valid</span>
              {preview.invalid_rows > 0 && <span className="text-destructive">{preview.invalid_rows} invalid</span>}
              <span className="text-muted-foreground">{preview.total_rows} total</span>
            </div>
          </div>

          <div className="border border-border rounded-lg overflow-auto max-h-[300px]">
            <table className="w-full text-xs">
              <thead className="bg-muted/30 sticky top-0">
                <tr>
                  <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Row</th>
                  <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Username</th>
                  <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Role Code</th>
                  <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Action</th>
                  <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Status</th>
                </tr>
              </thead>
              <tbody>
                {preview.rows.map(r => (
                  <tr key={r.row_number} className={`border-t border-border/50 ${r.valid ? '' : 'bg-destructive/5'}`}>
                    <td className="px-3 py-1">{r.row_number}</td>
                    <td className="px-3 py-1">{r.username}</td>
                    <td className="px-3 py-1 font-mono text-[11px]">{r.role_code}</td>
                    <td className="px-3 py-1">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${
                        r.action === 'ASSIGN' ? 'bg-emerald-500/10 text-emerald-500' : 'bg-red-500/10 text-red-400'
                      }`}>
                        {r.action}
                      </span>
                    </td>
                    <td className="px-3 py-1">
                      {r.valid
                        ? <span className="text-emerald-500 flex items-center gap-1"><CheckCircle className="w-3 h-3" /> OK</span>
                        : <span className="text-destructive flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> {r.error}</span>
                      }
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {preview.valid_rows > 0 && (
            <div className="space-y-2">
              <div>
                <label className="text-xs text-muted-foreground block mb-1">Justification (optional)</label>
                <input value={justification} onChange={e => setJustification(e.target.value)}
                  placeholder="Reason for bulk assignment"
                  className="w-full bg-background border border-border rounded px-2 py-1.5 text-sm" />
              </div>
              <div className="flex gap-2">
                <button onClick={handleConfirm} disabled={confirmMut.isPending}
                  className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
                  {confirmMut.isPending ? 'Submitting...' : `Confirm & Process ${preview.valid_rows} rows`}
                </button>
                <button onClick={() => setPreview(null)} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Active operation detail (auto-refresh) */}
      {detail && (
        <div className="bg-card border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              {STATUS_ICONS[detail.status] || null}
              Operation: {detail.source_file_name || detail.id.slice(0, 8)}
              <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                detail.status === 'COMPLETED' ? 'bg-emerald-500/10 text-emerald-500'
                  : detail.status === 'FAILED' ? 'bg-red-500/10 text-red-400'
                    : 'bg-blue-500/10 text-blue-400'
              }`}>
                {detail.status}
              </span>
            </h3>
            <div className="text-xs text-muted-foreground">
              {(sseProgress?.items_processed ?? detail.items_processed)}/{detail.total_items} processed |
              <span className="text-emerald-500 ml-1">{sseProgress?.items_succeeded ?? detail.items_succeeded} OK</span>
              {(sseProgress?.items_failed ?? detail.items_failed) > 0 && (
                <span className="text-destructive ml-1">{sseProgress?.items_failed ?? detail.items_failed} failed</span>
              )}
            </div>
          </div>

          {/* Progress bar — uses SSE for smooth updates, falls back to polling */}
          {detail.total_items > 0 && (
            <div className="w-full bg-muted rounded-full h-2">
              <div className="bg-primary rounded-full h-2 transition-all duration-500"
                style={{ width: `${sseProgress?.percent ?? ((detail.items_processed / detail.total_items) * 100)}%` }} />
            </div>
          )}

          {detail.items.length > 0 && (
            <OracleDataGrid
              rows={detailRows}
              columns={['username', 'role_code', 'action', 'status', 'error_message']}
              totalRows={detailRows.length}
              isLoading={false}
              defaultPageSize={25}
            />
          )}

          <button onClick={() => setDetailId(undefined)} className="text-xs text-muted-foreground hover:text-foreground">
            Close details
          </button>
        </div>
      )}

      {/* Operations history */}
      {!preview && !detail && connectionId && (
        <>
          {opsLoading || (operations?.items && operations.items.length > 0) ? (
            <OracleDataGrid
              rows={opRows}
              columns={['source_file_name', 'status', 'total_items', 'items_succeeded', 'items_failed', 'created_at']}
              totalRows={operations?.total || opRows.length}
              isLoading={opsLoading}
              defaultPageSize={25}
            />
          ) : (
            <div className="text-center text-muted-foreground py-8">
              <FileSpreadsheet className="w-8 h-8 mx-auto mb-2 opacity-30" />
              <p className="text-sm">No bulk operations yet</p>
              <p className="text-xs mt-1">Upload an XLSX file or download the template to get started</p>
            </div>
          )}

          {/* Clickable rows to expand */}
          {operations?.items && operations.items.length > 0 && (
            <div className="space-y-1">
              {operations.items.map(op => (
                <button key={op.id} onClick={() => setDetailId(op.id)}
                  className="w-full flex items-center justify-between px-3 py-2 border border-border rounded-lg bg-card hover:bg-muted/20 text-left">
                  <div className="flex items-center gap-2">
                    {STATUS_ICONS[op.status] || null}
                    <span className="text-sm">{op.source_file_name || op.id.slice(0, 8)}</span>
                    <span className="text-xs text-muted-foreground">{op.total_items} items</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="text-emerald-500">{op.items_succeeded}</span> / <span className="text-destructive">{op.items_failed}</span>
                    <span>{new Date(op.created_at).toLocaleDateString()}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
