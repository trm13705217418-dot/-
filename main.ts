console.log('开始加载应用...')

// 导入样式
import './styles/global.scss'
import '@fortawesome/fontawesome-free/css/all.min.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useAuthStore, useAppStore } from './stores'

console.log('Vue和相关模块加载完成')

// 创建应用实例
const app = createApp(App)
console.log('Vue应用实例创建完成')

// 创建Pinia实例
const pinia = createPinia()
console.log('Pinia实例创建完成')

// 使用插件
app.use(pinia)
console.log('Pinia插件注册完成')

app.use(router)
console.log('路由插件注册完成')

// 挂载应用
console.log('准备挂载应用到#app...')
app.mount('#app')
console.log('应用挂载完成！')

// 应用初始化（延后执行避免阻塞挂载）
setTimeout(async () => {
  try {
    console.log('开始初始化应用状态...')
    
    // 初始化应用状态
    const appStore = useAppStore()
    appStore.initialize()
    console.log('应用状态初始化完成')

    // 初始化认证状态
    const authStore = useAuthStore()
    await authStore.initialize()
    console.log('认证状态初始化完成')
  } catch (error) {
    console.error('App initialization failed:', error)
  }
}, 100)
