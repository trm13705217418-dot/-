// 管理员状态管理
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { httpClient } from '@/utils/http'
import { API_CONFIG } from '@/config/api'
import type { SystemOverview, UserManagement, UserWithStats } from '@/types'

export const useAdminStore = defineStore('admin', () => {
  // 状态
  const systemOverview = ref<SystemOverview | null>(null)
  const userManagement = ref<UserManagement | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // 计算属性
  const totalUsers = computed(() => systemOverview.value?.users.total || 0)
  const activeUsers = computed(() => systemOverview.value?.users.active || 0)
  const totalConversations = computed(() => systemOverview.value?.conversations.total || 0)
  const totalMessages = computed(() => systemOverview.value?.messages.total || 0)
  const systemHealthy = computed(() => {
    // 简单的健康状态判断
    return systemOverview.value?.users.active_rate > 50
  })

  // 动作
  const fetchSystemOverview = async (): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.get<{ data: SystemOverview }>(
        API_CONFIG.ENDPOINTS.ADMIN.OVERVIEW
      )

      systemOverview.value = response.data
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取系统概览失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchUserManagement = async (params?: {
    page?: number
    per_page?: number
    search?: string
    role?: string
    status?: string
  }): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const queryParams = new URLSearchParams()
      if (params?.page) queryParams.append('page', params.page.toString())
      if (params?.per_page) queryParams.append('per_page', params.per_page.toString())
      if (params?.search) queryParams.append('search', params.search)
      if (params?.role) queryParams.append('role', params.role)
      if (params?.status) queryParams.append('status', params.status)

      const url = `${API_CONFIG.ENDPOINTS.ADMIN.USERS}?${queryParams.toString()}`
      const response = await httpClient.get<{ data: UserManagement }>(url)

      userManagement.value = response.data
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取用户管理数据失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const updateUserStatus = async (userId: number, isActive: boolean): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.put<{ data: any }>(
        `${API_CONFIG.ENDPOINTS.ADMIN.USER_STATUS}/${userId}/status`,
        { is_active: isActive }
      )

      // 更新本地用户状态
      if (userManagement.value?.users) {
        const user = userManagement.value.users.find(u => u.id === userId)
        if (user) {
          user.is_active = isActive
        }
      }

      console.log('User status updated successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '更新用户状态失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const updateUserRole = async (userId: number, role: string): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.put<{ data: any }>(
        `${API_CONFIG.ENDPOINTS.ADMIN.USER_ROLE}/${userId}/role`,
        { role }
      )

      // 更新本地用户角色
      if (userManagement.value?.users) {
        const user = userManagement.value.users.find(u => u.id === userId)
        if (user) {
          user.role = role as any
        }
      }

      console.log('User role updated successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '更新用户角色失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchContentManagement = async (contentType: 'conversations' | 'messages' | 'feedback', params?: {
    page?: number
    per_page?: number
  }): Promise<any> => {
    loading.value = true
    error.value = null

    try {
      const queryParams = new URLSearchParams()
      if (params?.page) queryParams.append('page', params.page.toString())
      if (params?.per_page) queryParams.append('per_page', params.per_page.toString())

      const url = `${API_CONFIG.ENDPOINTS.ADMIN.CONTENT}/${contentType}?${queryParams.toString()}`
      const response = await httpClient.get<{ data: any }>(url)

      return response.data
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取内容管理数据失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchSystemHealth = async (): Promise<any> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.get<{ data: any }>(
        API_CONFIG.ENDPOINTS.ADMIN.HEALTH
      )

      return response.data
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取系统健康状态失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchActivityStats = async (days?: number): Promise<any> => {
    loading.value = true
    error.value = null

    try {
      const queryParams = new URLSearchParams()
      if (days) queryParams.append('days', days.toString())

      const url = `${API_CONFIG.ENDPOINTS.ADMIN.ACTIVITY}?${queryParams.toString()}`
      const response = await httpClient.get<{ data: any }>(url)

      return response.data
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取活动统计失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  // 搜索用户
  const searchUsers = (query: string): UserWithStats[] => {
    if (!userManagement.value?.users || !query.trim()) {
      return userManagement.value?.users || []
    }

    const lowerQuery = query.toLowerCase()
    return userManagement.value.users.filter(user =>
      user.username.toLowerCase().includes(lowerQuery) ||
      user.email.toLowerCase().includes(lowerQuery) ||
      (user.nickname && user.nickname.toLowerCase().includes(lowerQuery))
    )
  }

  // 按角色筛选用户
  const filterUsersByRole = (role: string): UserWithStats[] => {
    if (!userManagement.value?.users || role === 'all') {
      return userManagement.value?.users || []
    }

    return userManagement.value.users.filter(user => {
      if (role === 'admin') {
        return user.role === 'ADMIN' || user.role === 'SUPER_ADMIN'
      }
      return user.role === role.toUpperCase()
    })
  }

  // 按状态筛选用户
  const filterUsersByStatus = (status: string): UserWithStats[] => {
    if (!userManagement.value?.users || status === 'all') {
      return userManagement.value?.users || []
    }

    return userManagement.value.users.filter(user => {
      if (status === 'active') {
        return user.is_active
      } else if (status === 'inactive') {
        return !user.is_active
      }
      return true
    })
  }

  const clearError = (): void => {
    error.value = null
  }

  const refreshData = async (): Promise<void> => {
    await Promise.all([
      fetchSystemOverview(),
      fetchUserManagement()
    ])
  }

  return {
    // 状态
    systemOverview,
    userManagement,
    loading,
    error,

    // 计算属性
    totalUsers,
    activeUsers,
    totalConversations,
    totalMessages,
    systemHealthy,

    // 动作
    fetchSystemOverview,
    fetchUserManagement,
    updateUserStatus,
    updateUserRole,
    fetchContentManagement,
    fetchSystemHealth,
    fetchActivityStats,
    searchUsers,
    filterUsersByRole,
    filterUsersByStatus,
    clearError,
    refreshData
  }
})

// 导出类型
export type AdminStore = ReturnType<typeof useAdminStore>