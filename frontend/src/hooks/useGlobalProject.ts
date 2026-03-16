import { useEffect } from 'react'
import { useApp } from '../App'
import { useProjects } from './useProjectData'

/**
 * Shared hook for global project selection.
 * Wraps AppContext's selectedProjectId + useProjects() into a single ergonomic hook.
 *
 * - Validates stored projectId against actual project list
 * - Auto-selects first project if stored ID is stale or empty
 * - Returns projectId, setProjectId, current project object, and projects list
 */
export function useGlobalProject() {
  const { selectedProjectId, setSelectedProjectId } = useApp()
  const { data: projectsData, isLoading } = useProjects()
  const projects = projectsData?.items ?? []

  // Auto-select first project if stored ID is empty or not in the project list
  useEffect(() => {
    if (isLoading || projects.length === 0) return
    if (!selectedProjectId || !projects.some((p) => p.id === selectedProjectId)) {
      setSelectedProjectId(projects[0].id)
    }
  }, [isLoading, projects, selectedProjectId, setSelectedProjectId])

  const project = projects.find((p) => p.id === selectedProjectId) ?? null

  return {
    projectId: selectedProjectId ?? '',
    setProjectId: setSelectedProjectId,
    project,
    projects,
    isLoading,
  }
}
