import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import type { RouteMeta } from '@/types'

// 路由配置
const routes: RouteRecordRaw[] = [
  // 主页
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
    meta: {
      title: '首页',
      requiresAuth: false
    }
  },

  // 关于页面
  {
    path: '/about',
    name: 'about',
    component: () => import('@/views/AboutView.vue'),
    meta: {
      title: '关于我们',
      requiresAuth: false
    }  },

  // 认证相关路由
  {
    path: '/auth',
    name: 'auth',
    redirect: '/auth/login',
    children: [
      {
        path: 'login',
        name: 'login',
        component: () => import('@/views/auth/LoginView.vue'),
        meta: {
          title: '登录',
          requiresAuth: false,
          layout: 'auth'
        }      },
      {
        path: 'register',
        name: 'register',
        component: () => import('@/views/auth/RegisterView.vue'),
        meta: {
          title: '注册',
          requiresAuth: false,
          layout: 'auth'
        }      },
      {
        path: 'forgot-password',
        name: 'forgot-password',
        component: () => import('@/views/auth/ForgotPasswordView.vue'),
        meta: {
          title: '忘记密码',
          requiresAuth: false,
          layout: 'auth'
        }      },
      {
        path: 'reset-password',
        name: 'reset-password',
        component: () => import('@/views/auth/ResetPasswordView.vue'),
        meta: {
          title: '重置密码',
          requiresAuth: false,
          layout: 'auth'
        }      }
    ]
  },

  // 聊天相关路由
  {
    path: '/chat',
    name: 'chat',
    component: () => import('@/views/chat/ChatView.vue'),
    meta: {
      title: 'AI心理对话',
      requiresAuth: true,
      keepAlive: true
    }  },


  // 管理员相关路由
  {
    path: '/admin',
    name: 'admin',
    component: () => import('@/components/admin/AdminLayout.vue'),
    redirect: '/admin/dashboard',
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      layout: 'admin'
    },
    children: [
      {
        path: 'dashboard',
        name: 'AdminDashboard',
        component: () => import('@/views/admin/AdminDashboardView.vue'),
        meta: {
          title: '仪表板',
          requiresAuth: true,
          requiresAdmin: true
        }      },
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('@/views/admin/AdminUsersView.vue'),
        meta: {
          title: '用户管理',
          requiresAuth: true,
          requiresAdmin: true
        }      },
      {
        path: 'conversations',
        name: 'AdminConversations',
        component: () => import('@/views/admin/AdminConversationsView.vue'),
        meta: {
          title: '对话管理',
          requiresAuth: true,
          requiresAdmin: true
        }      },
      {
        path: 'feedbacks',
        name: 'AdminFeedbacks',
        component: () => import('@/views/admin/AdminFeedbacksView.vue'),
        meta: {
          title: '反馈管理',
          requiresAuth: true,
          requiresAdmin: true
        }      },
      {
        path: 'system',
        name: 'AdminSystem',
        component: () => import('@/views/admin/AdminSystemView.vue'),
        meta: {
          title: '系统监控',
          requiresAuth: true,
          requiresAdmin: true
        }      },
      {
        path: 'settings',
        name: 'AdminSettings',
        component: () => import('@/views/admin/AdminSettingsView.vue'),
        meta: {
          title: '系统设置',
          requiresAuth: true,
          requiresAdmin: true,
          requiresSuperAdmin: true
        }      }
    ]
  },

  // 错误页面
  {
    path: '/404',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: {
      title: '页面未找到',
      requiresAuth: false
    }  },

  // 捕获所有未匹配的路由
  {
    path: '/:pathMatch(.*)*',
    redirect: '/404'
  }
]

// 创建路由实例
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    // 如果有保存的位置，返回到该位置
    if (savedPosition) {
      return savedPosition
    }
    // 如果有锚点，滚动到锚点
    if (to.hash) {
      return { el: to.hash }
    }
    // 否则滚动到顶部
    return { top: 0 }
  }
})

// 路由守卫 - 安全版本
router.beforeEach(async (to, from, next) => {
  console.log('路由导航:', from.path, '->', to.path)
  
  // 设置页面标题
  if (to.meta?.title) {
    document.title = `${to.meta.title} - 大学生心理健康关怀模型`
  }

  // 尝试获取认证状态，但不阻塞导航
  try {
    const authStore = useAuthStore()
    
    // 检查认证要求
    if (to.meta?.requiresAuth) {
      // 如果没有token，重定向到登录页
      if (!authStore.token) {
        console.log('需要认证，重定向到登录页')
        next({
          name: 'login',
          query: { redirect: to.fullPath }
        })
        return
      }

      // 检查管理员权限
      if (to.meta?.requiresAdmin && !authStore.isAdmin) {
        console.log('需要管理员权限，重定向到首页')
        next({ name: 'home' })
        return
      }
      
      // 检查超级管理员权限
      if (to.meta?.requiresSuperAdmin && authStore.user?.role !== 'super_admin') {
        console.log('需要超级管理员权限，重定向到管理面板')
        next({ name: 'admin' })
        return
      }
    }

    // 如果已登录用户访问登录/注册页，重定向到首页
    if ((to.name === 'login' || to.name === 'register') && authStore.isAuthenticated) {
      console.log('已登录用户访问认证页面，重定向到首页')
      next({ name: 'home' })
      return
    }

    next()
  } catch (error) {
    console.warn('路由守卫中的认证检查失败:', error)
    // 如果认证检查失败，仍然允许导航（除非是管理员页面）
    if (to.meta?.requiresAdmin) {
      next({ name: 'home' })
    } else {
      next()
    }
  }
})

// 路由错误处理
router.onError((error) => {
  console.error('Router error:', error)
})

export default router
