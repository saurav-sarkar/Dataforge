// ===============================================================
// DataPreviewTab -- Run preview and display source vs transformed data
// ===============================================================

import { useState } from 'react'
import { usePreviewMapping } from '@/hooks/useMappingExecution'
import OracleDataGrid from '@/components/OracleDataGrid'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Eye, Play } from 'lucide-react'

interface DataPreviewTabProps {
  mappingId: string | null
}

export default function DataPreviewTab({ mappingId }: DataPreviewTabProps) {
  const [activeView, setActiveView] = useState<'source' | 'transformed'>('transformed')
  const preview = usePreviewMapping()

  const handleRunPreview = () => {
    if (!mappingId) return
    preview.mutate({
      mapping_id: mappingId,
      sample_size: 50,
      include_lookup_results: true,
    })
  }

  if (!mappingId) {
    return (
      <div className="flex items-center justify-center h-full text-muted-foreground text-sm">
        Select a mapping to preview transformations.
      </div>
    )
  }

  const data = preview.data
  const hasResults = data && data.results.length > 0

  // Build grid rows from preview results
  const sourceRows = data?.results.map(r => ({
    _row: r.source_row_number,
    ...r.source_data,
  })) ?? []

  const transformedRows = data?.results.map(r => ({
    _row: r.source_row_number,
    _valid: r.validation_passed,
    ...r.transformed_data,
  })) ?? []

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 px-3 py-2 border-b shrink-0">
        <Button
          size="sm"
          className="h-7 text-xs gap-1.5"
          onClick={handleRunPreview}
          disabled={preview.isPending}
        >
          {preview.isPending ? (
            <>
              <span className="h-3 w-3 border-2 border-current border-t-transparent rounded-full animate-spin" />
              Running...
            </>
          ) : (
            <>
              <Play className="h-3 w-3" />
              Run Preview
            </>
          )}
        </Button>

        {hasResults && (
          <>
            <div className="h-4 w-px bg-border" />

            {/* View toggle */}
            <div className="flex items-center gap-1 rounded-md border p-0.5">
              <button
                className={`px-2 py-0.5 text-xs rounded-sm transition-colors ${
                  activeView === 'source'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
                onClick={() => setActiveView('source')}
              >
                Source
              </button>
              <button
                className={`px-2 py-0.5 text-xs rounded-sm transition-colors ${
                  activeView === 'transformed'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground'
                }`}
                onClick={() => setActiveView('transformed')}
              >
                Transformed
              </button>
            </div>

            <div className="h-4 w-px bg-border" />

            {/* Stats */}
            <Badge variant="secondary" className="text-[10px] gap-1">
              <Eye className="h-3 w-3" />
              {data.sample_count} rows
            </Badge>
            <Badge variant="outline" className="text-[10px] text-emerald-600">
              {data.successful_transforms} passed
            </Badge>
            {data.failed_transforms > 0 && (
              <Badge variant="destructive" className="text-[10px]">
                {data.failed_transforms} failed
              </Badge>
            )}

            {data.unmapped_required_targets.length > 0 && (
              <Badge variant="outline" className="text-[10px] text-amber-600">
                {data.unmapped_required_targets.length} unmapped required
              </Badge>
            )}
          </>
        )}
      </div>

      {/* Grid area */}
      <div className="flex-1 min-h-0">
        {preview.isError && (
          <div className="flex items-center justify-center h-full text-sm text-destructive p-4">
            Preview failed: {preview.error?.message ?? 'Unknown error'}
          </div>
        )}

        {!hasResults && !preview.isPending && !preview.isError && (
          <div className="flex flex-col items-center justify-center h-full text-muted-foreground text-sm gap-2">
            <Eye className="h-8 w-8 opacity-30" />
            <span>Click "Run Preview" to see transformation results.</span>
          </div>
        )}

        {hasResults && (
          <OracleDataGrid
            rows={activeView === 'source' ? sourceRows : transformedRows}
            totalRows={activeView === 'source' ? sourceRows.length : transformedRows.length}
            showRowNumbers
            defaultPageSize={50}
          />
        )}
      </div>
    </div>
  )
}
