// 认证状态管理
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authService, httpService } from '@/services'
import { API_CONFIG } from '@/config/api'
import type { User, LoginRequest, RegisterRequest, AuthResponse } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  // 状态
  const token = ref<string | null>(localStorage.getItem('access_token'))
  const refreshToken = ref<string | null>(localStorage.getItem('refresh_token'))
  const user = ref<User | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // 计算属性
  const isAuthenticated = computed(() => !!token.value && !!user.value)
  const isAdmin = computed(() => {
    return user.value?.role === 'ADMIN' || user.value?.role === 'SUPER_ADMIN'
  })

  // 动作
  const login = async (credentials: LoginRequest): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await authService.login(credentials)

      // 保存tokens
      token.value = response.access_token
      refreshToken.value = response.refresh_token
      user.value = response.user

      // 持久化存储
      localStorage.setItem('access_token', response.access_token)
      localStorage.setItem('refresh_token', response.refresh_token)

      console.log('Login successful:', response.message)
    } catch (err: any) {
      error.value = err.response?.data?.error || '登录失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const register = async (userData: RegisterRequest): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await authService.register(userData)

      // 注册成功后自动登录
      token.value = response.access_token
      refreshToken.value = response.refresh_token
      user.value = response.user

      // 持久化存储
      localStorage.setItem('access_token', response.access_token)
      localStorage.setItem('refresh_token', response.refresh_token)

      console.log('Registration successful:', response.message)
    } catch (err: any) {
      error.value = err.response?.data?.error || '注册失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const logout = async (): Promise<void> => {
    loading.value = true

    try {
      // 调用后端登出API
      if (token.value) {
        await authService.logout()
      }
    } catch (err) {
      console.warn('Logout API call failed:', err)
    } finally {
      // 清除本地状态
      token.value = null
      refreshToken.value = null
      user.value = null

      // 清除持久化存储
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')

      loading.value = false
    }
  }

  const refreshTokens = async (): Promise<void> => {
    if (!refreshToken.value) {
      throw new Error('No refresh token available')
    }

    try {
      const response = await httpService.post<AuthResponse>(
        API_CONFIG.ENDPOINTS.AUTH.REFRESH,
        {},
        {
          headers: {
            Authorization: `Bearer ${refreshToken.value}`
          }
        }
      )

      // 更新tokens
      token.value = response.access_token
      refreshToken.value = response.refresh_token

      // 持久化存储
      localStorage.setItem('access_token', response.access_token)
      localStorage.setItem('refresh_token', response.refresh_token)

      console.log('Token refresh successful')
    } catch (err) {
      // 刷新失败，清除所有认证信息
      await logout()
      throw err
    }
  }

  const fetchUser = async (): Promise<void> => {
    if (!token.value) {
      throw new Error('No access token available')
    }

    loading.value = true
    error.value = null

    try {
      const response = await authService.getCurrentUser()
      user.value = response.user
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取用户信息失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const updateProfile = async (profileData: Partial<User>): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpService.put<{ user: User }>(
        API_CONFIG.ENDPOINTS.USERS.UPDATE_PROFILE,
        profileData
      )

      user.value = response.user
      console.log('Profile updated successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '更新资料失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const changePassword = async (oldPassword: string, newPassword: string): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      await httpService.post(
        API_CONFIG.ENDPOINTS.AUTH.CHANGE_PASSWORD,
        {
          old_password: oldPassword,
          new_password: newPassword
        }
      )

      console.log('Password changed successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '修改密码失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const revokeAllTokens = async (): Promise<void> => {
    loading.value = true

    try {
      await httpService.post(API_CONFIG.ENDPOINTS.AUTH.REVOKE_ALL_TOKENS)
      
      // 清除本地状态
      await logout()
      
      console.log('All tokens revoked successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '撤销令牌失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  // 初始化时检查token有效性
  const initialize = async (): Promise<void> => {
    if (token.value && !user.value) {
      try {
        await fetchUser()
      } catch (err) {
        // 如果获取用户信息失败，清除无效的token
        await logout()
      }
    }
  }

  // 清除错误状态
  const clearError = (): void => {
    error.value = null
  }

  return {
    // 状态
    token,
    refreshToken,
    user,
    loading,
    error,

    // 计算属性
    isAuthenticated,
    isAdmin,

    // 动作
    login,
    register,
    logout,
    refreshTokens,
    fetchUser,
    updateProfile,
    changePassword,
    revokeAllTokens,
    initialize,
    clearError
  }
})

// 导出类型
export type AuthStore = ReturnType<typeof useAuthStore>