<template>
  <div class="chat-view">
    <!-- 移动端头部 -->
    <div class="mobile-header md:hidden">
      <button
        class="sidebar-toggle"
        @click="toggleSidebar"
      >
        <i class="fas fa-bars"></i>
      </button>
      <h1 class="mobile-title">
        {{ currentConversation?.title || 'AI心理对话' }}
      </h1>
      <div class="mobile-actions">
        <button
          class="action-button"
          @click="createNewConversation"
        >
          <i class="fas fa-plus"></i>
        </button>
      </div>
    </div>

    <!-- 主要内容区域 -->
    <div class="chat-container">
      <!-- 侧边栏 -->
      <div :class="sidebarClasses">
        <ConversationList />
      </div>

      <!-- 聊天区域 -->
      <div class="chat-main">
        <!-- 聊天头部 -->
        <div class="chat-header">
          <div class="header-info">
            <h2 class="conversation-title">
              {{ currentConversation?.title || '选择或创建对话' }}
            </h2>
            <p v-if="currentConversation" class="conversation-subtitle">
              {{ messageCount }} 条消息 · 最后更新 {{ lastUpdateTime }}
            </p>
          </div>
          
          <div class="header-actions">
            <!-- 连接状态指示器 -->
            <ConnectionStatus />
            
            <button
              v-if="currentConversation"
              class="action-button"
              @click="clearCurrentChat"
              title="清空当前对话"
            >
              <i class="fas fa-trash"></i>
            </button>
            <button
              class="action-button"
              @click="toggleSettings"
              title="设置"
            >
              <i class="fas fa-cog"></i>
            </button>
          </div>
        </div>

        <!-- 消息区域 -->
        <div class="messages-area">
          <MessageList
            @send-suggestion="handleSendMessage"
            @feedback="handleMessageFeedback"
            @regenerate="handleRegenerateMessage"
          />
        </div>

        <!-- 输入区域 -->
        <div class="input-area">
          <MessageInput
            :disabled="!currentConversation && !canCreateConversation"
            :sending="sending"
            @send="handleSendMessage"
            @typing="handleTyping"
            @file-upload="handleFileUpload"
          />
        </div>
      </div>
    </div>

    <!-- 设置面板 -->
    <BaseModal v-model="showSettings" title="聊天设置" size="md">
      <div class="settings-content">
        <div class="setting-group">
          <h3 class="setting-title">显示设置</h3>
          <label class="setting-item">
            <input
              v-model="settings.showTimestamp"
              type="checkbox"
              class="setting-checkbox"
            />
            <span>显示消息时间戳</span>
          </label>
          <label class="setting-item">
            <input
              v-model="settings.enableSound"
              type="checkbox"
              class="setting-checkbox"
            />
            <span>启用消息提示音</span>
          </label>
        </div>
        
        <div class="setting-group">
          <h3 class="setting-title">对话设置</h3>
          <label class="setting-item">
            <input
              v-model="settings.autoSave"
              type="checkbox"
              class="setting-checkbox"
            />
            <span>自动保存对话</span>
          </label>
          <label class="setting-item">
            <input
              v-model="settings.streamResponse"
              type="checkbox"
              class="setting-checkbox"
            />
            <span>流式响应</span>
          </label>
        </div>
      </div>
      
      <template #footer>
        <BaseButton variant="secondary" @click="showSettings = false">
          取消
        </BaseButton>
        <BaseButton @click="saveSettings">
          保存设置
        </BaseButton>
      </template>
    </BaseModal>

    <!-- 移动端遮罩 -->
    <div
      v-if="showSidebar"
      class="mobile-overlay md:hidden"
      @click="toggleSidebar"
    ></div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useChatStore } from '@/stores/chat'
import { useAuthStore } from '@/stores/auth'
import { useRealtimeConnection } from '@/composables/useRealtimeConnection'
import ConversationList from '@/components/chat/ConversationList.vue'
import MessageList from '@/components/chat/MessageList.vue'
import MessageInput from '@/components/chat/MessageInput.vue'
import ConnectionStatus from '@/components/chat/ConnectionStatus.vue'
import notification from '@/utils/notification'
import type { MessageFeedback } from '@/types'

// 状态管理
const chatStore = useChatStore()
const authStore = useAuthStore()

// 实时连接
const { connect: connectRealtime, isConnected: isRealtimeConnected } = useRealtimeConnection()

// 响应式数据
const showSidebar = ref(false)
const showSettings = ref(false)
const settings = ref({
  showTimestamp: true,
  enableSound: false,
  autoSave: true,
  streamResponse: true
})

