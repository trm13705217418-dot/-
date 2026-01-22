// 管理员API服务
import httpService from './http'
import { API_CONFIG } from '@/config/api'
import type { 
  SystemOverview,
  UserWithStats,
  PaginatedResponse,
  ApiResponse 
} from '@/types'

export class AdminService {
  /**
   * 获取系统概览
   */
  async getSystemOverview(): Promise<SystemOverview> {
    return httpService.get<SystemOverview>(
      API_CONFIG.ENDPOINTS.ADMIN.OVERVIEW,
      {
        retry: {
          retries: 2,
          retryDelay: 1000
        }
      }
    )
  }

  /**
   * 获取用户管理数据
   */
  async getUserManagement(params?: {
    page?: number
    limit?: number
    search?: string
    role_filter?: string
    status_filter?: string
    sort_by?: string
    sort_order?: 'asc' | 'desc'
  }): Promise<PaginatedResponse<UserWithStats>> {
    return httpService.get<PaginatedResponse<UserWithStats>>(
      API_CONFIG.ENDPOINTS.ADMIN.USERS,
      { params }
    )
  }

  /**
   * 更新用户状态
   */
  async updateUserStatus(userId: number, status: 'active' | 'inactive' | 'banned'): Promise<ApiResponse> {
    return httpService.put<ApiResponse>(
      `${API_CONFIG.ENDPOINTS.ADMIN.USER_STATUS}/${userId}/status`,
      { status }
    )
  }

  /**
   * 更新用户角色
   */
  async updateUserRole(userId: number, role: 'USER' | 'ADMIN' | 'SUPER_ADMIN'): Promise<ApiResponse> {
    return httpService.put<ApiResponse>(
      `${API_CONFIG.ENDPOINTS.ADMIN.USER_ROLE}/${userId}/role`,
      { role }
    )
  }

