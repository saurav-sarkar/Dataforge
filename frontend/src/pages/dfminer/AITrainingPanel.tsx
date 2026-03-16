import { useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  Brain, Database, CheckCircle2, Clock, RefreshCw,
  BookOpen, Sparkles, BarChart3, Loader2,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useAITrainingCorpus,
  useAITrainingStats,
  useAIFeedbackStats,
  useApproveTrainingCorpus,
  useTrainSchema,
  useTrainSavedQueries,
  useReembedAll,
} from '@/hooks/useDFMiner'
import type { ConnectionResponse } from '@/lib/dfminer-types'

interface Props {
  connections: ConnectionResponse[]
}

export function AITrainingPanel({ connections }: Props) {
  const [activeTab, setActiveTab] = useState('stats')
  const [corpusFilter, setCorpusFilter] = useState<string>('all')
  const [selectedDocs, setSelectedDocs] = useState<string[]>([])

  const { data: stats, isLoading: statsLoading } = useAITrainingStats()
  const { data: feedbackStats } = useAIFeedbackStats()
  const { data: corpus, isLoading: corpusLoading } = useAITrainingCorpus(
    corpusFilter === 'pending' ? { is_approved: false } :
    corpusFilter === 'approved' ? { is_approved: true } :
    corpusFilter !== 'all' ? { doc_type: corpusFilter } :
    undefined
  )

  const approveMut = useApproveTrainingCorpus()
  const trainSchemaMut = useTrainSchema()
  const trainSavedMut = useTrainSavedQueries()
  const reembedMut = useReembedAll()

  const handleApprove = () => {
    if (selectedDocs.length === 0) return
    approveMut.mutate(selectedDocs, {
      onSuccess: (data) => {
        toast.success(`Approved ${data.approved_count} documents`)
        setSelectedDocs([])
      },
    })
  }

  const handleTrainSchema = (connId: string) => {
    trainSchemaMut.mutate(connId, {
      onSuccess: () => toast.success('Schema training started — this may take a few minutes'),
      onError: () => toast.error('Failed to queue schema training'),
    })
  }

  const handleTrainSaved = (connId?: string) => {
    trainSavedMut.mutate(connId, {
      onSuccess: () => toast.success('Saved query training started — this may take a few minutes'),
    })
  }

  const handleReembed = () => {
    reembedMut.mutate(undefined, {
      onSuccess: () => toast.success('Re-embedding started — this may take a few minutes'),
    })
  }

  const toggleDoc = (id: string) => {
    setSelectedDocs(prev =>
      prev.includes(id) ? prev.filter(d => d !== id) : [...prev, id]
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Brain className="w-5 h-5 text-purple-400" />
        <h3 className="text-sm font-semibold">AI Training</h3>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="stats" className="text-xs"><BarChart3 className="w-3 h-3 mr-1" />Stats</TabsTrigger>
          <TabsTrigger value="corpus" className="text-xs"><BookOpen className="w-3 h-3 mr-1" />Corpus</TabsTrigger>
          <TabsTrigger value="actions" className="text-xs"><Sparkles className="w-3 h-3 mr-1" />Train</TabsTrigger>
        </TabsList>

        {/* Stats Tab */}
        <TabsContent value="stats" className="space-y-3">
          {statsLoading ? (
            <div className="flex justify-center py-4"><Loader2 className="w-4 h-4 animate-spin" /></div>
          ) : stats ? (
            <>
              <div className="grid grid-cols-3 gap-2">
                <div className="border rounded-lg p-2 text-center">
                  <p className="text-lg font-bold">{stats.corpus.total}</p>
                  <p className="text-[10px] text-muted-foreground">Corpus Docs</p>
                </div>
                <div className="border rounded-lg p-2 text-center">
                  <p className="text-lg font-bold">{stats.embeddings.total}</p>
                  <p className="text-[10px] text-muted-foreground">Embeddings</p>
                </div>
                <div className="border rounded-lg p-2 text-center">
                  <p className="text-lg font-bold">{stats.queries.rated}</p>
                  <p className="text-[10px] text-muted-foreground">Rated Queries</p>
                </div>
              </div>

              {stats.corpus.by_type.length > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">By Type</p>
                  {stats.corpus.by_type.map(t => (
                    <div key={t.doc_type} className="flex items-center justify-between text-xs">
                      <span>{t.doc_type}</span>
                      <span className="flex items-center gap-2">
                        <Badge variant="outline" className="text-[9px]">{t.count}</Badge>
                        <Badge variant="outline" className="text-[9px] bg-emerald-500/10 text-emerald-400">
                          {t.approved} approved
                        </Badge>
                      </span>
                    </div>
                  ))}
                </div>
              )}

              {feedbackStats && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">Feedback Loop</p>
                  <div className="grid grid-cols-2 gap-1 text-xs">
                    <div className="flex justify-between"><span>Total feedback</span><span className="font-medium">{feedbackStats.total_feedback}</span></div>
                    <div className="flex justify-between"><span>Positive</span><span className="font-medium text-emerald-400">{feedbackStats.positive}</span></div>
                    <div className="flex justify-between"><span>Negative</span><span className="font-medium text-red-400">{feedbackStats.negative}</span></div>
                    <div className="flex justify-between"><span>Query pairs</span><span className="font-medium">{feedbackStats.query_pairs_created}</span></div>
                  </div>
                </div>
              )}
            </>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-4">No training data</p>
          )}
        </TabsContent>

        {/* Corpus Tab */}
        <TabsContent value="corpus" className="space-y-2">
          <div className="flex items-center gap-2">
            <Select value={corpusFilter} onValueChange={setCorpusFilter}>
              <SelectTrigger className="h-7 text-xs flex-1">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="pending">Pending Approval</SelectItem>
                <SelectItem value="approved">Approved</SelectItem>
                <SelectItem value="table_doc">Table Docs</SelectItem>
                <SelectItem value="column_doc">Column Docs</SelectItem>
                <SelectItem value="query_pair">Query Pairs</SelectItem>
                <SelectItem value="template_doc">Templates</SelectItem>
              </SelectContent>
            </Select>
            {selectedDocs.length > 0 && (
              <Button size="sm" className="h-7 text-xs" onClick={handleApprove} disabled={approveMut.isPending}>
                <CheckCircle2 className="w-3 h-3 mr-1" />
                Approve ({selectedDocs.length})
              </Button>
            )}
          </div>

          <ScrollArea className="h-[350px]">
            {corpusLoading ? (
              <div className="flex justify-center py-4"><Loader2 className="w-4 h-4 animate-spin" /></div>
            ) : corpus?.length === 0 ? (
              <p className="text-xs text-muted-foreground text-center py-4">No documents</p>
            ) : (
              <div className="space-y-1.5">
                {corpus?.map(doc => (
                  <div
                    key={doc.id}
                    className={`border rounded p-2 text-xs cursor-pointer transition-colors ${
                      selectedDocs.includes(doc.id) ? 'border-primary bg-primary/5' : 'hover:bg-muted/30'
                    }`}
                    onClick={() => !doc.is_approved && toggleDoc(doc.id)}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-medium truncate flex-1">{doc.title || doc.doc_id}</span>
                      <div className="flex items-center gap-1">
                        <Badge variant="secondary" className="text-[8px] px-1">{doc.doc_type}</Badge>
                        {doc.is_approved ? (
                          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                        ) : (
                          <Clock className="w-3 h-3 text-amber-400" />
                        )}
                      </div>
                    </div>
                    <p className="text-muted-foreground truncate mt-0.5">{doc.text.slice(0, 100)}</p>
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </TabsContent>

        {/* Train Tab */}
        <TabsContent value="actions" className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Trigger training tasks to update the AI knowledge base.
          </p>

          <div className="space-y-2">
            <p className="text-xs font-medium">Schema Training</p>
            {connections.length === 0 ? (
              <p className="text-xs text-muted-foreground">No connections available</p>
            ) : (
              connections.map(c => (
                <div key={c.id} className="flex items-center justify-between">
                  <span className="text-xs truncate flex-1">{c.name}</span>
                  <Button
                    size="sm" variant="outline" className="h-6 text-[10px]"
                    onClick={() => handleTrainSchema(c.id)}
                    disabled={trainSchemaMut.isPending}
                  >
                    <Database className="w-3 h-3 mr-1" /> Index Schema
                  </Button>
                </div>
              ))
            )}
          </div>

          <div className="space-y-2">
            <p className="text-xs font-medium">Template Training</p>
            <Button
              size="sm" variant="outline" className="h-7 text-xs w-full"
              onClick={() => handleTrainSaved()}
              disabled={trainSavedMut.isPending}
            >
              <BookOpen className="w-3 h-3 mr-1" /> Train from Saved Queries
            </Button>
          </div>

          <div className="space-y-2">
            <p className="text-xs font-medium">Re-embed All</p>
            <Button
              size="sm" variant="outline" className="h-7 text-xs w-full"
              onClick={handleReembed}
              disabled={reembedMut.isPending}
            >
              <RefreshCw className="w-3 h-3 mr-1" /> Re-embed Approved Docs
            </Button>
            <p className="text-[10px] text-muted-foreground">
              Also runs automatically every Sunday at 4 AM UTC.
            </p>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}