// 计算属性
const currentConversation = computed(() => chatStore.currentConversation)
const messages = computed(() => chatStore.messages)
const sending = computed(() => chatStore.sending)
const canCreateConversation = computed(() => authStore.isAuthenticated)

const messageCount = computed(() => messages.value.length)

const lastUpdateTime = computed(() => {
  if (!currentConversation.value) return ''
  
  const date = new Date(currentConversation.value.updated_at)
  const now = new Date()
  const diffInMinutes = (now.getTime() - date.getTime()) / (1000 * 60)
  
  if (diffInMinutes < 1) {
    return '刚刚'
  } else if (diffInMinutes < 60) {
    return `${Math.floor(diffInMinutes)}分钟前`
  } else if (diffInMinutes < 24 * 60) {
    return `${Math.floor(diffInMinutes / 60)}小时前`
  } else {
    return date.toLocaleDateString('zh-CN')
  }
})

const sidebarClasses = computed(() => {
  const classes = ['chat-sidebar']
  
  if (showSidebar.value) {
    classes.push('show')
  }
  
  return classes.join(' ')
})

// 方法
const toggleSidebar = () => {
  showSidebar.value = !showSidebar.value
}

const toggleSettings = () => {
  showSettings.value = !showSettings.value
}

const createNewConversation = async () => {
  try {
    const newConversation = await chatStore.createConversation()
    await chatStore.setCurrentConversation(newConversation)
    
    // 移动端关闭侧边栏
    if (window.innerWidth < 768) {
      showSidebar.value = false
    }
    
    notification.success('新对话已创建')
  } catch (error) {
    console.error('Failed to create conversation:', error)
  }
}

const clearCurrentChat = async () => {
  if (!currentConversation.value) return
  
  if (confirm(`确定要清空对话"${currentConversation.value.title}"的所有消息吗？`)) {
    try {
      chatStore.clearMessages()
      notification.success('对话已清空')
    } catch (error) {
      console.error('Failed to clear chat:', error)
    }
  }
}

const handleSendMessage = async (message: string) => {
  if (!message.trim()) return
  
  try {
    // 如果没有当前对话，创建新对话
    let conversationId = currentConversation.value?.id
    
    if (!conversationId) {
      const newConversation = await chatStore.createConversation()
      conversationId = newConversation.id
      await chatStore.setCurrentConversation(newConversation)
      
      // 加入对话房间
      if (chatStore.isRealtimeEnabled && isRealtimeConnected.value) {
        chatStore.joinConversationRoom(conversationId)
      }
    }
    
    // 发送消息
    await chatStore.sendMessage({
      conversation_id: conversationId,
      message: message.trim(),
      stream: settings.value.streamResponse && chatStore.isRealtimeEnabled
    })
    
    // 播放提示音
    if (settings.value.enableSound) {
      playNotificationSound()
    }
    
  } catch (error) {
    console.error('Failed to send message:', error)
    notification.error('发送消息失败，请重试')
  }
}

const handleTyping = (isTyping: boolean) => {
  // TODO: 发送打字状态到WebSocket
  console.log('Typing status:', isTyping)
}

const handleFileUpload = (file: File) => {
  // TODO: 实现文件上传功能
  console.log('File upload:', file.name)
  notification.info('文件上传功能即将推出', '敬请期待')
}

const handleMessageFeedback = (messageId: number, feedback: MessageFeedback) => {
  console.log('Message feedback received:', messageId, feedback)
  
  // 更新本地消息
  chatStore.updateMessage(messageId, { feedback })
}

const handleRegenerateMessage = async (messageId: number) => {
  // TODO: 实现重新生成消息功能
  console.log('Regenerate message:', messageId)
  notification.info('重新生成功能即将推出', '敬请期待')
}

const saveSettings = () => {
  // TODO: 保存设置到本地存储或后端
  localStorage.setItem('chatSettings', JSON.stringify(settings.value))
  showSettings.value = false
  notification.success('设置已保存')
}

const loadSettings = () => {
  const savedSettings = localStorage.getItem('chatSettings')
  if (savedSettings) {
    try {
      settings.value = { ...settings.value, ...JSON.parse(savedSettings) }
    } catch (error) {
      console.error('Failed to load settings:', error)
    }
  }
}

