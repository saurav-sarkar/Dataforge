// ═══════════════════════════════════════════════════════════
// AISuggestionPanel — Right-side sheet for reviewing AI suggestions
// ═══════════════════════════════════════════════════════════

import { useState, useMemo, useCallback } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle,
} from '@/components/ui/sheet'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Sparkles } from 'lucide-react'
import {
  useAISuggestions,
  useAcceptSuggestion,
  useRejectSuggestion,
  useModifySuggestion,
  useBulkAcceptSuggestions,
} from '@/hooks/useAIMappingSuggestions'
import type { MappingAISuggestion, SuggestionModifyRequest } from '@/lib/ai-mapping-types'
import SuggestionRow from './SuggestionRow'
import ModifySuggestionDialog from './ModifySuggestionDialog'

type FilterTab = 'all' | 'pending' | 'accepted' | 'rejected'

interface AISuggestionPanelProps {
  mappingId: string
  sourceColumns: string[]
  open: boolean
  onOpenChange: (open: boolean) => void
}

const TABS: { value: FilterTab; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'pending', label: 'Pending' },
  { value: 'accepted', label: 'Accepted' },
  { value: 'rejected', label: 'Rejected' },
]

export default function AISuggestionPanel({
  mappingId,
  sourceColumns,
  open,
  onOpenChange,
}: AISuggestionPanelProps) {
  const [activeTab, setActiveTab] = useState<FilterTab>('all')
  const [modifyTarget, setModifyTarget] = useState<MappingAISuggestion | null>(null)

  // Fetch all suggestions (no server-side filter — filter in UI for simplicity)
  const { data: suggestionsData } = useAISuggestions(open ? mappingId : null)

  // Mutations
  const acceptMutation = useAcceptSuggestion(mappingId)
  const rejectMutation = useRejectSuggestion(mappingId)
  const modifyMutation = useModifySuggestion(mappingId)
  const bulkAcceptMutation = useBulkAcceptSuggestions(mappingId)

  const allSuggestions = suggestionsData?.suggestions ?? []

  // Filter by tab
  const filtered = useMemo(() => {
    if (activeTab === 'all') return allSuggestions
    return allSuggestions.filter(s => s.status === activeTab)
  }, [allSuggestions, activeTab])

  // Stats
  const pendingCount = allSuggestions.filter(s => s.status === 'pending').length
  const avgConfidence = allSuggestions.length
    ? allSuggestions.reduce((sum, s) => sum + s.confidence, 0) / allSuggestions.length
    : 0

  const handleAccept = useCallback((id: string) => {
    acceptMutation.mutate(id)
  }, [acceptMutation])

  const handleReject = useCallback((id: string, reason: string) => {
    rejectMutation.mutate({ suggestionId: id, reason })
  }, [rejectMutation])

  const handleModifySubmit = useCallback((suggestionId: string, modifications: SuggestionModifyRequest) => {
    modifyMutation.mutate({ suggestionId, modifications }, {
      onSuccess: () => setModifyTarget(null),
    })
  }, [modifyMutation])

  const handleBulkAccept = useCallback((minConfidence: number) => {
    bulkAcceptMutation.mutate({ min_confidence: minConfidence })
  }, [bulkAcceptMutation])

  return (
    <>
      <Sheet open={open} onOpenChange={onOpenChange}>
        <SheetContent side="right" className="sm:max-w-[600px] p-0 flex flex-col">
          <SheetHeader className="px-4 pt-4 pb-3 border-b border-border shrink-0">
            <SheetTitle className="flex items-center gap-2 text-sm">
              <Sparkles className="w-4 h-4 text-purple-400" />
              AI Suggestions
              <Badge variant="outline" className="text-[10px] ml-auto">
                {allSuggestions.length} total
              </Badge>
            </SheetTitle>

            {/* Stats row */}
            <div className="flex items-center gap-4 text-[11px] text-muted-foreground mt-2">
              <span>
                <strong className="text-foreground">{pendingCount}</strong> pending
              </span>
              <span>
                Avg confidence: <strong className="text-foreground">{(avgConfidence * 100).toFixed(0)}%</strong>
              </span>
            </div>

            {/* Filter tabs */}
            <div className="flex gap-1 mt-2">
              {TABS.map(tab => (
                <Button
                  key={tab.value}
                  variant={activeTab === tab.value ? 'secondary' : 'ghost'}
                  size="sm"
                  className="h-7 text-xs"
                  onClick={() => setActiveTab(tab.value)}
                >
                  {tab.label}
                  {tab.value === 'pending' && pendingCount > 0 && (
                    <Badge variant="destructive" className="text-[9px] px-1 h-4 ml-1">
                      {pendingCount}
                    </Badge>
                  )}
                </Button>
              ))}
            </div>
          </SheetHeader>

          {/* Bulk actions bar */}
          {activeTab === 'pending' && pendingCount > 0 && (
            <div className="flex items-center gap-2 px-4 py-2 border-b border-border bg-muted/20 shrink-0">
              <span className="text-[11px] text-muted-foreground">Bulk accept:</span>
              <Button
                variant="outline"
                size="sm"
                className="h-6 text-[10px] gap-1"
                disabled={bulkAcceptMutation.isPending}
                onClick={() => handleBulkAccept(0.9)}
              >
                &ge; 90%
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="h-6 text-[10px] gap-1"
                disabled={bulkAcceptMutation.isPending}
                onClick={() => handleBulkAccept(0.7)}
              >
                &ge; 70%
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="h-6 text-[10px] gap-1"
                disabled={bulkAcceptMutation.isPending}
                onClick={() => handleBulkAccept(0.5)}
              >
                &ge; 50%
              </Button>
            </div>
          )}

          {/* Suggestion list */}
          <ScrollArea className="flex-1">
            {filtered.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-sm text-muted-foreground">
                <Sparkles className="w-8 h-8 mb-3 text-muted-foreground/30" />
                {activeTab === 'all'
                  ? 'No AI suggestions yet. Generate them from the toolbar.'
                  : `No ${activeTab} suggestions.`}
              </div>
            ) : (
              filtered.map(s => (
                <SuggestionRow
                  key={s.id}
                  suggestion={s}
                  onAccept={handleAccept}
                  onReject={handleReject}
                  onModify={setModifyTarget}
                  isAccepting={acceptMutation.isPending}
                  isRejecting={rejectMutation.isPending}
                />
              ))
            )}
          </ScrollArea>
        </SheetContent>
      </Sheet>

      {/* Modify dialog */}
      {modifyTarget && (
        <ModifySuggestionDialog
          suggestion={modifyTarget}
          sourceColumns={sourceColumns}
          onModify={handleModifySubmit}
          onClose={() => setModifyTarget(null)}
          isPending={modifyMutation.isPending}
        />
      )}
    </>
  )
}
