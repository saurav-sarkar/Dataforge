// ═══════════════════════════════════════════════════════════
// DataForge AI — Session Timeout Hook
// Tracks idle time, shows warning before timeout, auto-logout.
// Token refresh extends the session without re-login.
// ═══════════════════════════════════════════════════════════

import { useState, useEffect, useRef, useCallback } from 'react'
import { authApi, setStoredToken } from '../lib/api'
import type { SessionConfig } from '../lib/types'

interface UseSessionTimeoutReturn {
  showWarning: boolean
  remainingSeconds: number
  extendSession: () => void
  isExtending: boolean
}

const ACTIVITY_EVENTS = ['mousemove', 'mousedown', 'keydown', 'scroll', 'touchstart'] as const
const THROTTLE_MS = 30_000 // Only update last-activity once per 30s

export function useSessionTimeout(
  isAuthenticated: boolean,
  onLogout: () => void,
): UseSessionTimeoutReturn {
  const [config, setConfig] = useState<SessionConfig | null>(null)
  const [showWarning, setShowWarning] = useState(false)
  const [remainingSeconds, setRemainingSeconds] = useState(0)
  const [isExtending, setIsExtending] = useState(false)

  const lastActivityRef = useRef(Date.now())
  const lastThrottleRef = useRef(0)
  const warningTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const logoutTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null)

  // Fetch session config once on mount
  useEffect(() => {
    if (!isAuthenticated) return
    authApi.sessionConfig()
      .then(setConfig)
      .catch(() => {
        // Fallback defaults if endpoint unavailable
        setConfig({ token_ttl_minutes: 60, idle_timeout_minutes: 30, warning_buffer_minutes: 2 })
      })
  }, [isAuthenticated])

  const clearTimers = useCallback(() => {
    if (warningTimerRef.current) { clearTimeout(warningTimerRef.current); warningTimerRef.current = null }
    if (logoutTimerRef.current) { clearTimeout(logoutTimerRef.current); logoutTimerRef.current = null }
    if (countdownRef.current) { clearInterval(countdownRef.current); countdownRef.current = null }
  }, [])

  const startTimers = useCallback(() => {
    if (!config || config.idle_timeout_minutes <= 0) return

    clearTimers()
    const idleMs = config.idle_timeout_minutes * 60 * 1000
    const warningMs = config.warning_buffer_minutes * 60 * 1000
    const warningAt = Math.max(idleMs - warningMs, 0)

    // Warning timer — show dialog
    warningTimerRef.current = setTimeout(() => {
      const bufferSeconds = Math.round(warningMs / 1000)
      setRemainingSeconds(bufferSeconds)
      setShowWarning(true)

      // Start 1-second countdown
      countdownRef.current = setInterval(() => {
        setRemainingSeconds(prev => {
          if (prev <= 1) {
            clearTimers()
            onLogout()
            return 0
          }
          return prev - 1
        })
      }, 1000)

      // Hard logout timer (backup)
      logoutTimerRef.current = setTimeout(() => {
        clearTimers()
        onLogout()
      }, warningMs)
    }, warningAt)
  }, [config, clearTimers, onLogout])

  // Reset timers on activity
  const resetIdleTimer = useCallback(() => {
    lastActivityRef.current = Date.now()
    if (!showWarning) {
      startTimers()
    }
  }, [showWarning, startTimers])

  // Activity listener
  useEffect(() => {
    if (!isAuthenticated || !config || config.idle_timeout_minutes <= 0) return

    const handleActivity = () => {
      const now = Date.now()
      if (now - lastThrottleRef.current < THROTTLE_MS) return
      lastThrottleRef.current = now
      resetIdleTimer()
    }

    ACTIVITY_EVENTS.forEach(event =>
      window.addEventListener(event, handleActivity, { passive: true })
    )

    // Start initial timers
    startTimers()

    return () => {
      ACTIVITY_EVENTS.forEach(event =>
        window.removeEventListener(event, handleActivity)
      )
      clearTimers()
    }
  }, [isAuthenticated, config, resetIdleTimer, startTimers, clearTimers])

  // Cross-tab logout sync via storage event
  useEffect(() => {
    if (!isAuthenticated) return

    const handleStorage = (e: StorageEvent) => {
      if (e.key === 'df_access_token' && !e.newValue) {
        // Token was cleared in another tab — logout here too
        clearTimers()
        setShowWarning(false)
        onLogout()
      }
    }

    window.addEventListener('storage', handleStorage)
    return () => window.removeEventListener('storage', handleStorage)
  }, [isAuthenticated, onLogout, clearTimers])

  // Extend session — refresh token
  const extendSession = useCallback(async () => {
    setIsExtending(true)
    try {
      const response = await authApi.refresh()
      setStoredToken(response.access_token)
      setShowWarning(false)
      setRemainingSeconds(0)
      clearTimers()
      lastActivityRef.current = Date.now()
      startTimers()
    } catch {
      // Refresh failed (token already expired) — logout
      onLogout()
    } finally {
      setIsExtending(false)
    }
  }, [clearTimers, startTimers, onLogout])

  // Cleanup on unmount
  useEffect(() => {
    return () => clearTimers()
  }, [clearTimers])

  return { showWarning, remainingSeconds, extendSession, isExtending }
}