const playNotificationSound = () => {
  // 创建简单的提示音
  const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)()
  const oscillator = audioContext.createOscillator()
  const gainNode = audioContext.createGain()
  
  oscillator.connect(gainNode)
  gainNode.connect(audioContext.destination)
  
  oscillator.frequency.value = 800
  oscillator.type = 'sine'
  
  gainNode.gain.setValueAtTime(0.1, audioContext.currentTime)
  gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1)
  
  oscillator.start(audioContext.currentTime)
  oscillator.stop(audioContext.currentTime + 0.1)
}

// 响应式处理
const handleResize = () => {
  if (window.innerWidth >= 768) {
    showSidebar.value = false
  }
}

// 监听当前对话变化，管理房间加入/离开
watch(
  () => currentConversation.value?.id,
  (newId, oldId) => {
    if (chatStore.isRealtimeEnabled && isRealtimeConnected.value) {
      // 离开旧房间
      if (oldId) {
        chatStore.leaveConversationRoom(oldId)
      }
      
      // 加入新房间
      if (newId) {
        chatStore.joinConversationRoom(newId)
      }
    }
  }
)

// 监听实时连接状态变化
watch(
  () => isRealtimeConnected.value,
  (connected) => {
    if (connected && chatStore.isRealtimeEnabled) {
      // 连接成功后启用实时功能
      chatStore.enableRealtime()
      
      // 如果有当前对话，加入房间
      if (currentConversation.value?.id) {
        chatStore.joinConversationRoom(currentConversation.value.id)
      }
    }
  }
)

// 生命周期
onMounted(async () => {
  loadSettings()
  window.addEventListener('resize', handleResize)
  
  // 如果用户已认证，尝试连接实时服务
  if (authStore.isAuthenticated) {
    try {
      await connectRealtime()
      chatStore.enableRealtime()
    } catch (error) {
      console.warn('Failed to connect to realtime service:', error)
    }
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  
  // 离开当前对话房间
  if (currentConversation.value?.id && chatStore.isRealtimeEnabled) {
    chatStore.leaveConversationRoom(currentConversation.value.id)
  }
})
</script>

<style scoped>
.chat-view {
  @apply h-screen flex flex-col bg-gray-50;
}

/* 移动端头部 */
.mobile-header {
  @apply flex items-center justify-between p-4 bg-white border-b border-gray-200;
}

.sidebar-toggle {
  @apply p-2 text-gray-600 hover:text-gray-800 transition-colors duration-200;
}

.mobile-title {
  @apply flex-1 text-lg font-semibold text-gray-900 text-center truncate mx-4;
}

.mobile-actions {
  @apply flex items-center space-x-2;
}

.action-button {
  @apply p-2 text-gray-600 hover:text-gray-800 transition-colors duration-200 rounded;
}

/* 主要内容区域 */
.chat-container {
  @apply flex-1 flex overflow-hidden;
}

/* 侧边栏 */
.chat-sidebar {
  @apply hidden md:flex flex-shrink-0;
}

.chat-sidebar.show {
  @apply fixed inset-y-0 left-0 z-40 flex md:relative md:inset-auto;
}

/* 聊天主区域 */
.chat-main {
  @apply flex-1 flex flex-col overflow-hidden bg-white;
}

/* 聊天头部 */
.chat-header {
  @apply hidden md:flex items-center justify-between p-4 border-b border-gray-200 bg-white;
}

.header-info {
  @apply flex-1;
}

.conversation-title {
  @apply text-lg font-semibold text-gray-900;
}

.conversation-subtitle {
  @apply text-sm text-gray-500 mt-1;
}

.header-actions {
  @apply flex items-center space-x-2;
}

/* 消息和输入区域 */
.messages-area {
  @apply flex-1 overflow-hidden;
}

.input-area {
  @apply flex-shrink-0;
}

/* 设置内容 */
.settings-content {
  @apply space-y-6;
}

.setting-group {
  @apply space-y-3;
}

.setting-title {
  @apply text-lg font-semibold text-gray-900 mb-3;
}

.setting-item {
  @apply flex items-center space-x-3 cursor-pointer;
}

.setting-checkbox {
  @apply w-4 h-4 text-purple-600 border-gray-300 rounded focus:ring-purple-500;
}

/* 移动端遮罩 */
.mobile-overlay {
  @apply fixed inset-0 bg-black bg-opacity-50 z-30;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .chat-main {
    @apply h-full;
  }
  
  .messages-area {
    @apply flex-1;
  }
}

/* 动画 */
.chat-sidebar {
  transition: transform 0.3s ease-in-out;
}

@media (max-width: 768px) {
  .chat-sidebar:not(.show) {
    transform: translateX(-100%);
  }
  
  .chat-sidebar.show {
    transform: translateX(0);
  }
}
</style>