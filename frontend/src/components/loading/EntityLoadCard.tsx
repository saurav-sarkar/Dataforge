/**
 * EntityLoadCard — Week 25
 * Card per entity in the load orchestration sequence.
 */
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Lock, Unlock, CheckCircle2, XCircle, Play,
  ArrowRight, Loader2,
} from 'lucide-react'
import type { LoadSequenceEntity } from '@/lib/load-orchestration-types'

interface EntityLoadCardProps {
  entity: LoadSequenceEntity
  isExecuting?: boolean
  onExecute?: () => void
}

const SIGN_OFF_BADGE: Record<string, { label: string; color: string }> = {
  APPROVED: { label: 'Approved', color: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' },
  PENDING: { label: 'Pending', color: 'bg-amber-500/10 text-amber-400 border-amber-500/20' },
  REJECTED: { label: 'Rejected', color: 'bg-red-500/10 text-red-400 border-red-500/20' },
  NOT_STARTED: { label: 'Not Started', color: 'bg-slate-500/10 text-slate-400 border-slate-500/20' },
}

export default function EntityLoadCard({ entity, isExecuting, onExecute }: EntityLoadCardProps) {
  const prerequisitesMet = entity.mapping_approved && entity.sign_off_status === 'APPROVED'
  const signOffCfg = SIGN_OFF_BADGE[entity.sign_off_status ?? 'NOT_STARTED'] ?? SIGN_OFF_BADGE.NOT_STARTED

  return (
    <Card className="border-border/60">
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          {/* Sequence number */}
          <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center text-sm font-bold flex-shrink-0">
            {entity.load_sequence}
          </div>

          {/* Entity info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-sm font-medium truncate">{entity.entity_name}</span>
              <span className="text-xs text-muted-foreground">{entity.endpoint_name}</span>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              {/* Mapping approval */}
              <div className="flex items-center gap-1 text-[11px]">
                {entity.mapping_approved ? (
                  <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                ) : (
                  <XCircle className="w-3 h-3 text-red-400" />
                )}
                <span className="text-muted-foreground">Mapping</span>
              </div>

              {/* Sign-off status */}
              <Badge variant="outline" className={`text-[9px] ${signOffCfg.color}`}>
                {signOffCfg.label}
              </Badge>

              {/* Load table */}
              {entity.load_table_name && (
                <span className="text-[11px] text-muted-foreground font-mono">
                  {entity.load_table_name}
                </span>
              )}

              {/* Record counts */}
              {entity.total_records > 0 && (
                <span className="text-[11px] text-muted-foreground">
                  {entity.pending_records}/{entity.total_records} pending
                </span>
              )}
            </div>

            {/* Dependency */}
            {entity.depends_on_endpoint_id && (
              <div className="flex items-center gap-1 mt-1 text-[10px] text-muted-foreground">
                <ArrowRight className="w-3 h-3" />
                Depends on: {entity.dependency_type ?? 'parent entity'}
              </div>
            )}
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2 flex-shrink-0">
            {prerequisitesMet ? (
              <Unlock className="w-4 h-4 text-emerald-400" />
            ) : (
              <Lock className="w-4 h-4 text-muted-foreground" />
            )}
            <Button
              size="sm"
              className="h-7 text-xs gap-1"
              disabled={!prerequisitesMet || isExecuting}
              onClick={onExecute}
              title={!prerequisitesMet ? 'Prerequisites not met' : 'Execute load'}
            >
              {isExecuting ? (
                <Loader2 className="w-3 h-3 animate-spin" />
              ) : (
                <Play className="w-3 h-3" />
              )}
              Load
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
