import { useState } from 'react'
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { ThumbsUp, ThumbsDown, MessageSquare, Clock, Sparkles, AlertTriangle, CheckCircle2, Copy } from 'lucide-react'
import { toast } from 'sonner'
import { useAIQueryHistory, useSubmitAIFeedback } from '@/hooks/useDFMiner'
import type { AIQueryHistoryItem } from '@/lib/dfminer-types'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  connectionId?: string
  onSelectSQL?: (sql: string) => void
}

export function AIQueryHistoryPanel({ open, onOpenChange, connectionId, onSelectSQL }: Props) {
  const { data, isLoading } = useAIQueryHistory({ connection_id: connectionId, limit: 50 })
  const feedbackMut = useSubmitAIFeedback()
  const [correctionOpen, setCorrectionOpen] = useState(false)
  const [correctionQueryId, setCorrectionQueryId] = useState('')
  const [correctedSql, setCorrectedSql] = useState('')
  const [comment, setComment] = useState('')

  const handleFeedback = (queryId: string, rating: number) => {
    if (rating < 0) {
      setCorrectionQueryId(queryId)
      setCorrectionOpen(true)
      return
    }
    feedbackMut.mutate(
      { ai_query_id: queryId, rating },
      { onSuccess: () => toast.success(rating > 0 ? 'Marked as good' : 'Feedback submitted') },
    )
  }

  const submitCorrection = () => {
    feedbackMut.mutate(
      {
        ai_query_id: correctionQueryId,
        rating: -1,
        comment: comment || undefined,
        corrected_sql: correctedSql || undefined,
      },
      {
        onSuccess: () => {
          toast.success('Feedback with correction submitted')
          setCorrectionOpen(false)
          setCorrectedSql('')
          setComment('')
        },
      },
    )
  }

  const copySQL = (sql: string) => {
    navigator.clipboard.writeText(sql)
    toast.success('SQL copied')
  }

  const confidenceBadge = (confidence: string, score: number | null) => {
    const colors: Record<string, string> = {
      high: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      medium: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      low: 'bg-red-500/10 text-red-400 border-red-500/20',
    }
    return (
      <span className="inline-flex items-center gap-1">
        <Badge variant="outline" className={`text-[9px] px-1.5 py-0 ${colors[confidence] ?? colors.medium}`}>
          {confidence}
        </Badge>
        {score !== null && (
          <Badge variant="outline" className="text-[9px] px-1.5 py-0">
            {score > 0 ? '+' : ''}{score}
          </Badge>
        )}
      </span>
    )
  }

  const timeAgo = (dateStr: string) => {
    const diff = Date.now() - new Date(dateStr).getTime()
    const mins = Math.floor(diff / 60000)
    if (mins < 1) return 'just now'
    if (mins < 60) return `${mins}m ago`
    const hours = Math.floor(mins / 60)
    if (hours < 24) return `${hours}h ago`
    return `${Math.floor(hours / 24)}d ago`
  }

  return (
    <>
      <Sheet open={open} onOpenChange={onOpenChange}>
        <SheetContent side="right" className="w-[600px] overflow-y-auto p-0">
          <SheetHeader className="px-4 pt-4 pb-2">
            <SheetTitle className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-amber-400" />
              AI Query History
            </SheetTitle>
          </SheetHeader>

          <ScrollArea className="h-[calc(100vh-80px)]">
            <div className="px-4 pb-4 space-y-3">
              {isLoading && <p className="text-sm text-muted-foreground py-8 text-center">Loading...</p>}
              {data?.items.length === 0 && !isLoading && (
                <p className="text-sm text-muted-foreground py-8 text-center">No AI queries yet</p>
              )}
              {data?.items.map((q: AIQueryHistoryItem) => (
                <div key={q.id} className="border rounded-lg p-3 space-y-2 hover:bg-muted/30 transition-colors">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium leading-tight flex-1">{q.question}</p>
                    <span className="text-[10px] text-muted-foreground whitespace-nowrap flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {timeAgo(q.created_at)}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 flex-wrap">
                    {confidenceBadge(q.confidence, q.correctness_score)}
                    {q.status === 'executed' && (
                      <Badge variant="outline" className="text-[9px] bg-emerald-500/10 text-emerald-400">
                        <CheckCircle2 className="w-3 h-3 mr-0.5" /> executed
                      </Badge>
                    )}
                    {q.rows_returned !== null && (
                      <Badge variant="outline" className="text-[9px]">{q.rows_returned} rows</Badge>
                    )}
                    {q.execution_time_ms !== null && (
                      <Badge variant="outline" className="text-[9px]">{q.execution_time_ms}ms</Badge>
                    )}
                    {q.tables_used?.map(t => (
                      <Badge key={t} variant="secondary" className="text-[9px] px-1">{t}</Badge>
                    ))}
                  </div>

                  {q.generated_sql && (
                    <pre className="text-[11px] bg-muted/50 rounded p-2 overflow-x-auto max-h-24 whitespace-pre-wrap font-mono">
                      {q.generated_sql}
                    </pre>
                  )}

                  <div className="flex items-center gap-1 pt-1">
                    <Button
                      variant="ghost" size="sm" className="h-6 px-2 text-[10px]"
                      onClick={() => handleFeedback(q.id, 1)}
                      disabled={feedbackMut.isPending}
                    >
                      <ThumbsUp className="w-3 h-3 mr-1" /> Good
                    </Button>
                    <Button
                      variant="ghost" size="sm" className="h-6 px-2 text-[10px]"
                      onClick={() => handleFeedback(q.id, -1)}
                      disabled={feedbackMut.isPending}
                    >
                      <ThumbsDown className="w-3 h-3 mr-1" /> Fix
                    </Button>
                    {q.generated_sql && (
                      <>
                        <Button
                          variant="ghost" size="sm" className="h-6 px-2 text-[10px]"
                          onClick={() => copySQL(q.generated_sql!)}
                        >
                          <Copy className="w-3 h-3 mr-1" /> Copy
                        </Button>
                        {onSelectSQL && (
                          <Button
                            variant="ghost" size="sm" className="h-6 px-2 text-[10px]"
                            onClick={() => { onSelectSQL(q.generated_sql!); onOpenChange(false) }}
                          >
                            Use SQL
                          </Button>
                        )}
                      </>
                    )}
                    {q.feedbacks.length > 0 && (
                      <span className="text-[10px] text-muted-foreground ml-auto flex items-center gap-0.5">
                        <MessageSquare className="w-3 h-3" /> {q.feedbacks.length}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </ScrollArea>
        </SheetContent>
      </Sheet>

      <Dialog open={correctionOpen} onOpenChange={setCorrectionOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              Submit Correction
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-3">
            <div>
              <label className="text-sm font-medium">Corrected SQL</label>
              <Textarea
                value={correctedSql}
                onChange={e => setCorrectedSql(e.target.value)}
                placeholder="Paste the correct SQL here..."
                className="font-mono text-xs mt-1"
                rows={6}
              />
            </div>
            <div>
              <label className="text-sm font-medium">Comment (optional)</label>
              <Textarea
                value={comment}
                onChange={e => setComment(e.target.value)}
                placeholder="What was wrong?"
                className="text-xs mt-1"
                rows={2}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCorrectionOpen(false)}>Cancel</Button>
            <Button onClick={submitCorrection} disabled={feedbackMut.isPending}>
              Submit Correction
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
