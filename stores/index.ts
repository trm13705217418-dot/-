// Store入口文件
export { useAuthStore, type AuthStore } from './auth'
export { useChatStore, type ChatStore } from './chat'
export { useAppStore, type AppStore } from './app'
export { useAdminStore, type AdminStore } from './admin'

// 导出所有Store的类型
export interface RootState {
  auth: AuthStore
  chat: ChatStore
  app: AppStore
  admin: AdminStore
}