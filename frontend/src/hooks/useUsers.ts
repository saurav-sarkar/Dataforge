import { useState, useEffect, useCallback } from 'react'
import { usersApi, ApiError } from '../lib/api'
import type { UserResponse, UserWithRoles, UserCreate, UserUpdate, UserStatistics } from '../lib/types'

interface UseUsersOptions {
  page?: number
  pageSize?: number
  search?: string
  autoFetch?: boolean
}

export function useUsers(opts: UseUsersOptions = {}) {
  const { page = 1, pageSize = 20, search = '', autoFetch = true } = opts
  const [users, setUsers] = useState<UserResponse[]>([])
  const [total, setTotal] = useState(0)
  const [pages, setPages] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [stats, setStats] = useState<UserStatistics | null>(null)

  const fetchUsers = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await usersApi.list({ page, page_size: pageSize, search: search || undefined })
      setUsers(res.items)
      setTotal(res.total)
      setPages(res.pages)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load users')
    } finally {
      setLoading(false)
    }
  }, [page, pageSize, search])

  const fetchStats = useCallback(async () => {
    try {
      const s = await usersApi.statistics()
      setStats(s)
    } catch {}
  }, [])

  useEffect(() => {
    if (autoFetch) {
      fetchUsers()
      fetchStats()
    }
  }, [fetchUsers, fetchStats, autoFetch])

  const createUser = async (data: UserCreate): Promise<UserResponse> => {
    const user = await usersApi.create(data)
    await fetchUsers()
    await fetchStats()
    return user
  }

  const updateUser = async (userId: string, data: UserUpdate): Promise<UserResponse> => {
    const user = await usersApi.update(userId, data)
    await fetchUsers()
    return user
  }

  const deleteUser = async (userId: string): Promise<void> => {
    await usersApi.delete(userId)
    await fetchUsers()
    await fetchStats()
  }

  const activateUser = async (userId: string): Promise<void> => {
    await usersApi.activate(userId)
    await fetchUsers()
    await fetchStats()
  }

  const deactivateUser = async (userId: string): Promise<void> => {
    await usersApi.deactivate(userId)
    await fetchUsers()
    await fetchStats()
  }

  const getUserProfile = async (userId: string): Promise<UserWithRoles> => {
    return usersApi.profile(userId)
  }

  const changePassword = async (userId: string, currentPassword: string, newPassword: string): Promise<void> => {
    await usersApi.changePassword(userId, { current_password: currentPassword, new_password: newPassword })
  }

  return {
    users, total, pages, loading, error, stats,
    fetchUsers, fetchStats,
    createUser, updateUser, deleteUser,
    activateUser, deactivateUser,
    getUserProfile, changePassword,
  }
}
