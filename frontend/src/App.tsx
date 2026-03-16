import { useState, useEffect, createContext, useContext } from 'react'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import LoginPage from './pages/LoginPage'
import AppShell from './layouts/AppShell'
import SessionWarningDialog from './components/SessionWarningDialog'


// ─── Persistence keys ──────────────────────────────────
const THEME_STORAGE_KEY = 'dataforgeai-theme'
const PROJECT_STORAGE_KEY = 'dataforgeai-project-id'

function getInitialTheme(): 'dark' | 'light' {
  if (typeof window === 'undefined') return 'dark'
  const stored = localStorage.getItem(THEME_STORAGE_KEY)
  if (stored === 'light' || stored === 'dark') return stored
  if (window.matchMedia?.('(prefers-color-scheme: light)').matches) return 'light'
  return 'dark'
}

// ─── App-level UI state (non-auth) ───────────────────────

type AppContextType = {
  currentPage: string
  setCurrentPage: (p: string, state?: unknown) => void
  pageState: unknown
  sidebarOpen: boolean
  setSidebarOpen: (o: boolean) => void
  theme: 'dark' | 'light'
  toggleTheme: () => void
  selectedProjectId: string | null
  setSelectedProjectId: (id: string) => void
}

export const AppContext = createContext<AppContextType>({} as AppContextType)
export const useApp = () => useContext(AppContext)

function AppRouter() {
  const {
    isAuthenticated, isLoading,
    sessionWarning, sessionRemainingSeconds,
    extendSession, isExtendingSession, logout,
  } = useAuth()

  if (isLoading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-[#0a0f1a]">
        <div className="flex flex-col items-center gap-4">
          <img src="/logos/DataForge-AppIcon.png" alt="DataForgeAI" className="w-16 h-16 rounded-2xl animate-pulse" />
          <p className="text-sm text-white/40">Loading DataForgeAI...</p>
        </div>
      </div>
    )
  }

  if (!isAuthenticated) return <LoginPage />

  return (
    <>
      <AppShell />
      <SessionWarningDialog
        open={sessionWarning}
        remainingSeconds={sessionRemainingSeconds}
        isExtending={isExtendingSession}
        onExtend={extendSession}
        onLogout={logout}
      />
    </>
  )
}

export default function App() {
  const [currentPage, setCurrentPageRaw] = useState('dashboard')
  const [pageState, setPageState] = useState<unknown>(null)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [theme, setTheme] = useState<'dark' | 'light'>(getInitialTheme)
  const [selectedProjectId, setSelectedProjectIdRaw] = useState<string | null>(
    () => localStorage.getItem(PROJECT_STORAGE_KEY),
  )

  const setSelectedProjectId = (id: string) => {
    setSelectedProjectIdRaw(id)
    localStorage.setItem(PROJECT_STORAGE_KEY, id)
  }

  const setCurrentPage = (p: string, state?: unknown) => {
    setCurrentPageRaw(p)
    setPageState(state ?? null)
  }

  // Apply theme class on mount and every change, persist to localStorage
  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    localStorage.setItem(THEME_STORAGE_KEY, theme)
  }, [theme])

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'))
  }

  return (
    <AuthProvider>
      <AppContext.Provider value={{
        currentPage, setCurrentPage, pageState,
        sidebarOpen, setSidebarOpen,
        theme, toggleTheme,
        selectedProjectId, setSelectedProjectId,
      }}>
        <AppRouter />
      </AppContext.Provider>
    </AuthProvider>
  )
}
