// 认证API服务
import httpService from './http'
import { API_CONFIG } from '@/config/api'
import type { 
  LoginRequest, 
  RegisterRequest, 
  AuthResponse, 
  User,
  ApiResponse 
} from '@/types'

export class AuthService {
  /**
   * 用户登录
   */
  async login(credentials: LoginRequest): Promise<AuthResponse> {
    return httpService.post<AuthResponse>(
      API_CONFIG.ENDPOINTS.AUTH.LOGIN,
      credentials,
      {
        retry: {
          retries: 2,
          retryDelay: 1000
        }
      }
    )
  }

  /**
   * 用户注册
   */
  async register(userData: RegisterRequest): Promise<AuthResponse> {
    return httpService.post<AuthResponse>(
      API_CONFIG.ENDPOINTS.AUTH.REGISTER,
      userData,
      {
        retry: {
          retries: 2,
          retryDelay: 1000
        }
      }
    )
  }

  /**
   * 用户登出
   */
  async logout(): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      API_CONFIG.ENDPOINTS.AUTH.LOGOUT,
      {},
      {
        skipErrorNotification: true // 登出失败不显示错误通知
      }
    )
  }

  /**
   * 刷新访问令牌
   */
  async refreshToken(): Promise<AuthResponse> {
    const refreshToken = localStorage.getItem('refresh_token')
    if (!refreshToken) {
      throw new Error('No refresh token available')
    }

    return httpService.post<AuthResponse>(
      API_CONFIG.ENDPOINTS.AUTH.REFRESH,
      {},
      {
        headers: {
          Authorization: `Bearer ${refreshToken}`
        },
        skipAuthRefresh: true // 避免循环刷新
      }
    )
  }

  /**
   * 获取当前用户信息
   */
  async getCurrentUser(): Promise<{ user: User }> {
    return httpService.get<{ user: User }>(
      API_CONFIG.ENDPOINTS.AUTH.ME,
      {
        retry: {
          retries: 2,
          retryDelay: 500
        }
      }
    )
  }

  /**
   * 修改密码
   */
  async changePassword(oldPassword: string, newPassword: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      API_CONFIG.ENDPOINTS.AUTH.CHANGE_PASSWORD,
      {
        old_password: oldPassword,
        new_password: newPassword
      }
    )
  }

  /**
   * 忘记密码
   */
  async forgotPassword(email: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      API_CONFIG.ENDPOINTS.AUTH.FORGOT_PASSWORD,
      { email },
      {
        retry: {
          retries: 1,
          retryDelay: 2000
        }
      }
    )
  }

  /**
   * 重置密码
   */
  async resetPassword(token: string, password: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      API_CONFIG.ENDPOINTS.AUTH.RESET_PASSWORD,
      {
        token,
        password
      }
    )
  }

  /**
   * 撤销所有令牌
   */
  async revokeAllTokens(): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      API_CONFIG.ENDPOINTS.AUTH.REVOKE_ALL_TOKENS
    )
  }

  /**
   * 验证令牌有效性
   */
  async validateToken(): Promise<{ valid: boolean; user?: User }> {
    try {
      const response = await this.getCurrentUser()
      return {
        valid: true,
        user: response.user
      }
    } catch (error) {
      return {
        valid: false
      }
    }
  }

  /**
   * 检查邮箱是否已注册
   */
  async checkEmailExists(email: string): Promise<{ exists: boolean }> {
    return httpService.post<{ exists: boolean }>(
      '/auth/check-email',
      { email },
      {
        skipErrorNotification: true
      }
    )
  }

  /**
   * 检查用户名是否已存在
   */
  async checkUsernameExists(username: string): Promise<{ exists: boolean }> {
    return httpService.post<{ exists: boolean }>(
      '/auth/check-username',
      { username },
      {
        skipErrorNotification: true
      }
    )
  }

  /**
   * 发送邮箱验证码
   */
  async sendEmailVerification(email: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      '/auth/send-verification',
      { email }
    )
  }

  /**
   * 验证邮箱验证码
   */
  async verifyEmail(email: string, code: string): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      '/auth/verify-email',
      {
        email,
        code
      }
    )
  }

  /**
   * 获取用户会话信息
   */
  async getSessionInfo(): Promise<{
    sessions: Array<{
      id: string
      device: string
      location: string
      lastActive: string
      current: boolean
    }>
  }> {
    return httpService.get('/auth/sessions')
  }

  /**
   * 撤销特定会话
   */
  async revokeSession(sessionId: string): Promise<ApiResponse> {
    return httpService.delete(`/auth/sessions/${sessionId}`)
  }

  /**
   * 启用双因素认证
   */
  async enableTwoFactor(): Promise<{
    qrCode: string
    secret: string
    backupCodes: string[]
  }> {
    return httpService.post('/auth/2fa/enable')
  }

  /**
   * 确认双因素认证
   */
  async confirmTwoFactor(code: string): Promise<ApiResponse> {
    return httpService.post('/auth/2fa/confirm', { code })
  }

  /**
   * 禁用双因素认证
   */
  async disableTwoFactor(password: string): Promise<ApiResponse> {
    return httpService.post('/auth/2fa/disable', { password })
  }

  /**
   * 双因素认证登录
   */
  async loginWithTwoFactor(email: string, password: string, code: string): Promise<AuthResponse> {
    return httpService.post<AuthResponse>(
      '/auth/login-2fa',
      {
        email,
        password,
        code
      }
    )
  }
}

// 创建单例实例
const authService = new AuthService()

export default authService