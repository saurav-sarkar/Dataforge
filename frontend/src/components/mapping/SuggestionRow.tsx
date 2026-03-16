// ═══════════════════════════════════════════════════════════
// SuggestionRow — Single AI mapping suggestion with accept/reject/modify controls
// ═══════════════════════════════════════════════════════════

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Progress } from '@/components/ui/progress'
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  CheckCircle2, XCircle, Pencil, ArrowRight,
  ChevronDown, ChevronUp, Loader2,
} from 'lucide-react'
import { getConfidenceColor, SUGGESTION_SOURCE_COLORS } from '@/lib/mapping-constants'
import type { MappingAISuggestion } from '@/lib/ai-mapping-types'

interface SuggestionRowProps {
  suggestion: MappingAISuggestion
  onAccept: (id: string) => void
  onReject: (id: string, reason: string) => void
  onModify: (suggestion: MappingAISuggestion) => void
  isAccepting?: boolean
  isRejecting?: boolean
}

export default function SuggestionRow({
  suggestion: s,
  onAccept,
  onReject,
  onModify,
  isAccepting,
  isRejecting,
}: SuggestionRowProps) {
  const [showRejectInput, setShowRejectInput] = useState(false)
  const [rejectReason, setRejectReason] = useState('')
  const [expanded, setExpanded] = useState(false)

  const isPending = s.status === 'pending'
  const confPct = Math.round(s.confidence * 100)
  const confColor = getConfidenceColor(s.confidence)
  const sourceColor = SUGGESTION_SOURCE_COLORS[s.suggestion_source] ?? ''
  const hasExtra = !!(s.transformation_rule || s.lookup_config)

  return (
    <div className="border-b border-border/50 last:border-0">
      <div className="flex items-center gap-3 px-4 py-2.5 hover:bg-muted/20 transition-colors">
        {/* Target field */}
        <div className="w-48 shrink-0">
          <span className="text-xs font-mono font-medium text-foreground">{s.target_field_name}</span>
          {s.is_required && (
            <span className="text-[10px] text-red-400 ml-1">*REQ</span>
          )}
          {s.target_field_type && (
            <span className="text-[10px] text-muted-foreground ml-1.5">{s.target_field_type}</span>
          )}
        </div>

        {/* Arrow */}
        <ArrowRight className="w-3.5 h-3.5 text-muted-foreground/50 shrink-0" />

        {/* Source field */}
        <div className={`w-44 shrink-0 text-xs font-mono ${confColor}`}>
          {s.suggested_source_field ?? s.constant_value ?? '—'}
        </div>

        {/* Mapping type + source badge */}
        <div className="flex items-center gap-1.5 w-36 shrink-0">
          <Badge variant="outline" className="text-[10px] h-5">
            {s.mapping_type}
          </Badge>
          <Badge variant="outline" className={`text-[9px] h-4 ${sourceColor}`}>
            {s.suggestion_source === 'ai' ? 'AI' : 'Thesaurus'}
          </Badge>
        </div>

        {/* Confidence bar */}
        <div className="flex items-center gap-1.5 w-24 shrink-0">
          <Progress value={confPct} className="h-1.5 flex-1" />
          <span className={`text-[10px] font-mono ${confColor}`}>{confPct}%</span>
        </div>

        {/* Reasoning tooltip */}
        <TooltipProvider delayDuration={200}>
          <Tooltip>
            <TooltipTrigger asChild>
              <span className="text-[11px] text-muted-foreground truncate flex-1 cursor-help">
                {s.reasoning.length > 50 ? s.reasoning.slice(0, 50) + '...' : s.reasoning}
              </span>
            </TooltipTrigger>
            <TooltipContent side="top" className="max-w-xs">
              <p className="text-xs">{s.reasoning}</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>

        {/* Expand toggle for extra data */}
        {hasExtra && (
          <Button
            variant="ghost"
            size="sm"
            className="h-6 w-6 p-0 shrink-0"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </Button>
        )}

        {/* Actions or status badge */}
        {isPending ? (
          <div className="flex items-center gap-1 shrink-0">
            <Button
              variant="ghost"
              size="sm"
              className="h-7 w-7 p-0 text-emerald-400 hover:text-emerald-300 hover:bg-emerald-500/10"
              onClick={() => onAccept(s.id)}
              disabled={isAccepting}
              title="Accept"
            >
              {isAccepting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="h-7 w-7 p-0 text-red-400 hover:text-red-300 hover:bg-red-500/10"
              onClick={() => setShowRejectInput(!showRejectInput)}
              disabled={isRejecting}
              title="Reject"
            >
              {isRejecting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <XCircle className="w-3.5 h-3.5" />}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="h-7 w-7 p-0 text-amber-400 hover:text-amber-300 hover:bg-amber-500/10"
              onClick={() => onModify(s)}
              title="Modify"
            >
              <Pencil className="w-3.5 h-3.5" />
            </Button>
          </div>
        ) : (
          <Badge
            variant="outline"
            className={`text-[10px] shrink-0 ${
              s.status === 'accepted' ? 'text-emerald-400 border-emerald-500/30' :
              s.status === 'rejected' ? 'text-red-400 border-red-500/30' :
              s.status === 'modified' ? 'text-amber-400 border-amber-500/30' :
              ''
            }`}
          >
            {s.status}
          </Badge>
        )}
      </div>

      {/* Inline reject reason input */}
      {showRejectInput && isPending && (
        <div className="flex items-center gap-2 px-4 pb-2.5">
          <Input
            className="h-7 text-xs flex-1"
            placeholder="Reason for rejection..."
            value={rejectReason}
            onChange={e => setRejectReason(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && rejectReason.trim()) {
                onReject(s.id, rejectReason.trim())
                setShowRejectInput(false)
                setRejectReason('')
              }
            }}
            autoFocus
          />
          <Button
            size="sm"
            variant="destructive"
            className="h-7 text-xs"
            disabled={!rejectReason.trim() || isRejecting}
            onClick={() => {
              onReject(s.id, rejectReason.trim())
              setShowRejectInput(false)
              setRejectReason('')
            }}
          >
            Reject
          </Button>
          <Button
            size="sm"
            variant="ghost"
            className="h-7 text-xs"
            onClick={() => { setShowRejectInput(false); setRejectReason('') }}
          >
            Cancel
          </Button>
        </div>
      )}

      {/* Expanded transform/lookup preview */}
      {expanded && hasExtra && (
        <div className="px-4 pb-3 space-y-2">
          {s.transformation_rule && (
            <div>
              <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">Transform Rule</span>
              <pre className="mt-1 text-[11px] font-mono bg-muted/30 rounded p-2 overflow-x-auto whitespace-pre-wrap">
                {JSON.stringify(s.transformation_rule, null, 2)}
              </pre>
            </div>
          )}
          {s.lookup_config && (
            <div>
              <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">Lookup Config</span>
              <pre className="mt-1 text-[11px] font-mono bg-muted/30 rounded p-2 overflow-x-auto whitespace-pre-wrap">
                {JSON.stringify(s.lookup_config, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
