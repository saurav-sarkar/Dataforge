// ═══════════════════════════════════════════════════════════
// AI Chat Streaming API Client
// Uses fetch + ReadableStream for SSE (same as DFMiner SSE)
// ═══════════════════════════════════════════════════════════

import { apiFetch, getStoredToken } from './api'

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

export interface AIStatusResponse {
  available: boolean
  provider?: string
  model?: string
}

const API_PREFIX = '/api/v1'

function getBaseUrl(): string {
  if (typeof window !== 'undefined' && (window as any).__DATAFORGE_API_URL__) {
    return (window as any).__DATAFORGE_API_URL__
  }
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL
  }
  return ''
}

/** Check AI Gateway availability */
export function checkAIStatus(): Promise<AIStatusResponse> {
  return apiFetch('/ai/status')
}

/**
 * Stream chat completion via SSE.
 * Uses fetch + ReadableStream (not native EventSource) to support auth headers.
 */
export async function streamChat(
  messages: ChatMessage[],
  onChunk: (content: string) => void,
  options?: {
    projectId?: string
    context?: string
    signal?: AbortSignal
  },
): Promise<void> {
  const token = getStoredToken()
  const base = getBaseUrl()
  const url = `${base}${API_PREFIX}/ai/chat/stream`

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      messages: messages.map(m => ({ role: m.role, content: m.content })),
      project_id: options?.projectId,
      context: options?.context,
    }),
    signal: options?.signal,
  })

  if (!response.ok) {
    let detail = `AI chat failed: ${response.status}`
    try {
      const err = await response.json()
      if (typeof err.detail === 'string') detail = err.detail
    } catch { /* ignore */ }
    throw new Error(detail)
  }

  const reader = response.body?.getReader()
  if (!reader) throw new Error('No response body')

  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6).trim()
        if (data === '[DONE]') return
        try {
          const parsed = JSON.parse(data)
          if (parsed.content) {
            onChunk(parsed.content)
          }
        } catch { /* skip malformed chunks */ }
      }
    }
  }
}
