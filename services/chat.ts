// 聊天API服务
import httpService from './http'
import { API_CONFIG } from '@/config/api'
import type { 
  Conversation, 
  Message, 
  SendMessageRequest,
  MessageFeedback,
  PaginatedResponse,
  ApiResponse 
} from '@/types'

export class ChatService {
  /**
   * 获取对话列表
   */
  async getConversations(params?: {
    page?: number
    limit?: number
    search?: string
  }): Promise<{ conversations: Conversation[] }> {
    return httpService.get<{ conversations: Conversation[] }>(
      API_CONFIG.ENDPOINTS.CHAT.CONVERSATIONS,
      {
        params,
        retry: {
          retries: 2,
          retryDelay: 1000
        }
      }
    )
  }

  /**
   * 创建新对话
   */
  async createConversation(title?: string): Promise<{ conversation: Conversation }> {
    return httpService.post<{ conversation: Conversation }>(
      API_CONFIG.ENDPOINTS.CHAT.CREATE_CONVERSATION,
      {
        title: title || '新对话'
      }
    )
  }

  /**
   * 获取对话详情
   */
  async getConversation(conversationId: number): Promise<{ conversation: Conversation }> {
    return httpService.get<{ conversation: Conversation }>(
      `${API_CONFIG.ENDPOINTS.CHAT.CONVERSATIONS}/${conversationId}`
    )
  }

  /**
   * 更新对话标题
   */
  async updateConversationTitle(conversationId: number, title: string): Promise<{ conversation: Conversation }> {
    return httpService.put<{ conversation: Conversation }>(
      `${API_CONFIG.ENDPOINTS.CHAT.CONVERSATIONS}/${conversationId}`,
      { title }
    )
  }

