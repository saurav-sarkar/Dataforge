// ═══════════════════════════════════════════════════════════
// DataForge AI — Auth Context & Provider
// Manages JWT lifecycle, user state, session persistence,
// and Auth0 SSO integration (Authorization Code + PKCE)
// ═══════════════════════════════════════════════════════════

import { createContext, useContext, useState, useEffect, useCallback, useRef, type ReactNode } from 'react'
import type { UserWithRoles, LoginRequest, AuthConfig } from '../lib/types'
import {
  authApi, clearAuth, getStoredToken, setStoredToken,
  setStoredUser, ApiError
} from '../lib/api'
import {
  getAuth0Client, loginWithRedirect, handleCallback, hasAuthCallback,
} from '../lib/auth0'
import { useSessionTimeout } from '../hooks/useSessionTimeout'

interface AuthState {
  user: UserWithRoles | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
}

interface AuthContextType extends AuthState {
  login: (credentials: LoginRequest) => Promise<void>
  loginWithSSO: () => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
  clearError: () => void
  hasPermission: (resource: string, action: string) => boolean
  hasRole: (roleCode: string) => boolean
  authConfig: AuthConfig | null
  // Session timeout
  sessionWarning: boolean
  sessionRemainingSeconds: number
  extendSession: () => void
  isExtendingSession: boolean
}

const AuthContext = createContext<AuthContextType | null>(null)

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,   // starts loading to check stored session
    error: null,
  })
  const [authConfig, setAuthConfig] = useState<AuthConfig | null>(null)
  const initRef = useRef(false)

  // ─── Initialize: fetch auth config + restore session ───
  useEffect(() => {
    if (initRef.current) return
    initRef.current = true

    const init = async () => {
      // 1. Fetch auth config (public, no auth needed)
      let config: AuthConfig | null = null
      try {
        config = await authApi.authConfig()
        setAuthConfig(config)
      } catch {
        // Auth config unavailable — continue with local-only mode
      }

      // 2. Handle Auth0 callback (if URL has ?code=&state=)
      if (config?.auth0_enabled && hasAuthCallback()) {
        try {
          const auth0 = await getAuth0Client(config)
          const auth0Token = await handleCallback(auth0)
          // Exchange Auth0 token for DASM JWT
          const response = await authApi.ssoCallback(auth0Token)
          setStoredToken(response.token.access_token)
          setStoredUser(response.user)
          const fullUser = await authApi.me()
          setStoredUser(fullUser)
          setState({
            user: fullUser,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          })
          return
        } catch (err) {
          clearAuth()
          setState({
            user: null,
            isAuthenticated: false,
            isLoading: false,
            error: err instanceof ApiError ? err.message : 'SSO login failed',
          })
          return
        }
      }

      // 3. Restore existing session from stored token
      const token = getStoredToken()
      if (!token) {
        setState(s => ({ ...s, isLoading: false }))
        return
      }

      try {
        const user = await authApi.me()
        setStoredUser(user)
        setState({
          user,
          isAuthenticated: true,
          isLoading: false,
          error: null,
        })
      } catch {
        clearAuth()
        setState({
          user: null,
          isAuthenticated: false,
          isLoading: false,
          error: null,
        })
      }
    }

    init()
  }, [])

  // ─── Listen for 401 events from API client ───────────
  useEffect(() => {
    const handler = () => {
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: 'Session expired. Please log in again.',
      })
    }
    window.addEventListener('df:auth:expired', handler)
    return () => window.removeEventListener('df:auth:expired', handler)
  }, [])

  // ─── Local Login ───────────────────────────────────────
  const login = useCallback(async (credentials: LoginRequest) => {
    setState(s => ({ ...s, isLoading: true, error: null }))

    try {
      const response = await authApi.login(credentials)

      // Store token
      setStoredToken(response.token.access_token)
      setStoredUser(response.user)

      // Fetch full profile with roles
      const fullUser = await authApi.me()
      setStoredUser(fullUser)

      setState({
        user: fullUser,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      })
    } catch (err) {
      const message = err instanceof ApiError
        ? err.status === 401
          ? 'Invalid username or password'
          : err.message
        : 'Connection failed. Is the server running?'

      clearAuth()
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: message,
      })
      throw err
    }
  }, [])

  // ─── SSO Login (Auth0 redirect) ───────────────────────
  const loginWithSSO = useCallback(async () => {
    if (!authConfig?.auth0_enabled) return

    try {
      setState(s => ({ ...s, isLoading: true, error: null }))
      const auth0 = await getAuth0Client(authConfig)
      await loginWithRedirect(auth0)
      // Browser will navigate away — loading state persists until redirect
    } catch {
      setState(s => ({ ...s, isLoading: false, error: 'Failed to initiate SSO login' }))
    }
  }, [authConfig])

  // ─── Logout ──────────────────────────────────────────
  const logout = useCallback(async () => {
    try {
      await authApi.logout()
    } catch {
      // Ignore logout errors — clear local state regardless
    } finally {
      clearAuth()
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,
      })
    }
  }, [])

  // ─── Refresh user profile ────────────────────────────
  const refreshUser = useCallback(async () => {
    try {
      const user = await authApi.me()
      setStoredUser(user)
      setState(s => ({ ...s, user }))
    } catch {
      // If refresh fails, don't logout — just keep stale data
    }
  }, [])

  // ─── Permission helpers ──────────────────────────────
  const hasPermission = useCallback((resource: string, action: string): boolean => {
    if (!state.user) return false
    if (state.user.is_superuser) return true
    const perms = state.user.all_permissions || {}
    return perms[resource]?.includes(action) ?? false
  }, [state.user])

  const hasRole = useCallback((roleCode: string): boolean => {
    if (!state.user) return false
    if (state.user.is_superuser) return true
    return state.user.roles?.some(r => r.role_code === roleCode) ?? false
  }, [state.user])

  const clearError = useCallback(() => {
    setState(s => ({ ...s, error: null }))
  }, [])

  // ─── Session timeout (idle detection + warning) ─────
  const {
    showWarning: sessionWarning,
    remainingSeconds: sessionRemainingSeconds,
    extendSession,
    isExtending: isExtendingSession,
  } = useSessionTimeout(state.isAuthenticated, logout)

  return (
    <AuthContext.Provider value={{
      ...state,
      login,
      loginWithSSO,
      logout,
      refreshUser,
      clearError,
      hasPermission,
      hasRole,
      authConfig,
      sessionWarning,
      sessionRemainingSeconds,
      extendSession,
      isExtendingSession,
    }}>
      {children}
    </AuthContext.Provider>
  )
}
