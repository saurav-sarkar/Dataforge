// AISuggestionsTab — AI suggestion list for the selected mapping
import { useState } from 'react'
import {
  useAISuggestions, useMappingQualityScore, useGenerateSuggestions,
  useAcceptSuggestion, useRejectSuggestion, useBulkAcceptSuggestions,
  useBulkSuggestAll, useBulkSuggestStatus,
} from '@/hooks/useAIMappingSuggestions'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Sparkles, Check, X, Wand2, Loader2 } from 'lucide-react'

interface AISuggestionsTabProps {
  mappingId: string | null
}

type StatusFilter = 'all' | 'pending' | 'accepted' | 'rejected'

const STATUS_COLORS: Record<string, string> = {
  pending:  'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300',
  accepted: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300',
  modified: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300',
}

function confidenceColor(c: number): string {
  if (c >= 80) return 'bg-emerald-500'
  if (c >= 60) return 'bg-amber-500'
  return 'bg-red-500'
}

export default function AISuggestionsTab({ mappingId }: AISuggestionsTabProps) {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const [bulkThreshold, setBulkThreshold] = useState(80)
  const [bulkTaskId, setBulkTaskId] = useState<string | null>(null)

  // Queries
  const filters = statusFilter !== 'all' ? { status: statusFilter } : undefined
  const { data: suggestionsData, isLoading } = useAISuggestions(mappingId, filters)
  const { data: quality } = useMappingQualityScore(mappingId)

  // Mutations (hooks must be called unconditionally)
  const generateMut = useGenerateSuggestions(mappingId ?? '')
  const acceptMut = useAcceptSuggestion(mappingId ?? '')
  const rejectMut = useRejectSuggestion(mappingId ?? '')
  const bulkAcceptMut = useBulkAcceptSuggestions(mappingId ?? '')
  const suggestAllMut = useBulkSuggestAll(mappingId ?? '')

  // Bulk suggest polling
  const { data: bulkStatus } = useBulkSuggestStatus(
    mappingId,
    bulkTaskId,
    !!bulkTaskId,
  )

  const isBulkRunning = bulkTaskId != null
    && bulkStatus?.state !== 'SUCCESS'
    && bulkStatus?.state !== 'FAILURE'

  // Clear task ID when complete
  if (bulkTaskId && bulkStatus?.state === 'SUCCESS') {
    setBulkTaskId(null)
  }

  if (!mappingId) {
    return (
      <div className="flex flex-col items-center justify-center h-32 text-muted-foreground text-sm">
        <Sparkles className="h-8 w-8 mb-2 opacity-40" />
        Select a mapping to view AI suggestions
      </div>
    )
  }

  const suggestions = suggestionsData?.suggestions ?? []

  return (
    <div className="flex flex-col gap-3 h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 flex-wrap">
        <Button
          size="sm"
          variant="outline"
          disabled={generateMut.isPending}
          onClick={() => generateMut.mutate(undefined)}
        >
          {generateMut.isPending
            ? <Loader2 className="h-3.5 w-3.5 mr-1.5 animate-spin" />
            : <Sparkles className="h-3.5 w-3.5 mr-1.5" />}
          Generate AI Suggestions
        </Button>

        <Button
          size="sm"
          variant="outline"
          disabled={suggestAllMut.isPending || isBulkRunning}
          onClick={() => {
            suggestAllMut.mutate(undefined, {
              onSuccess: (data) => setBulkTaskId(data.task_id),
            })
          }}
        >
          {(suggestAllMut.isPending || isBulkRunning)
            ? <Loader2 className="h-3.5 w-3.5 mr-1.5 animate-spin" />
            : <Wand2 className="h-3.5 w-3.5 mr-1.5" />}
          Suggest All
        </Button>

        <div className="h-5 w-px bg-border mx-1" />

        <div className="flex items-center gap-1.5 text-xs">
          <span className="text-muted-foreground">Bulk accept above:</span>
          <input
            type="number"
            min={0}
            max={100}
            value={bulkThreshold}
            onChange={(e) => setBulkThreshold(Number(e.target.value))}
            className="w-14 h-7 px-1.5 text-xs border rounded bg-background"
          />
          <span className="text-muted-foreground">%</span>
          <Button
            size="sm"
            variant="default"
            className="h-7 text-xs"
            disabled={bulkAcceptMut.isPending}
            onClick={() => bulkAcceptMut.mutate({ min_confidence: bulkThreshold })}
          >
            {bulkAcceptMut.isPending
              ? <Loader2 className="h-3 w-3 mr-1 animate-spin" />
              : <Check className="h-3 w-3 mr-1" />}
            Bulk Accept
          </Button>
        </div>

        {quality && (
          <div className="ml-auto flex items-center gap-2 text-xs">
            <span className="text-muted-foreground">Quality:</span>
            <Badge variant="outline" className="font-mono">
              {Number(quality.overall_score).toFixed(0)}% ({quality.grade})
            </Badge>
          </div>
        )}
      </div>

      {/* Bulk progress */}
      {isBulkRunning && bulkStatus && (
        <div className="flex items-center gap-3 px-2">
          <Progress value={bulkStatus.percent} className="flex-1 h-2" />
          <span className="text-xs text-muted-foreground whitespace-nowrap">
            {bulkStatus.current}/{bulkStatus.total} fields
          </span>
        </div>
      )}

      {/* Filter pills */}
      <div className="flex items-center gap-1.5">
        {(['all', 'pending', 'accepted', 'rejected'] as StatusFilter[]).map((s) => (
          <button
            key={s}
            onClick={() => setStatusFilter(s)}
            className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
              statusFilter === s
                ? 'bg-primary text-primary-foreground'
                : 'bg-muted text-muted-foreground hover:bg-muted/80'
            }`}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
          </button>
        ))}
        <span className="ml-2 text-xs text-muted-foreground">
          {suggestionsData?.total ?? 0} suggestion{(suggestionsData?.total ?? 0) !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Suggestion list */}
      {isLoading ? (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
        </div>
      ) : suggestions.length === 0 ? (
        <div className="text-center text-sm text-muted-foreground py-8">
          No suggestions found. Click "Generate AI Suggestions" to get started.
        </div>
      ) : (
        <ScrollArea className="flex-1 -mx-1">
          <div className="flex flex-col gap-2 px-1">
            {suggestions.map((s) => (
              <div
                key={s.id}
                className="flex items-start gap-3 p-3 rounded-lg border bg-card hover:bg-accent/30 transition-colors"
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium truncate">{s.target_field_name}</span>
                    <Badge className={`text-[10px] px-1.5 py-0 ${STATUS_COLORS[s.status] ?? ''}`}>{s.status}</Badge>
                    {s.suggestion_source === 'ai' && <Sparkles className="h-3 w-3 text-purple-500 shrink-0" />}
                  </div>
                  <div className="text-xs text-muted-foreground mb-1.5">
                    <span className="font-medium text-foreground/80">{s.suggested_source_field ?? 'No source'}</span>
                    {s.mapping_type !== 'direct' && <span className="ml-1.5 italic">({s.mapping_type})</span>}
                  </div>
                  <p className="text-xs text-muted-foreground line-clamp-2">{s.reasoning}</p>
                </div>
                <div className="flex flex-col items-center gap-1 shrink-0 w-16">
                  <span className="text-xs font-mono font-medium">{Number(s.confidence).toFixed(0)}%</span>
                  <div className="w-full h-1.5 rounded-full bg-muted overflow-hidden">
                    <div className={`h-full rounded-full transition-all ${confidenceColor(Number(s.confidence))}`} style={{ width: `${Number(s.confidence)}%` }} />
                  </div>
                </div>
                {s.status === 'pending' && (
                  <div className="flex items-center gap-1 shrink-0">
                    <Button size="icon" variant="ghost" className="h-7 w-7 text-green-600 hover:text-green-700 hover:bg-green-50" disabled={acceptMut.isPending} onClick={() => acceptMut.mutate(s.id)} title="Accept suggestion">
                      <Check className="h-3.5 w-3.5" />
                    </Button>
                    <Button size="icon" variant="ghost" className="h-7 w-7 text-red-600 hover:text-red-700 hover:bg-red-50" disabled={rejectMut.isPending} onClick={() => rejectMut.mutate({ suggestionId: s.id, reason: 'Rejected by user' })} title="Reject suggestion">
                      <X className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </ScrollArea>
      )}
    </div>
  )
}