  /**
   * 删除对话
   */
  async deleteConversation(conversationId: number): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(
      `${API_CONFIG.ENDPOINTS.CHAT.DELETE_CONVERSATION}/${conversationId}`
    )
  }

  /**
   * 获取对话消息
   */
  async getMessages(conversationId: number, params?: {
    page?: number
    limit?: number
    before?: string
    after?: string
  }): Promise<{ messages: Message[] }> {
    return httpService.get<{ messages: Message[] }>(
      `${API_CONFIG.ENDPOINTS.CHAT.MESSAGES}/${conversationId}`,
      {
        params,
        retry: {
          retries: 2,
          retryDelay: 500
        }
      }
    )
  }

  /**
   * 发送消息
   */
  async sendMessage(messageData: SendMessageRequest): Promise<{ 
    message: Message
    ai_response: Message 
  }> {
    return httpService.post<{ message: Message; ai_response: Message }>(
      API_CONFIG.ENDPOINTS.CHAT.SEND_MESSAGE,
      messageData,
      {
        timeout: 30000, // 30秒超时
        retry: {
          retries: 1,
          retryDelay: 2000
        }
      }
    )
  }

  /**
   * 流式发送消息
   */
  async sendMessageStream(
    messageData: SendMessageRequest,
    onChunk: (chunk: string) => void,
    onComplete: (message: Message) => void,
    onError: (error: Error) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.CHAT.SEND_MESSAGE}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('access_token')}`
        },
        body: JSON.stringify({
          ...messageData,
          stream: true
        })
      })

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`)
      }

      const reader = response.body?.getReader()
      if (!reader) {
        throw new Error('Response body is not readable')
      }

      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            
            if (data === '[DONE]') {
              return
            }

            try {
              const parsed = JSON.parse(data)
              
              if (parsed.type === 'chunk') {
                onChunk(parsed.content)
              } else if (parsed.type === 'complete') {
                onComplete(parsed.message)
              } else if (parsed.type === 'error') {
                onError(new Error(parsed.error))
              }
            } catch (parseError) {
              console.warn('Failed to parse SSE data:', data)
            }
          }
        }
      }
    } catch (error) {
      onError(error as Error)
    }
  }

  /**
   * 重新生成AI回复
   */
  async regenerateMessage(messageId: number): Promise<{ message: Message }> {
    return httpService.post<{ message: Message }>(
      `/chat/messages/${messageId}/regenerate`,
      {},
      {
        timeout: 30000
      }
    )
  }

  /**
   * 删除消息
   */
  async deleteMessage(messageId: number): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(
      `/chat/messages/${messageId}`
    )
  }

  /**
   * 编辑消息
   */
  async editMessage(messageId: number, content: string): Promise<{ message: Message }> {
    return httpService.put<{ message: Message }>(
      `/chat/messages/${messageId}`,
      { content }
    )
  }

  /**
   * 提交消息反馈
   */
  async submitMessageFeedback(
    messageId: number, 
    feedbackType: 'like' | 'dislike',
    comment?: string
  ): Promise<{ feedback: MessageFeedback }> {
    return httpService.post<{ feedback: MessageFeedback }>(
      API_CONFIG.ENDPOINTS.FEEDBACK.SUBMIT,
      {
        message_id: messageId,
        feedback_type: feedbackType,
        comment
      }
    )
  }

  /**
   * 获取消息反馈
   */
  async getMessageFeedback(messageId: number): Promise<{ feedback: MessageFeedback | null }> {
    return httpService.get<{ feedback: MessageFeedback | null }>(
      `/feedback/message/${messageId}`,
      {
        skipErrorNotification: true
      }
    )
  }

  /**
   * 搜索对话
   */
  async searchConversations(query: string, params?: {
    page?: number
    limit?: number
  }): Promise<PaginatedResponse<Conversation>> {
    return httpService.get<PaginatedResponse<Conversation>>(
      '/chat/search/conversations',
      {
        params: {
          q: query,
          ...params
        }
      }
    )
  }

  /**
   * 搜索消息
   */
  async searchMessages(query: string, params?: {
    conversation_id?: number
    page?: number
    limit?: number
  }): Promise<PaginatedResponse<Message>> {
    return httpService.get<PaginatedResponse<Message>>(
      '/chat/search/messages',
      {
        params: {
          q: query,
          ...params
        }
      }
    )
  }

  /**
   * 导出对话
   */
  async exportConversation(conversationId: number, format: 'json' | 'txt' | 'pdf' = 'json'): Promise<void> {
    await httpService.download(
      `/chat/conversations/${conversationId}/export`,
      `conversation-${conversationId}.${format}`,
      {
        params: { format }
      }
    )
  }

  /**
   * 批量删除对话
   */
  async deleteConversations(conversationIds: number[]): Promise<ApiResponse> {
    return httpService.post<ApiResponse>(
      '/chat/conversations/batch-delete',
      {
        conversation_ids: conversationIds
      }
    )
  }

  /**
   * 复制对话
   */
  async duplicateConversation(conversationId: number, title?: string): Promise<{ conversation: Conversation }> {
    return httpService.post<{ conversation: Conversation }>(
      `/chat/conversations/${conversationId}/duplicate`,
      {
        title: title || `复制的对话`
      }
    )
  }

  /**
   * 获取对话统计信息
   */
  async getConversationStats(conversationId: number): Promise<{
    message_count: number
    word_count: number
    created_at: string
    last_message_at: string
    duration: number
  }> {
    return httpService.get(
      `/chat/conversations/${conversationId}/stats`
    )
  }

  /**
   * 设置对话偏好
   */
  async setConversationPreferences(conversationId: number, preferences: {
    model?: string
    temperature?: number
    max_tokens?: number
    system_prompt?: string
  }): Promise<ApiResponse> {
    return httpService.put<ApiResponse>(
      `/chat/conversations/${conversationId}/preferences`,
      preferences
    )
  }

  /**
   * 获取对话偏好
   */
  async getConversationPreferences(conversationId: number): Promise<{
    model: string
    temperature: number
    max_tokens: number
    system_prompt: string
  }> {
    return httpService.get(
      `/chat/conversations/${conversationId}/preferences`
    )
  }

  /**
   * 上传文件到对话
   */
  async uploadFile(conversationId: number, file: File): Promise<{
    file_id: string
    filename: string
    size: number
    type: string
    url: string
  }> {
    return httpService.upload(
      `/chat/conversations/${conversationId}/upload`,
      file
    )
  }

  /**
   * 获取对话文件列表
   */
  async getConversationFiles(conversationId: number): Promise<{
    files: Array<{
      id: string
      filename: string
      size: number
      type: string
      url: string
      uploaded_at: string
    }>
  }> {
    return httpService.get(
      `/chat/conversations/${conversationId}/files`
    )
  }

  /**
   * 删除对话文件
   */
  async deleteConversationFile(conversationId: number, fileId: string): Promise<ApiResponse> {
    return httpService.delete<ApiResponse>(
      `/chat/conversations/${conversationId}/files/${fileId}`
    )
  }
}

// 创建单例实例
const chatService = new ChatService()

export default chatService