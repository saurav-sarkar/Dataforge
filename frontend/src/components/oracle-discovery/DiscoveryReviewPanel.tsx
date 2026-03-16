import { useState } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { CheckCircle2, XCircle, Clock, AlertTriangle, X } from 'lucide-react'
import type { DiscoveryResult, ReviewResultRequest } from '../../lib/oracle-discovery-api'

interface Props {
  result: DiscoveryResult | null
  onClose: () => void
  onSubmitReview: (resultId: string, data: ReviewResultRequest) => void
  onBulkReview: (status: string, notes: string) => void
  bulkCount: number
  isSubmitting: boolean
}

export default function DiscoveryReviewPanel({
  result, onClose, onSubmitReview, onBulkReview, bulkCount, isSubmitting,
}: Props) {
  const [reviewStatus, setReviewStatus] = useState('approved')
  const [reviewNotes, setReviewNotes] = useState('')
  const [overrideEntityCode, setOverrideEntityCode] = useState('')
  const [overrideEntityName, setOverrideEntityName] = useState('')
  const [overrideModuleCode, setOverrideModuleCode] = useState('')

  const isBulk = !result && bulkCount > 0

  function handleSubmit() {
    if (isBulk) {
      onBulkReview(reviewStatus, reviewNotes)
    } else if (result) {
      const data: ReviewResultRequest = {
        review_status: reviewStatus,
        review_notes: reviewNotes || undefined,
        override_entity_code: overrideEntityCode || undefined,
        override_entity_name: overrideEntityName || undefined,
        override_module_code: overrideModuleCode || undefined,
      }
      onSubmitReview(result.id, data)
    }
    setReviewNotes('')
    setOverrideEntityCode('')
    setOverrideEntityName('')
    setOverrideModuleCode('')
  }

  return (
    <Card className="bg-card border-border">
      <CardContent className="p-4 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-foreground">
            {isBulk ? `Bulk Review (${bulkCount} items)` : 'Review Resource'}
          </h3>
          <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={onClose}>
            <X className="w-4 h-4" />
          </Button>
        </div>

        {/* Single-result detail */}
        {result && (
          <div className="space-y-2 border-b border-border pb-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-medium text-foreground">{result.resource_name}</span>
              <Badge variant="outline" className="text-[10px]">{result.protocol}</Badge>
              <Badge variant="outline" className="text-[10px]">{result.action}</Badge>
            </div>
            {result.resource_url && (
              <p className="text-[11px] text-muted-foreground break-all">{result.resource_url}</p>
            )}
            <div className="grid grid-cols-3 gap-2 text-[11px]">
              <div>
                <span className="text-muted-foreground">Entity: </span>
                <span className="font-mono text-foreground">{result.suggested_entity_code || '—'}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Module: </span>
                <span className="text-foreground">{result.suggested_module_code || '—'}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Confidence: </span>
                <span className="text-foreground">
                  {result.classification_confidence != null
                    ? `${Math.round(result.classification_confidence * 100)}%`
                    : '—'}
                </span>
              </div>
            </div>
            {result.diff_summary && (
              <div className="bg-muted/30 rounded p-2">
                <p className="text-[11px] text-muted-foreground">{result.diff_summary}</p>
              </div>
            )}
            {result.is_breaking_change && (
              <div className="flex items-center gap-1 text-[11px] text-red-400">
                <AlertTriangle className="w-3 h-3" /> Breaking change detected
              </div>
            )}
          </div>
        )}

        {/* Review form */}
        <div className="space-y-3">
          <div>
            <label className="text-[11px] text-muted-foreground font-medium">Decision</label>
            <Select value={reviewStatus} onValueChange={setReviewStatus}>
              <SelectTrigger className="h-8 text-xs mt-1">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="approved">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3 h-3 text-emerald-400" /> Approve
                  </span>
                </SelectItem>
                <SelectItem value="rejected">
                  <span className="flex items-center gap-1.5">
                    <XCircle className="w-3 h-3 text-red-400" /> Reject
                  </span>
                </SelectItem>
                <SelectItem value="deferred">
                  <span className="flex items-center gap-1.5">
                    <Clock className="w-3 h-3 text-amber-400" /> Defer
                  </span>
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Override fields (single mode only) */}
          {result && (
            <div className="space-y-2">
              <label className="text-[11px] text-muted-foreground font-medium">Override Classification (optional)</label>
              <div className="grid grid-cols-3 gap-2">
                <Input placeholder="Entity code" value={overrideEntityCode}
                  onChange={e => setOverrideEntityCode(e.target.value)}
                  className="h-8 text-xs" />
                <Input placeholder="Entity name" value={overrideEntityName}
                  onChange={e => setOverrideEntityName(e.target.value)}
                  className="h-8 text-xs" />
                <Input placeholder="Module code" value={overrideModuleCode}
                  onChange={e => setOverrideModuleCode(e.target.value)}
                  className="h-8 text-xs" />
              </div>
            </div>
          )}

          <div>
            <label className="text-[11px] text-muted-foreground font-medium">Notes</label>
            <Textarea placeholder="Review notes..." value={reviewNotes}
              onChange={e => setReviewNotes(e.target.value)}
              className="text-xs mt-1 min-h-[60px]" />
          </div>

          <Button className="w-full text-xs h-8" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? 'Submitting...' : isBulk ? `Apply to ${bulkCount} Items` : 'Submit Review'}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