  /**
   * 删除用户
   */
  async deleteUser(userId: number, reason?: string): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(
      `${API_CONFIG.ENDPOINTS.ADMIN.USERS}/${userId}`,
      {
        data: { reason }
      }
    )
  }

  /**
   * 批量操作用户
   */
  async batchUpdateUsers(userIds: number[], action: {
    type: 'status' | 'role' | 'delete'
    value?: string
    reason?: string
  }): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      `${API_CONFIG.ENDPOINTS.ADMIN.USERS}/batch`,
      {
        user_ids: userIds,
        action
      }
    )
  }

  /**
   * 获取用户详细信息
   */
  async getUserDetails(userId: number): Promise<{
    user: UserWithStats
    conversations: Array<{
      id: number
      title: string
      message_count: number
      created_at: string
      updated_at: string
    }>
    activity_log: Array<{
      id: number
      action: string
      details: string
      ip_address: string
      created_at: string
    }>
  }> {
    return httpService.get(`${API_CONFIG.ENDPOINTS.ADMIN.USERS}/${userId}/details`)
  }

  /**
   * 获取系统健康状态
   */
  async getSystemHealth(): Promise<{
    status: 'healthy' | 'warning' | 'critical'
    services: Array<{
      name: string
      status: 'up' | 'down' | 'degraded'
      response_time: number
      last_check: string
    }>
    metrics: {
      cpu_usage: number
      memory_usage: number
      disk_usage: number
      active_connections: number
    }
  }> {
    return httpService.get(API_CONFIG.ENDPOINTS.ADMIN.HEALTH)
  }

  /**
   * 获取系统活动统计
   */
  async getActivityStats(params?: {
    period?: 'hour' | 'day' | 'week' | 'month'
    start_date?: string
    end_date?: string
  }): Promise<{
    user_registrations: Array<{ date: string; count: number }>
    conversations_created: Array<{ date: string; count: number }>
    messages_sent: Array<{ date: string; count: number }>
    active_users: Array<{ date: string; count: number }>
  }> {
    return httpService.get(API_CONFIG.ENDPOINTS.ADMIN.ACTIVITY, { params })
  }

  /**
   * 获取内容管理数据
   */
  async getContentManagement(params?: {
    page?: number
    limit?: number
    type?: 'conversation' | 'message' | 'feedback'
    status?: 'pending' | 'approved' | 'rejected'
    reported?: boolean
  }): Promise<PaginatedResponse<{
    id: number
    type: string
    content: string
    user_id: number
    user_name: string
    status: string
    reports_count: number
    created_at: string
  }>> {
    return httpService.get(API_CONFIG.ENDPOINTS.ADMIN.CONTENT, { params })
  }

  /**
   * 审核内容
   */
  async moderateContent(contentId: number, action: 'approve' | 'reject' | 'delete', reason?: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      `/admin/content/${contentId}/moderate`,
      {
        action,
        reason
      }
    )
  }

  /**
   * 获取举报列表
   */
  async getReports(params?: {
    page?: number
    limit?: number
    status?: 'pending' | 'resolved' | 'dismissed'
    type?: 'spam' | 'inappropriate' | 'harassment' | 'other'
  }): Promise<PaginatedResponse<{
    id: number
    type: string
    reason: string
    content_type: string
    content_id: number
    reporter_id: number
    reporter_name: string
    status: string
    created_at: string
  }>> {
    return httpService.get('/admin/reports', { params })
  }

  /**
   * 处理举报
   */
  async handleReport(reportId: number, action: 'resolve' | 'dismiss', notes?: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      `/admin/reports/${reportId}/handle`,
      {
        action,
        notes
      }
    )
  }

  /**
   * 获取系统配置
   */
  async getSystemConfig(): Promise<{
    maintenance_mode: boolean
    registration_enabled: boolean
    max_conversations_per_user: number
    max_messages_per_conversation: number
    file_upload_enabled: boolean
    max_file_size: number
    allowed_file_types: string[]
    rate_limits: {
      messages_per_minute: number
      conversations_per_hour: number
    }
  }> {
    return httpService.get('/admin/config')
  }

  /**
   * 更新系统配置
   */
  async updateSystemConfig(config: {
    maintenance_mode?: boolean
    registration_enabled?: boolean
    max_conversations_per_user?: number
    max_messages_per_conversation?: number
    file_upload_enabled?: boolean
    max_file_size?: number
    allowed_file_types?: string[]
    rate_limits?: {
      messages_per_minute?: number
      conversations_per_hour?: number
    }
  }): Promise<ApiResponse> {
    return httpService.put<ApiResponse>('/admin/config', config)
  }

  /**
   * 获取系统日志
   */
  async getSystemLogs(params?: {
    page?: number
    limit?: number
    level?: 'debug' | 'info' | 'warning' | 'error' | 'critical'
    start_date?: string
    end_date?: string
    search?: string
  }): Promise<PaginatedResponse<{
    id: number
    level: string
    message: string
    context: any
    created_at: string
  }>> {
    return httpService.get('/admin/logs', { params })
  }

  /**
   * 导出系统日志
   */
  async exportLogs(params?: {
    level?: string
    start_date?: string
    end_date?: string
    format?: 'json' | 'csv'
  }): Promise<void> {
    const format = params?.format || 'json'
    await httpService.download(
      '/admin/logs/export',
      `system-logs.${format}`,
      { params }
    )
  }

  /**
   * 清理系统日志
   */
  async cleanupLogs(olderThan: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>('/admin/logs/cleanup', {
      older_than: olderThan
    })
  }

  /**
   * 获取数据库统计
   */
  async getDatabaseStats(): Promise<{
    tables: Array<{
      name: string
      rows: number
      size: string
      last_updated: string
    }>
    total_size: string
    connections: number
    queries_per_second: number
  }> {
    return httpService.get('/admin/database/stats')
  }

  /**
   * 执行数据库备份
   */
  async createDatabaseBackup(): Promise<{
    backup_id: string
    filename: string
    size: string
    created_at: string
  }> {
    return httpService.post('/admin/database/backup')
  }

  /**
   * 获取备份列表
   */
  async getBackups(): Promise<{
    backups: Array<{
      id: string
      filename: string
      size: string
      created_at: string
      status: string
    }>
  }> {
    return httpService.get('/admin/database/backups')
  }

  /**
   * 下载备份文件
   */
  async downloadBackup(backupId: string): Promise<void> {
    await httpService.download(
      `/admin/database/backups/${backupId}/download`,
      `backup-${backupId}.sql`
    )
  }

  /**
   * 删除备份文件
   */
  async deleteBackup(backupId: string): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(`/admin/database/backups/${backupId}`)
  }

  /**
   * 发送系统通知
   */
  async sendSystemNotification(notification: {
    title: string
    message: string
    type: 'info' | 'warning' | 'error' | 'success'
    target: 'all' | 'admins' | 'users'
    user_ids?: number[]
  }): Promise<ApiResponse> {
    return httpService.post<ApiResponse>('/admin/notifications/send', notification)
  }

  /**
   * 获取系统通知历史
   */
  async getNotificationHistory(params?: {
    page?: number
    limit?: number
  }): Promise<PaginatedResponse<{
    id: number
    title: string
    message: string
    type: string
    target: string
    sent_count: number
    created_at: string
  }>> {
    return httpService.get('/admin/notifications/history', { params })
  }
}

// 创建单例实例
const adminService = new AdminService()

export default adminService