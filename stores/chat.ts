// 聊天状态管理
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { chatService } from '@/services'
import { getRealtimeService } from '@/services/realtime'
import { API_CONFIG } from '@/config/api'
import type { Conversation, Message, SendMessageRequest } from '@/types'

export const useChatStore = defineStore('chat', () => {
  // 状态
  const conversations = ref<Conversation[]>([])
  const currentConversation = ref<Conversation | null>(null)
  const messages = ref<Message[]>([])
  const loading = ref(false)
  const sending = ref(false)
  const error = ref<string | null>(null)
  const typingIndicator = ref(false)
  const streamingMessages = ref<Map<number, string>>(new Map())
  const isRealtimeEnabled = ref(false)

  // 实时服务实例
  const realtimeService = getRealtimeService()

  // 计算属性
  const hasConversations = computed(() => conversations.value.length > 0)
  const currentConversationId = computed(() => currentConversation.value?.id)
  const sortedConversations = computed(() => {
    return [...conversations.value].sort((a, b) => 
      new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
    )
  })

  // 动作
  const fetchConversations = async (): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await chatService.getConversations()
      conversations.value = response.conversations
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取对话列表失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const fetchMessages = async (conversationId: number): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.get<{ messages: Message[] }>(
        `${API_CONFIG.ENDPOINTS.CHAT.MESSAGES}/${conversationId}`
      )

      messages.value = response.messages
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取消息失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const createConversation = async (title?: string): Promise<Conversation> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.post<{ conversation: Conversation }>(
        API_CONFIG.ENDPOINTS.CHAT.CREATE_CONVERSATION,
        { title: title || '新对话' }
      )

      const newConversation = response.conversation
      conversations.value.unshift(newConversation)
      
      return newConversation
    } catch (err: any) {
      error.value = err.response?.data?.error || '创建对话失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const sendMessage = async (messageData: SendMessageRequest): Promise<Message> => {
    sending.value = true
    error.value = null

    try {
      // 如果没有指定对话ID，创建新对话
      let conversationId = messageData.conversation_id
      if (!conversationId) {
        const newConversation = await createConversation()
        conversationId = newConversation.id
        currentConversation.value = newConversation
      }

      // 如果启用了实时功能且支持流式传输，使用WebSocket发送
      if (isRealtimeEnabled.value && realtimeService.isConnected() && messageData.stream) {
        // 先添加用户消息到本地
        const userMessage: Message = {
          id: Date.now(), // 临时ID
          conversation_id: conversationId,
          role: 'user',
          content: messageData.message,
          timestamp: new Date().toISOString()
        }
        messages.value.push(userMessage)

        // 通过WebSocket发送消息
        realtimeService.sendMessage(conversationId, messageData.message, {
          stream: messageData.stream
        })

        // 返回用户消息（AI回复将通过WebSocket事件接收）
        return userMessage
      } else {
        // 使用HTTP API发送消息
        const response = await chatService.sendMessage({
          ...messageData,
          conversation_id: conversationId
        })

        // 添加用户消息和AI回复到消息列表
        messages.value.push(response.message)
        messages.value.push(response.ai_response)

        // 更新对话的更新时间
        const conversation = conversations.value.find(c => c.id === conversationId)
        if (conversation) {
          conversation.updated_at = new Date().toISOString()
        }

        return response.ai_response
      }
    } catch (err: any) {
      error.value = err.response?.data?.error || '发送消息失败'
      throw err
    } finally {
      sending.value = false
    }
  }

  const deleteConversation = async (conversationId: number): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      await httpClient.delete(
        `${API_CONFIG.ENDPOINTS.CHAT.DELETE_CONVERSATION}/${conversationId}`
      )

      // 从列表中移除对话
      conversations.value = conversations.value.filter(c => c.id !== conversationId)

      // 如果删除的是当前对话，清除当前对话和消息
      if (currentConversation.value?.id === conversationId) {
        currentConversation.value = null
        messages.value = []
      }

      console.log('Conversation deleted successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '删除对话失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const updateConversationTitle = async (conversationId: number, title: string): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      const response = await httpClient.put<{ conversation: Conversation }>(
        `${API_CONFIG.ENDPOINTS.CHAT.CONVERSATIONS}/${conversationId}`,
        { title }
      )

      // 更新本地对话标题
      const conversation = conversations.value.find(c => c.id === conversationId)
      if (conversation) {
        conversation.title = response.conversation.title
      }

      if (currentConversation.value?.id === conversationId) {
        currentConversation.value.title = response.conversation.title
      }

      console.log('Conversation title updated successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '更新对话标题失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  const setCurrentConversation = async (conversation: Conversation): Promise<void> => {
    currentConversation.value = conversation
    
    // 获取对话的消息
    if (conversation.id) {
      await fetchMessages(conversation.id)
    }
  }

  const clearCurrentConversation = (): void => {
    currentConversation.value = null
    messages.value = []
  }

  const addMessage = (message: Message): void => {
    messages.value.push(message)
  }

  const updateMessage = (messageId: number, updates: Partial<Message>): void => {
    const messageIndex = messages.value.findIndex(m => m.id === messageId)
    if (messageIndex !== -1) {
      messages.value[messageIndex] = { ...messages.value[messageIndex], ...updates }
    }
  }

  const setTypingIndicator = (isTyping: boolean): void => {
    typingIndicator.value = isTyping
  }

  const clearMessages = (): void => {
    messages.value = []
  }

  const clearError = (): void => {
    error.value = null
  }

  // 清除所有对话
  const clearAllConversations = async (): Promise<void> => {
    loading.value = true
    error.value = null

    try {
      // 删除所有对话
      const deletePromises = conversations.value.map(conv => 
        deleteConversation(conv.id)
      )
      
      await Promise.all(deletePromises)
      
      // 清除本地状态
      conversations.value = []
      currentConversation.value = null
      messages.value = []

      console.log('All conversations cleared successfully')
    } catch (err: any) {
      error.value = err.response?.data?.error || '清除对话失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  // 搜索对话
  const searchConversations = (query: string): Conversation[] => {
    if (!query.trim()) {
      return conversations.value
    }

    const lowerQuery = query.toLowerCase()
    return conversations.value.filter(conv =>
      conv.title.toLowerCase().includes(lowerQuery)
    )
  }

  // 实时功能相关方法
  const enableRealtime = (): void => {
    isRealtimeEnabled.value = true
    setupRealtimeListeners()
  }

  const disableRealtime = (): void => {
    isRealtimeEnabled.value = false
    removeRealtimeListeners()
  }

  const setupRealtimeListeners = (): void => {
    // 监听新消息
    realtimeService.on('messageReceived', (message: Message) => {
      // 只添加当前对话的消息
      if (currentConversation.value && message.conversation_id === currentConversation.value.id) {
        addMessage(message)
      }
    })

    // 监听消息更新
    realtimeService.on('messageUpdated', (message: Message) => {
      updateMessage(message.id, message)
    })

    // 监听消息删除
    realtimeService.on('messageDeleted', (messageId: number) => {
      messages.value = messages.value.filter(m => m.id !== messageId)
    })

    // 监听对话创建
    realtimeService.on('conversationCreated', (conversation: Conversation) => {
      conversations.value.unshift(conversation)
    })

    // 监听对话更新
    realtimeService.on('conversationUpdated', (conversation: Conversation) => {
      const index = conversations.value.findIndex(c => c.id === conversation.id)
      if (index !== -1) {
        conversations.value[index] = conversation
      }
      
      // 如果是当前对话，也更新当前对话
      if (currentConversation.value && currentConversation.value.id === conversation.id) {
        currentConversation.value = conversation
      }
    })

    // 监听对话删除
    realtimeService.on('conversationDeleted', (conversationId: number) => {
      conversations.value = conversations.value.filter(c => c.id !== conversationId)
      
      // 如果删除的是当前对话，清除当前对话
      if (currentConversation.value && currentConversation.value.id === conversationId) {
        clearCurrentConversation()
      }
    })

    // 监听打字指示器
    realtimeService.on('typingStart', () => {
      setTypingIndicator(true)
    })

    realtimeService.on('typingStop', () => {
      setTypingIndicator(false)
    })

    // 监听流式消息
    realtimeService.on('streamStart', ({ messageId }) => {
      streamingMessages.value.set(messageId, '')
    })

    realtimeService.on('streamChunk', ({ messageId, chunk }) => {
      const currentContent = streamingMessages.value.get(messageId) || ''
      streamingMessages.value.set(messageId, currentContent + chunk)
    })

    realtimeService.on('streamEnd', ({ messageId, finalMessage }) => {
      streamingMessages.value.delete(messageId)
      addMessage(finalMessage)
    })

    realtimeService.on('streamError', ({ messageId, error }) => {
      streamingMessages.value.delete(messageId)
      console.error('Stream error for message:', messageId, error)
    })
  }

  const removeRealtimeListeners = (): void => {
    // 这里应该移除所有监听器，但由于我们的实现方式，
    // 暂时通过清除状态来处理
    streamingMessages.value.clear()
  }

  const joinConversationRoom = (conversationId: number): void => {
    if (isRealtimeEnabled.value && realtimeService.isConnected()) {
      realtimeService.joinConversation(conversationId)
    }
  }

  const leaveConversationRoom = (conversationId: number): void => {
    if (isRealtimeEnabled.value && realtimeService.isConnected()) {
      realtimeService.leaveConversation(conversationId)
    }
  }

  const sendTypingIndicator = (conversationId: number, isTyping: boolean): void => {
    if (isRealtimeEnabled.value && realtimeService.isConnected()) {
      realtimeService.sendTypingIndicator(conversationId, isTyping)
    }
  }

  const getStreamingContent = (messageId: number): string => {
    return streamingMessages.value.get(messageId) || ''
  }

  const isMessageStreaming = (messageId: number): boolean => {
    return streamingMessages.value.has(messageId)
  }

  return {
    // 状态
    conversations,
    currentConversation,
    messages,
    loading,
    sending,
    error,
    typingIndicator,
    streamingMessages: streamingMessages.value,
    isRealtimeEnabled,

    // 计算属性
    hasConversations,
    currentConversationId,
    sortedConversations,

    // 动作
    fetchConversations,
    fetchMessages,
    createConversation,
    sendMessage,
    deleteConversation,
    updateConversationTitle,
    setCurrentConversation,
    clearCurrentConversation,
    addMessage,
    updateMessage,
    setTypingIndicator,
    clearMessages,
    clearError,
    clearAllConversations,
    searchConversations,

    // 实时功能
    enableRealtime,
    disableRealtime,
    joinConversationRoom,
    leaveConversationRoom,
    sendTypingIndicator,
    getStreamingContent,
    isMessageStreaming
  }
})

// 导出类型
export type ChatStore = ReturnType<typeof useChatStore>