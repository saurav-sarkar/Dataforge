/**
 * OracleDataViewerPage — Full-page Oracle data viewer with built-in fetch.
 *
 * Receives endpoint info via AppContext.pageState (OracleDataViewerState).
 * Shows fetch confirmation first (100 or all records), fetches from Oracle,
 * then displays results in AG Grid with full filtering, column visibility, search, CSV export.
 * Supports "Promote to Reference Table" to save data permanently.
 */
import { useState } from 'react'
import { useApp } from '@/App'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog'
import {
  ArrowLeft, Database, Download, Loader2, Radar, Upload, XCircle,
} from 'lucide-react'
import { toast } from 'sonner'
import OracleDataGrid from '@/components/OracleDataGrid'
import { usePromoteToReference } from '@/hooks/useProjectData'
import { oracleFusionApi } from '@/lib/project-api'
import type {
  OracleDataViewerState, OracleDataFetchResponse, PromoteToReferenceRequest,
} from '@/lib/project-types'

// HTTP method badge colors (duplicated small subset)
const METHOD_COLORS: Record<string, string> = {
  GET:  'bg-emerald-500/15 text-emerald-400 border-emerald-500/25',
  POST: 'bg-blue-500/15 text-blue-400 border-blue-500/25',
  PUT:  'bg-amber-500/15 text-amber-400 border-amber-500/25',
}

