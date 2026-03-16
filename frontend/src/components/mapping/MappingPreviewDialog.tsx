/**
 * MappingPreviewDialog — Week 25
 * Shows preview of mapping execution (sample transformed records).
 * Source → Transformed side-by-side table with color coding.
 */
import { useState } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Loader2, Eye, CheckCircle2, XCircle, AlertTriangle } from 'lucide-react'
import { usePreviewMapping } from '@/hooks/useMappingExecution'
import type { PreviewMappingResponse, PreviewTransformResult } from '@/lib/mapping-execution-types'

interface MappingPreviewDialogProps {
  mappingId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

export default function MappingPreviewDialog({
  mappingId,
  open,
  onOpenChange,
}: MappingPreviewDialogProps) {
  const previewMutation = usePreviewMapping()
  const [preview, setPreview] = useState<PreviewMappingResponse | null>(null)

  const handlePreview = () => {
    previewMutation.mutate(
      { mapping_id: mappingId, sample_size: 10 },
      { onSuccess: (data) => setPreview(data) },
    )
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[900px] max-h-[80vh]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Eye className="w-4 h-4" />
            Mapping Preview
          </DialogTitle>
        </DialogHeader>

        {!preview && !previewMutation.isPending && (
          <div className="text-center py-8">
            <p className="text-sm text-muted-foreground mb-4">
              Preview will transform sample records to show how your mapping configuration works.
            </p>
            <Button onClick={handlePreview} className="gap-1.5">
              <Eye className="w-3.5 h-3.5" /> Run Preview
            </Button>
          </div>
        )}

        {previewMutation.isPending && (
          <div className="flex items-center justify-center py-12 gap-2 text-sm text-muted-foreground">
            <Loader2 className="w-4 h-4 animate-spin" /> Transforming sample records...
          </div>
        )}

        {previewMutation.isError && (
          <div className="text-center py-8 text-sm text-red-400">
            {previewMutation.error?.message || 'Preview failed'}
          </div>
        )}

        {preview && (
          <div className="space-y-4">
            {/* Summary bar */}
            <div className="flex items-center gap-4 text-xs">
              <span className="text-muted-foreground">
                {preview.source_table_name} → {preview.load_table_name}
              </span>
              <Badge variant="outline" className="bg-emerald-500/10 text-emerald-400">
                {preview.successful_transforms} passed
              </Badge>
              {preview.failed_transforms > 0 && (
                <Badge variant="outline" className="bg-red-500/10 text-red-400">
                  {preview.failed_transforms} failed
                </Badge>
              )}
              {preview.warnings?.length ? (
                <Badge variant="outline" className="bg-amber-500/10 text-amber-400">
                  {preview.warnings.length} warnings
                </Badge>
              ) : null}
            </div>

            {/* Coverage */}
            {preview.unmapped_required_targets.length > 0 && (
              <div className="text-xs text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="w-3 h-3" />
                Unmapped required fields: {preview.unmapped_required_targets.join(', ')}
              </div>
            )}

            {/* Results table */}
            <ScrollArea className="h-[400px]">
              <div className="space-y-3">
                {preview.results.map((r, i) => (
                  <PreviewRow key={i} result={r} index={i} />
                ))}
              </div>
            </ScrollArea>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

function PreviewRow({ result, index }: { result: PreviewTransformResult; index: number }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="border border-border/60 rounded-lg overflow-hidden">
      <div
        className="flex items-center gap-2 px-3 py-2 bg-muted/30 cursor-pointer hover:bg-muted/50"
        onClick={() => setExpanded(!expanded)}
      >
        {result.validation_passed ? (
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
        ) : (
          <XCircle className="w-3.5 h-3.5 text-red-400" />
        )}
        <span className="text-xs font-medium">Row {result.source_row_number ?? index + 1}</span>
        {result.transform_duration_ms != null && (
          <span className="text-[10px] text-muted-foreground ml-auto">
            {result.transform_duration_ms.toFixed(0)}ms
          </span>
        )}
      </div>

      {expanded && (
        <div className="grid grid-cols-2 gap-0 divide-x divide-border">
          <div className="p-3">
            <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">Source</p>
            <div className="space-y-1">
              {Object.entries(result.source_data).map(([k, v]) => (
                <div key={k} className="flex items-start gap-2 text-[11px]">
                  <span className="font-mono text-muted-foreground w-32 truncate flex-shrink-0">{k}</span>
                  <span className="text-foreground break-all">{String(v ?? '—')}</span>
                </div>
              ))}
            </div>
          </div>
          <div className="p-3">
            <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">Transformed</p>
            <div className="space-y-1">
              {Object.entries(result.transformed_data).map(([k, v]) => (
                <div key={k} className="flex items-start gap-2 text-[11px]">
                  <span className="font-mono text-muted-foreground w-32 truncate flex-shrink-0">{k}</span>
                  <span className="text-emerald-400 break-all">{String(v ?? '—')}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
