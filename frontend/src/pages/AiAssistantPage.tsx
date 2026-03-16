import { useState, useRef, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  Brain, Send, Sparkles, Database, Columns3, AlertTriangle,
  BarChart3, Lightbulb, FileText, Bot, User, Loader2,
  Trash2, StopCircle, WifiOff,
} from 'lucide-react'
import { projectsApi } from '@/lib/project-api'
import type { ProjectResponse } from '@/lib/project-types'
import { useAIChatStatus, useStreamChat } from '@/hooks/useAIChat'

const suggestedPrompts = [
  { icon: Columns3, text: 'Suggest field mappings for DORSECustomers → receivablesCustomers' },
  { icon: AlertTriangle, text: 'Analyze data quality issues in the customer dataset' },
  { icon: BarChart3, text: 'Generate a profiling summary for Wave 2 files' },
  { icon: Database, text: 'What Oracle Fusion endpoints are available for Customers?' },
  { icon: Lightbulb, text: 'Recommend cleansing rules for phone number standardization' },
  { icon: FileText, text: 'Draft a decision document for null address handling' },
]

export default function AiAssistantPage() {
  const [input, setInput] = useState('')
  const [projectId, setProjectId] = useState<string>('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // AI status
  const { data: aiStatus } = useAIChatStatus()
  const isAvailable = aiStatus?.available ?? false

  // Streaming chat
  const { messages, isStreaming, error, sendMessage, clearHistory, stopStreaming } = useStreamChat()

  // Project list for context
  const { data: projectsResp } = useQuery({
    queryKey: ['projects-for-ai'],
    queryFn: () => projectsApi.list({ skip: 0, limit: 100 }),
  })
  const projects: ProjectResponse[] = projectsResp?.items ?? []

  // Auto-scroll on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    if (!input.trim() || isStreaming) return
    sendMessage(input, projectId || undefined)
    setInput('')
  }

  const handlePromptClick = (text: string) => {
    setInput(text)
    // Auto-send
    sendMessage(text, projectId || undefined)
  }

  return (
    <div className="flex h-full max-w-[1200px]">
      {/* Chat area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="flex items-center gap-3 pb-4 border-b border-border mb-4">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 flex items-center justify-center">
            <Brain className="w-5 h-5 text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-sm font-semibold text-foreground">DataForge AI Assistant</h2>
            <p className="text-[11px] text-muted-foreground">
              Powered by AI Gateway
              {projectId && projects.find(p => p.id === projectId) && (
                <> · Context: {projects.find(p => p.id === projectId)?.project_name}</>
              )}
            </p>
          </div>
          <Select value={projectId || '__none__'} onValueChange={(v) => setProjectId(v === '__none__' ? '' : v)}>
            <SelectTrigger className="h-7 w-44 text-[11px]">
              <SelectValue placeholder="Project context..." />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__none__">No context</SelectItem>
              {projects.filter((p) => p.id).map(p => (
                <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          {isAvailable ? (
            <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-400 border-emerald-500/20">
              <Sparkles className="w-3 h-3 mr-1" /> Active
            </Badge>
          ) : (
            <Badge variant="outline" className="text-[10px] bg-red-500/10 text-red-400 border-red-500/20">
              <WifiOff className="w-3 h-3 mr-1" /> Offline
            </Badge>
          )}
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto space-y-4 pb-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <Brain className="w-12 h-12 text-muted-foreground/30 mb-4" />
              <h3 className="text-lg font-semibold text-foreground mb-2">How can I help with your data conversion?</h3>
              <p className="text-sm text-muted-foreground max-w-md mb-8">
                I can analyze data quality, suggest mappings, recommend rules, and help with governance decisions.
              </p>
              <div className="grid grid-cols-2 gap-3 max-w-lg">
                {suggestedPrompts.map((p, i) => (
                  <button
                    key={i}
                    onClick={() => handlePromptClick(p.text)}
                    disabled={!isAvailable || isStreaming}
                    className="flex items-start gap-2.5 p-3 rounded-lg bg-muted/30 border border-border/50 hover:border-primary/30 hover:bg-muted/50 transition-all text-left disabled:opacity-50"
                  >
                    <p.icon className="w-4 h-4 text-primary mt-0.5 flex-shrink-0" />
                    <span className="text-xs text-muted-foreground">{p.text}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((msg, i) => (
                <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
                  {msg.role === 'assistant' && (
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-amber-500 to-orange-500 flex items-center justify-center flex-shrink-0">
                      <Bot className="w-3.5 h-3.5 text-white" />
                    </div>
                  )}
                  <div className={`max-w-[70%] rounded-xl px-4 py-3 ${
                    msg.role === 'user'
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-muted/50 border border-border/50'
                  }`}>
                    <div className="text-xs whitespace-pre-line leading-relaxed">
                      {msg.content || (isStreaming && i === messages.length - 1 ? (
                        <span className="flex items-center gap-1 text-muted-foreground">
                          <Loader2 className="w-3 h-3 animate-spin" /> Thinking...
                        </span>
                      ) : null)}
                    </div>
                  </div>
                  {msg.role === 'user' && (
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center flex-shrink-0">
                      <User className="w-3.5 h-3.5 text-white" />
                    </div>
                  )}
                </div>
              ))}
              <div ref={messagesEndRef} />
            </>
          )}

          {/* Error display */}
          {error && (
            <div className="flex items-center gap-2 px-4 py-2 rounded-lg bg-red-500/10 border border-red-500/20 text-xs text-red-400">
              <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
              {error}
            </div>
          )}
        </div>

        {/* Input */}
        <div className="border-t border-border pt-4">
          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <Button
                variant="ghost"
                size="icon"
                className="h-10 w-10 flex-shrink-0 text-muted-foreground hover:text-foreground"
                onClick={clearHistory}
                title="Clear chat"
              >
                <Trash2 className="w-4 h-4" />
              </Button>
            )}
            <Input
              placeholder={isAvailable ? 'Ask about your data, mappings, rules, or governance...' : 'AI service is offline'}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleSend()}
              className="flex-1 h-10 text-xs"
              disabled={!isAvailable}
            />
            {isStreaming ? (
              <Button onClick={stopStreaming} size="icon" variant="destructive" className="h-10 w-10 flex-shrink-0">
                <StopCircle className="w-4 h-4" />
              </Button>
            ) : (
              <Button
                onClick={handleSend}
                size="icon"
                className="h-10 w-10 flex-shrink-0"
                disabled={!input.trim() || !isAvailable}
              >
                <Send className="w-4 h-4" />
              </Button>
            )}
          </div>
          <p className="text-[10px] text-muted-foreground mt-2 text-center">
            AI recommendations are assistive only. All decisions require human review and approval.
          </p>
        </div>
      </div>
    </div>
  )
}
