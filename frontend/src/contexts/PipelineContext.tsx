import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react'
import type { PipelineStageId, SubActivityId } from '../lib/pipeline-types'
import { getDefaultSubActivity } from '../lib/pipeline-types'

// ─── State Shape ──────────────────────────────────────────────

export interface PipelineState {
  projectId: string | null
  erpSystemId: string | null
  waveId: string | null
  erpModuleId: string | null
  entityTypeId: string | null
  subEntityTypeId: string | null
  loadMethod: string | null
  activeStage: PipelineStageId
  activeSubActivity: SubActivityId
}

interface PipelineContextType extends PipelineState {
  setProjectId: (id: string | null) => void
  setErpSystemId: (id: string | null) => void
  setWaveId: (id: string | null) => void
  setErpModuleId: (id: string | null) => void
  setEntityTypeId: (id: string | null) => void
  setSubEntityTypeId: (id: string | null) => void
  setLoadMethod: (m: string | null) => void
  setActiveStage: (stage: PipelineStageId) => void
  setActiveSubActivity: (sub: SubActivityId) => void
}

const PipelineContext = createContext<PipelineContextType | null>(null)

// ─── Persistence ──────────────────────────────────────────────

const STORAGE_KEY = 'dataforgeai-pipeline-context'

interface PersistedState {
  projectId: string | null
  erpSystemId: string | null
  waveId: string | null
  erpModuleId: string | null
  entityTypeId: string | null
  subEntityTypeId: string | null
  loadMethod: string | null
  activeStage: PipelineStageId
  activeSubActivity: SubActivityId
}

function loadPersistedState(): Partial<PersistedState> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
  } catch { /* ignore */ }
  return {}
}

function persistState(state: PersistedState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch { /* ignore */ }
}

// ─── Provider ─────────────────────────────────────────────────

interface PipelineProviderProps {
  children: ReactNode
  initialProjectId?: string | null
}

export function PipelineProvider({ children, initialProjectId }: PipelineProviderProps) {
  const saved = loadPersistedState()

  const [projectId, setProjectIdRaw] = useState<string | null>(saved.projectId ?? initialProjectId ?? null)
  const [erpSystemId, setErpSystemIdRaw] = useState<string | null>(saved.erpSystemId ?? null)
  const [waveId, setWaveIdRaw] = useState<string | null>(saved.waveId ?? null)
  const [erpModuleId, setErpModuleIdRaw] = useState<string | null>(saved.erpModuleId ?? null)
  const [entityTypeId, setEntityTypeIdRaw] = useState<string | null>(saved.entityTypeId ?? null)
  const [subEntityTypeId, setSubEntityTypeIdRaw] = useState<string | null>(saved.subEntityTypeId ?? null)
  const [loadMethod, setLoadMethodRaw] = useState<string | null>(saved.loadMethod ?? null)
  const [activeStage, setActiveStageRaw] = useState<PipelineStageId>(saved.activeStage ?? 'acquire')
  const [activeSubActivity, setActiveSubActivityRaw] = useState<SubActivityId>(saved.activeSubActivity ?? 'file-management')

  // Persist on every state change
  useEffect(() => {
    persistState({
      projectId, erpSystemId, waveId, erpModuleId, entityTypeId,
      subEntityTypeId, loadMethod, activeStage, activeSubActivity,
    })
  }, [projectId, erpSystemId, waveId, erpModuleId, entityTypeId, subEntityTypeId, loadMethod, activeStage, activeSubActivity])

  // ── Cascading setters ──

  const setProjectId = useCallback((id: string | null) => {
    setProjectIdRaw(id)
    setErpSystemIdRaw(null)
    setWaveIdRaw(null)
    setErpModuleIdRaw(null)
    setEntityTypeIdRaw(null)
    setSubEntityTypeIdRaw(null)
    setLoadMethodRaw(null)
  }, [])

  const setErpSystemId = useCallback((id: string | null) => {
    setErpSystemIdRaw(id)
    setWaveIdRaw(null)
    setErpModuleIdRaw(null)
    setEntityTypeIdRaw(null)
    setSubEntityTypeIdRaw(null)
    setLoadMethodRaw(null)
  }, [])

  const setWaveId = useCallback((id: string | null) => {
    setWaveIdRaw(id)
    setErpModuleIdRaw(null)
    setEntityTypeIdRaw(null)
    setSubEntityTypeIdRaw(null)
    setLoadMethodRaw(null)
  }, [])

  const setErpModuleId = useCallback((id: string | null) => {
    setErpModuleIdRaw(id)
    setEntityTypeIdRaw(null)
    setSubEntityTypeIdRaw(null)
    setLoadMethodRaw(null)
  }, [])

  const setEntityTypeId = useCallback((id: string | null) => {
    setEntityTypeIdRaw(id)
    setSubEntityTypeIdRaw(null)
    setLoadMethodRaw(null)
  }, [])

  const setSubEntityTypeId = useCallback((id: string | null) => {
    setSubEntityTypeIdRaw(id)
  }, [])

  const setLoadMethod = useCallback((m: string | null) => {
    setLoadMethodRaw(m)
  }, [])

  const setActiveStage = useCallback((stage: PipelineStageId) => {
    setActiveStageRaw(stage)
    setActiveSubActivityRaw(getDefaultSubActivity(stage))
  }, [])

  const setActiveSubActivity = useCallback((sub: SubActivityId) => {
    setActiveSubActivityRaw(sub)
  }, [])

  return (
    <PipelineContext.Provider
      value={{
        projectId, erpSystemId, waveId, erpModuleId, entityTypeId,
        subEntityTypeId, loadMethod, activeStage, activeSubActivity,
        setProjectId, setErpSystemId, setWaveId, setErpModuleId, setEntityTypeId,
        setSubEntityTypeId, setLoadMethod, setActiveStage, setActiveSubActivity,
      }}
    >
      {children}
    </PipelineContext.Provider>
  )
}

// ─── Hook ─────────────────────────────────────────────────────

export function usePipeline() {
  const ctx = useContext(PipelineContext)
  if (!ctx) throw new Error('usePipeline must be used within PipelineProvider')
  return ctx
}

/** Optional hook that returns null when outside PipelineProvider (no throw) */
export function usePipelineOptional() {
  return useContext(PipelineContext)
}
