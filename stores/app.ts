// 应用全局状态管理
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Notification } from '@/types'

export const useAppStore = defineStore('app', () => {
  // 状态
  const loading = ref(false)
  const sidebarCollapsed = ref(false)
  const theme = ref<'light' | 'dark'>('light')
  const notifications = ref<Notification[]>([])
  const online = ref(navigator.onLine)

  // 计算属性
  const hasNotifications = computed(() => notifications.value.length > 0)
  const unreadNotifications = computed(() => 
    notifications.value.filter(n => !n.id.startsWith('read-'))
  )

  // 动作
  const setLoading = (isLoading: boolean): void => {
    loading.value = isLoading
  }

  const toggleSidebar = (): void => {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  const setSidebarCollapsed = (collapsed: boolean): void => {
    sidebarCollapsed.value = collapsed
  }

  const setTheme = (newTheme: 'light' | 'dark'): void => {
    theme.value = newTheme
    document.documentElement.setAttribute('data-theme', newTheme)
    localStorage.setItem('theme', newTheme)
  }

  const toggleTheme = (): void => {
    setTheme(theme.value === 'light' ? 'dark' : 'light')
  }

  const addNotification = (notification: Omit<Notification, 'id'>): string => {
    const id = `notification-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
    const newNotification: Notification = {
      ...notification,
      id,
      duration: notification.duration || 5000
    }

    notifications.value.push(newNotification)

    // 自动移除通知
    if (newNotification.duration > 0) {
      setTimeout(() => {
        removeNotification(id)
      }, newNotification.duration)
    }

    return id
  }

  const removeNotification = (id: string): void => {
    const index = notifications.value.findIndex(n => n.id === id)
    if (index > -1) {
      notifications.value.splice(index, 1)
    }
  }

  const clearNotifications = (): void => {
    notifications.value = []
  }

  const markNotificationAsRead = (id: string): void => {
    const notification = notifications.value.find(n => n.id === id)
    if (notification && !notification.id.startsWith('read-')) {
      notification.id = `read-${notification.id}`
    }
  }

  // 便捷的通知方法
  const showSuccess = (title: string, message?: string): string => {
    return addNotification({
      type: 'success',
      title,
      message
    })
  }

  const showError = (title: string, message?: string): string => {
    return addNotification({
      type: 'error',
      title,
      message,
      duration: 8000 // 错误消息显示更长时间
    })
  }

  const showWarning = (title: string, message?: string): string => {
    return addNotification({
      type: 'warning',
      title,
      message
    })
  }

  const showInfo = (title: string, message?: string): string => {
    return addNotification({
      type: 'info',
      title,
      message
    })
  }

  const setOnlineStatus = (isOnline: boolean): void => {
    online.value = isOnline
    
    if (isOnline) {
      showSuccess('网络已连接', '您现在可以正常使用所有功能')
    } else {
      showWarning('网络已断开', '请检查您的网络连接')
    }
  }

  // 初始化主题
  const initializeTheme = (): void => {
    const savedTheme = localStorage.getItem('theme') as 'light' | 'dark' | null
    if (savedTheme) {
      setTheme(savedTheme)
    } else {
      // 检查系统主题偏好
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
      setTheme(prefersDark ? 'dark' : 'light')
    }
  }

  // 监听网络状态变化
  const initializeNetworkListener = (): void => {
    window.addEventListener('online', () => setOnlineStatus(true))
    window.addEventListener('offline', () => setOnlineStatus(false))
  }

  // 页面可见性变化处理
  const handleVisibilityChange = (): void => {
    if (document.hidden) {
      // 页面隐藏时的处理
      console.log('Page hidden')
    } else {
      // 页面显示时的处理
      console.log('Page visible')
    }
  }

  const initializeVisibilityListener = (): void => {
    document.addEventListener('visibilitychange', handleVisibilityChange)
  }

  // 应用初始化
  const initialize = (): void => {
    initializeTheme()
    initializeNetworkListener()
    initializeVisibilityListener()
  }

  // 清理事件监听器
  const cleanup = (): void => {
    window.removeEventListener('online', () => setOnlineStatus(true))
    window.removeEventListener('offline', () => setOnlineStatus(false))
    document.removeEventListener('visibilitychange', handleVisibilityChange)
  }

  return {
    // 状态
    loading,
    sidebarCollapsed,
    theme,
    notifications,
    online,

    // 计算属性
    hasNotifications,
    unreadNotifications,

    // 动作
    setLoading,
    toggleSidebar,
    setSidebarCollapsed,
    setTheme,
    toggleTheme,
    addNotification,
    removeNotification,
    clearNotifications,
    markNotificationAsRead,
    showSuccess,
    showError,
    showWarning,
    showInfo,
    setOnlineStatus,
    initialize,
    cleanup
  }
})

// 导出类型
export type AppStore = ReturnType<typeof useAppStore>