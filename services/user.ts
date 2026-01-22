// 用户API服务
import httpService from './http'
import { API_CONFIG } from '@/config/api'
import type { 
  User, 
  UserPreferences,
  ApiResponse 
} from '@/types'

export class UserService {
  /**
   * 获取用户资料
   */
  async getProfile(): Promise<{ user: User }> {
    return httpService.get<{ user: User }>(
      API_CONFIG.ENDPOINTS.USERS.PROFILE,
      {
        retry: {
          retries: 2,
          retryDelay: 1000
        }
      }
    )
  }

  /**
   * 更新用户资料
   */
  async updateProfile(profileData: Partial<User>): Promise<{ user: User }> {
    return httpService.put<{ user: User }>(
      API_CONFIG.ENDPOINTS.USERS.UPDATE_PROFILE,
      profileData
    )
  }

  /**
   * 上传头像
   */
  async uploadAvatar(file: File): Promise<{ avatar_url: string }> {
    return httpService.upload<{ avatar_url: string }>(
      '/users/avatar',
      file
    )
  }

  /**
   * 删除头像
   */
  async deleteAvatar(): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>('/users/avatar')
  }

  /**
   * 获取用户偏好设置
   */
  async getPreferences(): Promise<{ preferences: UserPreferences }> {
    return httpService.get<{ preferences: UserPreferences }>(
      API_CONFIG.ENDPOINTS.USERS.PREFERENCES
    )
  }

  /**
   * 更新用户偏好设置
   */
  async updatePreferences(preferences: Partial<UserPreferences>): Promise<{ preferences: UserPreferences }> {
    return httpService.put<{ preferences: UserPreferences }>(
      API_CONFIG.ENDPOINTS.USERS.PREFERENCES,
      preferences
    )
  }

  /**
   * 获取用户统计信息
   */
  async getUserStats(): Promise<{
    conversations_count: number
    messages_count: number
    total_words: number
    active_days: number
    last_active: string
    join_date: string
  }> {
    return httpService.get('/users/stats')
  }

  /**
   * 获取用户活动历史
   */
  async getActivityHistory(params?: {
    page?: number
    limit?: number
    type?: string
    start_date?: string
    end_date?: string
  }): Promise<{
    activities: Array<{
      id: number
      type: string
      description: string
      metadata: any
      created_at: string
    }>
    pagination: {
      page: number
      pages: number
      total: number
    }
  }> {
    return httpService.get('/users/activity', { params })
  }

  /**
   * 删除用户账户
   */
  async deleteAccount(password: string, reason?: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      '/users/delete-account',
      {
        password,
        reason
      }
    )
  }

  /**
   * 导出用户数据
   */
  async exportUserData(format: 'json' | 'csv' = 'json'): Promise<void> {
    await httpService.download(
      '/users/export',
      `user-data.${format}`,
      {
        params: { format }
      }
    )
  }

  /**
   * 获取隐私设置
   */
  async getPrivacySettings(): Promise<{
    data_collection: boolean
    analytics: boolean
    marketing_emails: boolean
    product_updates: boolean
    data_retention_days: number
  }> {
    return httpService.get('/users/privacy')
  }

  /**
   * 更新隐私设置
   */
  async updatePrivacySettings(settings: {
    data_collection?: boolean
    analytics?: boolean
    marketing_emails?: boolean
    product_updates?: boolean
    data_retention_days?: number
  }): Promise<ApiResponse> {
    return httpService.put<ApiResponse>('/users/privacy', settings)
  }

  /**
   * 获取通知设置
   */
  async getNotificationSettings(): Promise<{
    email_notifications: boolean
    push_notifications: boolean
    sms_notifications: boolean
    notification_types: {
      new_features: boolean
      security_alerts: boolean
      system_updates: boolean
      conversation_reminders: boolean
    }
  }> {
    return httpService.get('/users/notifications')
  }

  /**
   * 更新通知设置
   */
  async updateNotificationSettings(settings: {
    email_notifications?: boolean
    push_notifications?: boolean
    sms_notifications?: boolean
    notification_types?: {
      new_features?: boolean
      security_alerts?: boolean
      system_updates?: boolean
      conversation_reminders?: boolean
    }
  }): Promise<ApiResponse> {
    return httpService.put<ApiResponse>('/users/notifications', settings)
  }

  /**
   * 获取用户订阅信息
   */
  async getSubscription(): Promise<{
    plan: string
    status: string
    expires_at: string | null
    features: string[]
    usage: {
      messages_used: number
      messages_limit: number
      storage_used: number
      storage_limit: number
    }
  }> {
    return httpService.get('/users/subscription')
  }

  /**
   * 更新订阅计划
   */
  async updateSubscription(planId: string): Promise<{
    subscription: any
    payment_url?: string
  }> {
    return httpService.post('/users/subscription', {
      plan_id: planId
    })
  }

  /**
   * 取消订阅
   */
  async cancelSubscription(reason?: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>('/users/subscription/cancel', {
      reason
    })
  }

  /**
   * 获取账单历史
   */
  async getBillingHistory(params?: {
    page?: number
    limit?: number
  }): Promise<{
    invoices: Array<{
      id: string
      amount: number
      currency: string
      status: string
      created_at: string
      download_url: string
    }>
    pagination: {
      page: number
      pages: number
      total: number
    }
  }> {
    return httpService.get('/users/billing', { params })
  }

  /**
   * 下载发票
   */
  async downloadInvoice(invoiceId: string): Promise<void> {
    await httpService.download(
      `/users/billing/${invoiceId}/download`,
      `invoice-${invoiceId}.pdf`
    )
  }

  /**
   * 获取API密钥
   */
  async getApiKeys(): Promise<{
    keys: Array<{
      id: string
      name: string
      key: string
      created_at: string
      last_used: string | null
      permissions: string[]
    }>
  }> {
    return httpService.get('/users/api-keys')
  }

  /**
   * 创建API密钥
   */
  async createApiKey(name: string, permissions: string[]): Promise<{
    key: {
      id: string
      name: string
      key: string
      permissions: string[]
    }
  }> {
    return httpService.post('/users/api-keys', {
      name,
      permissions
    })
  }

  /**
   * 删除API密钥
   */
  async deleteApiKey(keyId: string): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(`/users/api-keys/${keyId}`)
  }

  /**
   * 获取登录设备列表
   */
  async getDevices(): Promise<{
    devices: Array<{
      id: string
      name: string
      type: string
      os: string
      browser: string
      ip_address: string
      location: string
      last_active: string
      current: boolean
    }>
  }> {
    return httpService.get('/users/devices')
  }

  /**
   * 撤销设备访问
   */
  async revokeDevice(deviceId: string): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(`/users/devices/${deviceId}`)
  }

  /**
   * 撤销所有其他设备
   */
  async revokeAllOtherDevices(): Promise<ApiResponse> {
    return httpService.post<ApiResponse>('/users/devices/revoke-others')
  }
}

// 创建单例实例
const userService = new UserService()

export default userService