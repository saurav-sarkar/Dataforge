/**
 * DFSecure — SSE Notification Hook
 * Connects to the DFSecure SSE stream for real-time notification push.
 * Auto-increments unread badge count and triggers toast on new notification.
 */
import { useEffect, useRef, useCallback, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { getSSEStreamUrl } from '../lib/dfsecure-api'

export interface SSENotificationEvent {
  type: string
  notification_id: string
  notification_type: string
  title: string
  message: string
  resource_type?: string
  resource_id?: string
}

export interface ToastNotification {
  id: string
  title: string
  message: string
  type: string
  timestamp: number
}

export function useDFSecureSSE(enabled: boolean = true) {
  const qc = useQueryClient()
  const [toasts, setToasts] = useState<ToastNotification[]>([])
  const readerRef = useRef<ReadableStreamDefaultReader | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const dismissToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  useEffect(() => {
    if (!enabled) return

    const token = localStorage.getItem('df_access_token')
    if (!token) return

    const controller = new AbortController()
    abortRef.current = controller

    const connect = async () => {
      try {
        const res = await fetch(getSSEStreamUrl(), {
          headers: { Authorization: `Bearer ${token}` },
          signal: controller.signal,
        })

        if (!res.ok || !res.body) return

        const reader = res.body.getReader()
        readerRef.current = reader
        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const event: SSENotificationEvent = JSON.parse(line.slice(6))
                if (event.type === 'notification') {
                  // Invalidate unread count + notification list
                  qc.invalidateQueries({ queryKey: ['dfsecure', 'notifications'] })

                  // Show toast
                  const toast: ToastNotification = {
                    id: event.notification_id,
                    title: event.title,
                    message: event.message,
                    type: event.notification_type,
                    timestamp: Date.now(),
                  }
                  setToasts(prev => [toast, ...prev].slice(0, 5))

                  // Auto-dismiss after 5s
                  setTimeout(() => {
                    setToasts(prev => prev.filter(t => t.id !== toast.id))
                  }, 5000)
                }
              } catch {
                // Ignore parse errors
              }
            }
          }
        }
      } catch (e) {
        if ((e as Error).name !== 'AbortError') {
          // Reconnect after 5s on error
          setTimeout(connect, 5000)
        }
      }
    }

    connect()

    return () => {
      controller.abort()
      readerRef.current?.cancel()
    }
  }, [enabled, qc])

  return { toasts, dismissToast }
}
