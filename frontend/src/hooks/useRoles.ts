import { useState, useEffect, useCallback } from 'react'
import { rolesApi, ApiError } from '../lib/api'
import type {
  RoleResponse, RoleCreate, RoleUpdate, RoleStatistics,
  RoleAssignmentResponse, RoleAssignmentCreate,
  BulkRoleAssign, BulkRoleRevoke, RoleActivities,
} from '../lib/types'

interface UseRolesOptions {
  page?: number
  pageSize?: number
  autoFetch?: boolean
}

export function useRoles(opts: UseRolesOptions = {}) {
  const { page = 1, pageSize = 50, autoFetch = true } = opts
  const [roles, setRoles] = useState<RoleResponse[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [stats, setStats] = useState<RoleStatistics | null>(null)

  const fetchRoles = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await rolesApi.list({ page, page_size: pageSize })
      setRoles(res.items)
      setTotal(res.total)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load roles')
    } finally {
      setLoading(false)
    }
  }, [page, pageSize])

  const fetchStats = useCallback(async () => {
    try {
      const s = await rolesApi.statistics()
      setStats(s)
    } catch {}
  }, [])

  useEffect(() => {
    if (autoFetch) {
      fetchRoles()
      fetchStats()
    }
  }, [fetchRoles, fetchStats, autoFetch])

  const createRole = async (data: RoleCreate): Promise<RoleResponse> => {
    const role = await rolesApi.create(data)
    await fetchRoles()
    await fetchStats()
    return role
  }

  const updateRole = async (roleId: string, data: RoleUpdate): Promise<RoleResponse> => {
    const role = await rolesApi.update(roleId, data)
    await fetchRoles()
    return role
  }

  const deleteRole = async (roleId: string): Promise<void> => {
    await rolesApi.delete(roleId)
    await fetchRoles()
    await fetchStats()
  }

  const getRole = async (roleId: string): Promise<RoleResponse> => {
    return rolesApi.get(roleId)
  }

  const getRoleActivities = async (roleId: string): Promise<RoleActivities> => {
    return rolesApi.getActivities(roleId)
  }

  const getSignOffRoles = async (scope: string): Promise<RoleResponse[]> => {
    return rolesApi.getSignOffAuthority(scope)
  }

  return {
    roles, total, loading, error, stats,
    fetchRoles, fetchStats,
    createRole, updateRole, deleteRole, getRole,
    getRoleActivities, getSignOffRoles,
  }
}

// ─── Role Assignments Hook ─────────────────────────────

interface UseRoleAssignmentsOptions {
  userId?: string
  roleId?: string
  autoFetch?: boolean
}

export function useRoleAssignments(opts: UseRoleAssignmentsOptions = {}) {
  const { userId, roleId, autoFetch = false } = opts
  const [assignments, setAssignments] = useState<RoleAssignmentResponse[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchAssignments = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await rolesApi.listAssignments({
        user_id: userId, role_id: roleId, page_size: 200,
      })
      setAssignments(res.items)
      setTotal(res.total)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load assignments')
    } finally {
      setLoading(false)
    }
  }, [userId, roleId])

  useEffect(() => {
    if (autoFetch && (userId || roleId)) fetchAssignments()
  }, [fetchAssignments, autoFetch, userId, roleId])

  const assignRole = async (data: RoleAssignmentCreate): Promise<RoleAssignmentResponse> => {
    const a = await rolesApi.assignRole(data)
    await fetchAssignments()
    return a
  }

  const revokeAssignment = async (assignmentId: string): Promise<void> => {
    await rolesApi.revokeAssignment(assignmentId)
    await fetchAssignments()
  }

  const bulkAssign = async (data: BulkRoleAssign): Promise<void> => {
    await rolesApi.bulkAssign(data)
    await fetchAssignments()
  }

  const bulkRevoke = async (data: BulkRoleRevoke): Promise<void> => {
    await rolesApi.bulkRevoke(data)
    await fetchAssignments()
  }

  return {
    assignments, total, loading, error,
    fetchAssignments,
    assignRole, revokeAssignment, bulkAssign, bulkRevoke,
  }
}
