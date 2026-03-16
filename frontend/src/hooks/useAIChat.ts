// ═══════════════════════════════════════════════════════════
// AI Chat Hook — Week 25
// Manages streaming chat with AI Gateway via SSE
// ═══════════════════════════════════════════════════════════

import { useState, useCallback, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { checkAIStatus, streamChat, type ChatMessage } from '@/lib/ai-chat-api'

/** Check AI Gateway availability */
export function useAIChatStatus() {
  return useQuery({
    queryKey: ['ai-chat', 'status'],
    queryFn: checkAIStatus,
    staleTime: 30_000,
    retry: 1,
  })
}

interface UseStreamChatReturn {
  messages: ChatMessage[]
  isStreaming: boolean
  error: string | null
  sendMessage: (content: string, projectId?: string) => void
  clearHistory: () => void
  stopStreaming: () => void
}

/** Manage streaming AI chat session */
export function useStreamChat(): UseStreamChatReturn {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const sendMessage = useCallback((content: string, projectId?: string) => {
    if (!content.trim() || isStreaming) return

    setError(null)
    const userMsg: ChatMessage = { role: 'user', content }

    setMessages(prev => {
      const updated = [...prev, userMsg]

      // Start streaming
      setIsStreaming(true)
      const controller = new AbortController()
      abortRef.current = controller

      // Build messages for API (include history)
      const apiMessages = updated.map(m => ({ role: m.role, content: m.content }))

      // Add empty assistant message that we'll build up
      setMessages(msgs => [...msgs, { role: 'assistant', content: '' }])

      streamChat(
        apiMessages,
        (chunk) => {
          setMessages(msgs => {
            const newMsgs = [...msgs]
            const lastIdx = newMsgs.length - 1
            if (lastIdx >= 0 && newMsgs[lastIdx].role === 'assistant') {
              newMsgs[lastIdx] = {
                ...newMsgs[lastIdx],
                content: newMsgs[lastIdx].content + chunk,
              }
            }
            return newMsgs
          })
        },
        { projectId, signal: controller.signal },
      )
        .catch((err) => {
          if (err.name !== 'AbortError') {
            setError(err.message || 'Failed to get AI response')
            // Remove empty assistant message on error
            setMessages(msgs => {
              const last = msgs[msgs.length - 1]
              if (last?.role === 'assistant' && !last.content) {
                return msgs.slice(0, -1)
              }
              return msgs
            })
          }
        })
        .finally(() => {
          setIsStreaming(false)
          abortRef.current = null
        })

      return updated
    })
  }, [isStreaming])

  const clearHistory = useCallback(() => {
    if (abortRef.current) abortRef.current.abort()
    setMessages([])
    setError(null)
    setIsStreaming(false)
  }, [])

  const stopStreaming = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
      setIsStreaming(false)
    }
  }, [])

  return { messages, isStreaming, error, sendMessage, clearHistory, stopStreaming }
}