export default function OracleDataViewerPage() {
  const { pageState, setCurrentPage } = useApp()
  const [promoteOpen, setPromoteOpen] = useState(false)

  // Fetch state — fetching happens on THIS page
  const [fetchLoading, setFetchLoading] = useState(false)
  const [fetchProgress, setFetchProgress] = useState('')
  const [fetchedData, setFetchedData] = useState<OracleDataFetchResponse | null>(null)

  // Cast pageState
  const state = pageState as OracleDataViewerState | null

  // Fallback for missing state (e.g. direct nav or page refresh)
  if (!state?.endpoint) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4">
        <Radar className="w-12 h-12 text-muted-foreground/30" />
        <p className="text-sm text-muted-foreground">No endpoint selected. Navigate from Endpoint Discovery.</p>
        <Button variant="outline" size="sm" onClick={() => setCurrentPage('discovery')}>
          <ArrowLeft className="w-4 h-4 mr-1.5" /> Back to Endpoint Discovery
        </Button>
      </div>
    )
  }

  const { endpoint, effectiveEnv, knownTotal } = state
  const method = endpoint.rest_method ?? 'GET'

  async function handleFetchData(limit: number) {
    setFetchLoading(true)
    setFetchProgress(`Fetching up to ${limit.toLocaleString()} records from Oracle...`)
    try {
      const result = await oracleFusionApi.fetchData({
        endpoint_url: endpoint.rest_endpoint_url || endpoint.soap_service_url || '',
        endpoint_code: endpoint.endpoint_code,
        project_id: endpoint.project_id || undefined,
        oracle_environment: effectiveEnv || undefined,
        oracle_pod_url: endpoint._instanceUrl || undefined,
        limit,
        offset: 0,
      })
      if (result.error && (!result.items || result.items.length === 0)) {
        toast.error(`Fetch failed: ${result.error}`)
      } else if (result.error) {
        // Partial fetch — some records returned with an error
        toast.warning(`Partial fetch: ${result.items.length.toLocaleString()} records. ${result.error}`)
      } else {
        toast.success(`Fetched ${result.items.length.toLocaleString()} records (total: ${result.total_results?.toLocaleString() ?? '?'})`)
      }
      setFetchedData(result)
    } catch (err) {
      toast.error(`Fetch failed: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setFetchLoading(false)
      setFetchProgress('')
    }
  }

  // Derived values from fetched data
  const items = fetchedData?.items ?? []
  const columnNames = items.length > 0 ? Object.keys(items[0]).filter(k => k !== 'links') : []
  const hasFetchedData = fetchedData && !fetchedData.error && items.length > 0

  return (
    <div className="flex flex-col h-full gap-3">
      {/* Header */}
      <div className="flex items-center gap-3 flex-wrap">
        <Button variant="ghost" size="sm" className="h-8 gap-1.5 text-xs" onClick={() => setCurrentPage('discovery')}>
          <ArrowLeft className="w-3.5 h-3.5" /> Discovery
        </Button>
        <div className="h-5 w-px bg-border" />
        <Badge variant="outline" className={`text-[10px] font-mono px-2 py-0.5 ${METHOD_COLORS[method] ?? ''}`}>
          {method}
        </Badge>
        <span className="text-sm font-medium text-foreground truncate">{endpoint.endpoint_name}</span>
        <Badge variant="outline" className="text-[10px]">
          {endpoint.endpoint_code}
        </Badge>
        {effectiveEnv && (
          <Badge variant="secondary" className="text-[10px]">{effectiveEnv}</Badge>
        )}
        {hasFetchedData && (
          <div className="ml-auto flex items-center gap-2">
            <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-400 border-emerald-500/20">
              {items.length.toLocaleString()} / {fetchedData.total_results?.toLocaleString() ?? '?'} records
            </Badge>
            {fetchedData.has_more && (
              <Button
                variant="outline" size="sm"
                className="h-7 gap-1.5 text-xs text-blue-400 border-blue-500/30 hover:bg-blue-500/10"
                onClick={() => handleFetchData(fetchedData.total_results ?? items.length + 5000)}
                disabled={fetchLoading}
              >
                {fetchLoading ? (
                  <><Loader2 className="w-3 h-3 animate-spin" /> Fetching...</>
                ) : (
                  <><Download className="w-3 h-3" /> Fetch All</>
                )}
              </Button>
            )}
          </div>
        )}
      </div>

      {/* Fetch confirmation — shown before data is fetched */}
      {!fetchedData && !fetchLoading && (
        <div className="flex-1 flex items-center justify-center">
          <div className="rounded-xl border border-border bg-card p-8 max-w-md w-full space-y-5 shadow-lg">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-lg bg-blue-500/10">
                <Database className="w-6 h-6 text-blue-400" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-foreground">Fetch Data from Oracle</h2>
                <p className="text-[11px] text-muted-foreground mt-0.5">
                  {endpoint.endpoint_code} &middot; {effectiveEnv || 'No environment'}
                </p>
              </div>
            </div>

            <p className="text-xs text-muted-foreground">
              This endpoint has{' '}
              <span className="font-bold text-blue-400">
                {knownTotal != null ? Number(knownTotal).toLocaleString() : 'an unknown number of'}
              </span>{' '}
              total records in Oracle. How many would you like to fetch?
            </p>

            <div className="flex flex-col gap-2">
              <Button
                size="sm" variant="default" className="w-full gap-1.5 text-xs h-9"
                onClick={() => handleFetchData(100)}
              >
                <Download className="w-3.5 h-3.5" /> First 100 Records
              </Button>
              <Button
                size="sm" variant="outline" className="w-full gap-1.5 text-xs h-9"
                onClick={() => handleFetchData(500)}
              >
                <Download className="w-3.5 h-3.5" /> First 500 Records
              </Button>
              <Button
                size="sm" variant="outline" className="w-full gap-1.5 text-xs h-9"
                onClick={() => handleFetchData(knownTotal != null ? Number(knownTotal) : 50000)}
              >
                <Download className="w-3.5 h-3.5" /> All Records
                {knownTotal != null && (
                  <span className="text-muted-foreground">({Number(knownTotal).toLocaleString()})</span>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Loading state */}
      {fetchLoading && (
        <div className="flex-1 flex items-center justify-center">
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="w-8 h-8 text-primary animate-spin" />
            <p className="text-sm text-muted-foreground">{fetchProgress || 'Fetching data from Oracle...'}</p>
            <p className="text-[11px] text-muted-foreground/60">{endpoint.endpoint_code}</p>
            <p className="text-[10px] text-muted-foreground/40">This may take a moment for large datasets</p>
          </div>
        </div>
      )}

      {/* Error state */}
      {fetchedData?.error && (
        <div className="flex-1 flex items-center justify-center">
          <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-8 max-w-md w-full space-y-4">
            <div className="flex items-start gap-3">
              <XCircle className="w-5 h-5 text-red-400 mt-0.5 shrink-0" />
              <div>
                <h3 className="text-sm font-semibold text-red-400">Fetch Failed</h3>
                <p className="text-xs text-red-400/80 mt-1">{fetchedData.error}</p>
              </div>
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" className="text-xs h-8 gap-1.5" onClick={() => setFetchedData(null)}>
                Try Again
              </Button>
              <Button size="sm" variant="ghost" className="text-xs h-8" onClick={() => setCurrentPage('discovery')}>
                Back to Discovery
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Grid with toolbar — shown after successful fetch */}
      {hasFetchedData && (
        <>
          <div className="flex-1 min-h-0">
            <OracleDataGrid
              rows={items}
              columns={columnNames}
              totalRows={fetchedData.total_results ?? items.length}
              toolbarExtra={
                <Button
                  variant="default" size="sm"
                  className="h-8 gap-1.5 text-xs"
                  onClick={() => setPromoteOpen(true)}
                >
                  <Upload className="w-3.5 h-3.5" /> Promote to Reference Table
                </Button>
              }
            />
          </div>

          {/* Promote Dialog */}
          <PromoteDialog
            open={promoteOpen}
            onOpenChange={setPromoteOpen}
            endpoint={endpoint}
            items={items}
            columnNames={columnNames}
            effectiveEnv={effectiveEnv}
          />
        </>
      )}
    </div>
  )
}

// ─── Promote Dialog ───────────────────────────────────────────────────────

function PromoteDialog({
  open, onOpenChange, endpoint, items, columnNames, effectiveEnv,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  endpoint: OracleDataViewerState['endpoint']
  items: Record<string, unknown>[]
  columnNames: string[]
  effectiveEnv?: string
}) {
  const promoteMutation = usePromoteToReference()

  // Auto-generate table name
  const codeSnake = endpoint.endpoint_code.replace(/[^a-zA-Z0-9]+/g, '_').toLowerCase()
  const dateSuffix = new Date().toISOString().slice(0, 10).replace(/-/g, '')
  const defaultTableName = `ref_${codeSnake}_${dateSuffix}`

  const [tableName, setTableName] = useState(defaultTableName)
  const [displayName, setDisplayName] = useState(endpoint.endpoint_name)
  const [description, setDescription] = useState('')

  const handlePromote = () => {
    const req: PromoteToReferenceRequest = {
      endpoint_code: endpoint.endpoint_code,
      endpoint_url: endpoint.rest_endpoint_url ?? '',
      project_id: endpoint.project_id,
      oracle_environment: effectiveEnv,
      oracle_pod_url: endpoint._instanceUrl,
      table_name_override: tableName || undefined,
      display_name: displayName || undefined,
      description: description || undefined,
      items,
      column_names: columnNames,
    }

    promoteMutation.mutate(req, {
      onSuccess: (data) => {
        if (data.success) {
          toast.success(`Reference table created: ${data.table_name}`, {
            description: `${data.row_count} rows, ${data.column_count} columns`,
          })
          onOpenChange(false)
        } else {
          toast.error(data.error_message ?? 'Failed to create reference table')
        }
      },
      onError: (err) => {
        toast.error(`Promote failed: ${err instanceof Error ? err.message : 'Unknown error'}`)
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Database className="w-5 h-5 text-blue-400" />
            Promote to Reference Table
          </DialogTitle>
          <DialogDescription>
            Save {items.length.toLocaleString()} records as a permanent reference table in the Client Data database.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          <div className="space-y-1.5">
            <Label className="text-xs">Table Name</Label>
            <Input
              value={tableName}
              onChange={e => setTableName(e.target.value)}
              className="h-8 text-xs font-mono"
              placeholder="ref_table_name"
            />
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">Display Name</Label>
            <Input
              value={displayName}
              onChange={e => setDisplayName(e.target.value)}
              className="h-8 text-xs"
            />
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">Description (optional)</Label>
            <Textarea
              value={description}
              onChange={e => setDescription(e.target.value)}
              className="text-xs min-h-[60px]"
              placeholder="What is this reference data used for?"
            />
          </div>

          <div className="rounded-md bg-muted/30 border border-border p-3 space-y-1">
            <p className="text-xs text-muted-foreground">
              <span className="font-medium text-foreground">{items.length.toLocaleString()}</span> rows,{' '}
              <span className="font-medium text-foreground">{columnNames.length}</span> columns
            </p>
            <p className="text-[11px] text-muted-foreground">
              Source: {endpoint.endpoint_code} {effectiveEnv ? `(${effectiveEnv})` : ''}
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button
            size="sm"
            onClick={handlePromote}
            disabled={promoteMutation.isPending || !tableName}
            className="gap-1.5"
          >
            {promoteMutation.isPending ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Creating...</>
            ) : (
              <><Upload className="w-3.5 h-3.5" /> Create Reference Table</>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
