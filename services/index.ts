// API服务统一入口
import httpService from './http'
import authService from './auth'
import chatService from './chat'
import userService from './user'
import adminService from './admin'

// 导出所有服务
export {
  httpService,
  authService,
  chatService,
  userService,
  adminService
}

// 导出服务类型
export type { ExtendedAxiosRequestConfig, RetryConfig } from './http'

// 创建服务集合对象
export const apiServices = {
  http: httpService,
  auth: authService,
  chat: chatService,
  user: userService,
  admin: adminService
}

// 默认导出
export default apiServices