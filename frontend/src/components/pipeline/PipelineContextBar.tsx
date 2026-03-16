import { ChevronRight } from 'lucide-react'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { useMemo, useEffect } from 'react'
import { usePipelineContext } from '../../hooks/usePipelineContext'
import { useProjects, useProjectERPSystems, useWaves } from '../../hooks/useProjectData'
import { useERPModuleList } from '../../hooks/useERPModules'
import { useEntityTypeList, useEntityTypeChildren } from '../../hooks/useEntityTypes'
import { useWaveEntities } from '../../hooks/useWaveScope'

function Chevron() {
  return <ChevronRight className="w-3.5 h-3.5 text-muted-foreground/50 flex-shrink-0" />
}

export default function PipelineContextBar() {
  const {
    projectId, erpSystemId, waveId, erpModuleId, entityTypeId, subEntityTypeId, loadMethod,
    setProjectId, setErpSystemId, setWaveId, setErpModuleId, setEntityTypeId, setSubEntityTypeId, setLoadMethod,
  } = usePipelineContext()

  // ── Data queries ──
  const { data: projectsData } = useProjects()
  const projects = projectsData?.items ?? []

  const { data: erpSystems } = useProjectERPSystems(projectId || undefined)

  const { data: wavesData } = useWaves(projectId ? { project_id: projectId } : {})
  const waves = wavesData?.items ?? []

  const { data: modulesData } = useERPModuleList(
    erpSystemId ? { erp_system_id: erpSystemId, is_active: true } : {},
    { enabled: !!erpSystemId }
  )

  // Fetch wave entity assignments to scope modules dropdown
  const { data: waveEntitiesData } = useWaveEntities(waveId || '')

  // Filter modules to only those that have entities assigned to the selected wave
  const modules = useMemo(() => {
    const allModules = modulesData?.items ?? []
    if (!waveId || !waveEntitiesData?.items?.length) return allModules
    const assignedModuleIds = new Set(
      waveEntitiesData.items
        .map((e) => e.erp_module_id)
        .filter(Boolean)
    )
    if (assignedModuleIds.size === 0) return allModules
    return allModules.filter((m) => assignedModuleIds.has(m.id))
  }, [modulesData, waveEntitiesData, waveId])

  const { data: entitiesData } = useEntityTypeList(
    erpModuleId ? { erp_module_id: erpModuleId, level: 1 } : {},
    { enabled: !!erpModuleId }
  )
  const entities = entitiesData?.items ?? []

  const { data: childrenData } = useEntityTypeChildren(entityTypeId || null)
  const subEntities = childrenData ?? []

  // ── Validate persisted IDs against fetched data ──
  // If a saved waveId no longer exists in the waves list, reset it
  useEffect(() => {
    if (waveId && waves.length > 0 && !waves.some((w) => w.id === waveId)) {
      setWaveId(null)
    }
  }, [waveId, waves, setWaveId])

  // If a saved projectId no longer exists, reset it
  useEffect(() => {
    if (projectId && projects.length > 0 && !projects.some((p) => p.id === projectId)) {
      setProjectId(null)
    }
  }, [projectId, projects, setProjectId])

  // If a saved erpSystemId no longer exists, reset it
  useEffect(() => {
    if (erpSystemId && erpSystems && erpSystems.length > 0 && !erpSystems.some((e) => e.erp_system_id === erpSystemId)) {
      setErpSystemId(null)
    }
  }, [erpSystemId, erpSystems, setErpSystemId])

  // If a saved erpModuleId no longer exists, reset it
  useEffect(() => {
    if (erpModuleId && modules.length > 0 && !modules.some((m) => m.id === erpModuleId)) {
      setErpModuleId(null)
    }
  }, [erpModuleId, modules, setErpModuleId])

  // If a saved entityTypeId no longer exists, reset it
  useEffect(() => {
    if (entityTypeId && entities.length > 0 && !entities.some((e) => e.id === entityTypeId)) {
      setEntityTypeId(null)
    }
  }, [entityTypeId, entities, setEntityTypeId])

  // Derive load methods from selected entity
  const selectedEntity = entities.find((e) => e.id === entityTypeId)
  const loadMethods = selectedEntity?.supported_load_methods?.length
    ? selectedEntity.supported_load_methods
    : selectedEntity ? ['REST', 'FBDI'] : []

  return (
    <div className="bg-card border-b border-border px-4 py-2 flex items-center gap-1.5 flex-wrap flex-shrink-0">
      {/* Project */}
      <Select value={projectId || ''} onValueChange={setProjectId}>
        <SelectTrigger className="h-8 w-[180px] text-xs">
          <SelectValue placeholder="Select project..." />
        </SelectTrigger>
        <SelectContent>
          {projects.filter((p) => p.id).map((p) => (
            <SelectItem key={p.id} value={p.id} className="text-xs">
              {p.project_name ?? p.project_code}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* ERP System */}
      <Select
        value={erpSystemId || ''}
        onValueChange={setErpSystemId}
        disabled={!projectId}
      >
        <SelectTrigger className="h-8 w-[160px] text-xs">
          <SelectValue placeholder="ERP System..." />
        </SelectTrigger>
        <SelectContent>
          {(erpSystems ?? []).filter((e) => e.erp_system_id).map((e) => (
            <SelectItem key={e.erp_system_id} value={e.erp_system_id} className="text-xs">
              {e.system_name ?? e.system_code}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* Wave */}
      <Select
        value={waveId || ''}
        onValueChange={setWaveId}
        disabled={!projectId}
      >
        <SelectTrigger className="h-8 w-[150px] text-xs">
          <SelectValue placeholder="Wave..." />
        </SelectTrigger>
        <SelectContent>
          {waves.filter((w) => w.id).map((w) => (
            <SelectItem key={w.id} value={w.id} className="text-xs">
              {w.wave_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* Module */}
      <Select
        value={erpModuleId || ''}
        onValueChange={setErpModuleId}
        disabled={!erpSystemId}
      >
        <SelectTrigger className="h-8 w-[160px] text-xs">
          <SelectValue placeholder="Module..." />
        </SelectTrigger>
        <SelectContent>
          {modules.filter((m) => m.id).map((m) => (
            <SelectItem key={m.id} value={m.id} className="text-xs">
              {m.module_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* Entity */}
      <Select
        value={entityTypeId || ''}
        onValueChange={setEntityTypeId}
        disabled={!erpModuleId}
      >
        <SelectTrigger className="h-8 w-[160px] text-xs">
          <SelectValue placeholder="Entity..." />
        </SelectTrigger>
        <SelectContent>
          {entities.filter((e) => e.id).map((e) => (
            <SelectItem key={e.id} value={e.id} className="text-xs">
              {e.entity_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* Sub-Entity */}
      <Select
        value={subEntityTypeId || ''}
        onValueChange={setSubEntityTypeId}
        disabled={!entityTypeId || subEntities.length === 0}
      >
        <SelectTrigger className="h-8 w-[150px] text-xs">
          <SelectValue placeholder={subEntities.length === 0 ? 'No sub-entities' : 'Sub-entity...'} />
        </SelectTrigger>
        <SelectContent>
          {subEntities.filter((s) => s.id).map((s) => (
            <SelectItem key={s.id} value={s.id} className="text-xs">
              {s.entity_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Chevron />

      {/* Load Method */}
      <Select
        value={loadMethod || ''}
        onValueChange={setLoadMethod}
        disabled={!entityTypeId || loadMethods.length === 0}
      >
        <SelectTrigger className="h-8 w-[120px] text-xs">
          <SelectValue placeholder="Load method..." />
        </SelectTrigger>
        <SelectContent>
          {loadMethods.filter(Boolean).map((m) => (
            <SelectItem key={m} value={m} className="text-xs">
              {m}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
