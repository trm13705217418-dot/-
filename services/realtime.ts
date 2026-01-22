// 实时通信服务
import { io, type Socket } from 'socket.io-client'
import { API_CONFIG } from '@/config/api'
import notification from '@/utils/notification'
import type { 
  Message, 
  TypingIndicator, 
  WebSocketMessage,
  Conversation 
} from '@/types'

// 事件类型定义
export interface RealtimeEvents {
  // 连接事件
  connected: () => void
  disconnected: (reason: string) => void
  reconnecting: (attempt: number) => void
  reconnected: () => void
  error: (error: Error) => void

  // 消息事件
  messageReceived: (message: Message) => void
  messageUpdated: (message: Message) => void
  messageDeleted: (messageId: number) => void
  
  // 对话事件
  conversationCreated: (conversation: Conversation) => void
  conversationUpdated: (conversation: Conversation) => void
  conversationDeleted: (conversationId: number) => void
  
  // 打字指示器
  typingStart: (data: TypingIndicator) => void
  typingStop: (data: TypingIndicator) => void
  
  // 系统事件
  systemNotification: (data: { type: string; message: string; data?: any }) => void
  userStatusChanged: (data: { userId: number; isOnline: boolean }) => void
  
  // AI流式回复
  streamStart: (data: { messageId: number; conversationId: number }) => void
  streamChunk: (data: { messageId: number; chunk: string; isComplete: boolean }) => void
  streamEnd: (data: { messageId: number; finalMessage: Message }) => void
  streamError: (data: { messageId: number; error: string }) => void
}

export class RealtimeService {
  private socket: Socket | null = null
  private eventListeners: Map<keyof RealtimeEvents, Function[]> = new Map()
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private heartbeatInterval: NodeJS.Timeout | null = null
  private connectionState: 'disconnected' | 'connecting' | 'connected' | 'reconnecting' = 'disconnected'

  constructor() {
    this.initializeEventListeners()
  }

  private initializeEventListeners() {
    // 初始化所有事件监听器数组
    const eventKeys: (keyof RealtimeEvents)[] = [
      'connected', 'disconnected', 'reconnecting', 'reconnected', 'error',
      'messageReceived', 'messageUpdated', 'messageDeleted',
      'conversationCreated', 'conversationUpdated', 'conversationDeleted',
      'typingStart', 'typingStop',
      'systemNotification', 'userStatusChanged',
      'streamStart', 'streamChunk', 'streamEnd', 'streamError'
    ]

    eventKeys.forEach(event => {
      this.eventListeners.set(event, [])
    })
  }

  /**
   * 连接到WebSocket服务器
   */
  public async connect(token?: string): Promise<void> {
    if (this.socket?.connected) {
      console.log('WebSocket already connected')
      return
    }

    if (!API_CONFIG.WS_URL) {
      throw new Error('WebSocket URL not configured')
    }

    this.connectionState = 'connecting'
    
    try {
      // 获取认证token
      const authToken = token || localStorage.getItem('access_token')
      if (!authToken) {
        throw new Error('No authentication token available')
      }

      this.socket = io(API_CONFIG.WS_URL, {
        auth: {
          token: authToken
        },
        transports: ['websocket', 'polling'],
        timeout: 20000,
        forceNew: true,
        reconnection: false // 我们自己处理重连
      })

      this.setupSocketEventListeners()
      this.startHeartbeat()

    } catch (error) {
      this.connectionState = 'disconnected'
      this.emit('error', error as Error)
      throw error
    }
  }

  /**
   * 设置Socket事件监听器
   */
  private setupSocketEventListeners(): void {
    if (!this.socket) return

    // 连接成功
    this.socket.on('connect', () => {
      console.log('WebSocket connected')
      this.connectionState = 'connected'
      this.reconnectAttempts = 0
      this.emit('connected')
      
      if (this.reconnectAttempts > 0) {
        this.emit('reconnected')
        notification.success('连接已恢复', '实时功能已重新启用')
      }
    })

    // 连接断开
    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason)
      this.connectionState = 'disconnected'
      this.emit('disconnected', reason)
      
      // 根据断开原因决定是否重连
      if (reason === 'io server disconnect') {
        // 服务器主动断开，需要重连
        this.handleReconnection()
      } else if (reason === 'transport close' || reason === 'transport error') {
        // 网络问题，尝试重连
        this.handleReconnection()
      }
    })

    // 连接错误
    this.socket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error)
      this.connectionState = 'disconnected'
      this.emit('error', error)
      this.handleReconnection()
    })

    // 消息相关事件
    this.socket.on('message:new', (data: { message: Message }) => {
      this.emit('messageReceived', data.message)
    })

    this.socket.on('message:updated', (data: { message: Message }) => {
      this.emit('messageUpdated', data.message)
    })

    this.socket.on('message:deleted', (data: { messageId: number }) => {
      this.emit('messageDeleted', data.messageId)
    })

    // 对话相关事件
    this.socket.on('conversation:created', (data: { conversation: Conversation }) => {
      this.emit('conversationCreated', data.conversation)
    })

    this.socket.on('conversation:updated', (data: { conversation: Conversation }) => {
      this.emit('conversationUpdated', data.conversation)
    })

    this.socket.on('conversation:deleted', (data: { conversationId: number }) => {
      this.emit('conversationDeleted', data.conversationId)
    })

    // 打字指示器
    this.socket.on('typing:start', (data: TypingIndicator) => {
      this.emit('typingStart', data)
    })

    this.socket.on('typing:stop', (data: TypingIndicator) => {
      this.emit('typingStop', data)
    })

    // AI流式回复事件
    this.socket.on('stream:start', (data: { messageId: number; conversationId: number }) => {
      this.emit('streamStart', data)
    })

    this.socket.on('stream:chunk', (data: { messageId: number; chunk: string; isComplete: boolean }) => {
      this.emit('streamChunk', data)
    })

    this.socket.on('stream:end', (data: { messageId: number; finalMessage: Message }) => {
      this.emit('streamEnd', data)
    })

    this.socket.on('stream:error', (data: { messageId: number; error: string }) => {
      this.emit('streamError', data)
    })

    // 系统事件
    this.socket.on('system:notification', (data: { type: string; message: string; data?: any }) => {
      this.emit('systemNotification', data)
      
      // 显示系统通知
      switch (data.type) {
        case 'maintenance':
          notification.warning('系统维护', data.message)
          break
        case 'update':
          notification.info('系统更新', data.message)
          break
        case 'error':
          notification.error('系统错误', data.message)
          break
        default:
          notification.info('系统通知', data.message)
      }
    })

    this.socket.on('user:status', (data: { userId: number; isOnline: boolean }) => {
      this.emit('userStatusChanged', data)
    })

    // 心跳响应
    this.socket.on('pong', () => {
      console.log('Received pong from server')
    })
  }

  /**
   * 处理重连逻辑
   */
  private handleReconnection(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error('Max reconnection attempts reached')
      notification.error('连接失败', '无法建立实时连接，请刷新页面重试')
      return
    }

    this.connectionState = 'reconnecting'
    this.reconnectAttempts++
    
    const delay = Math.min(this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1), 30000)
    
    console.log(`Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts})`)
    this.emit('reconnecting', this.reconnectAttempts)
    
    setTimeout(() => {
      this.connect()
    }, delay)
  }

  /**
   * 开始心跳检测
   */
  private startHeartbeat(): void {
    this.heartbeatInterval = setInterval(() => {
      if (this.socket?.connected) {
        this.socket.emit('ping')
      }
    }, 30000) // 每30秒发送一次心跳
  }

  /**
   * 停止心跳检测
   */
  private stopHeartbeat(): void {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval)
      this.heartbeatInterval = null
    }
  }

  /**
   * 发送消息
   */
  public sendMessage(conversationId: number, message: string, options?: {
    stream?: boolean
    model?: string
    temperature?: number
  }): void {
    if (!this.isConnected()) {
      throw new Error('WebSocket not connected')
    }

    this.socket!.emit('message:send', {
      conversationId,
      message,
      options
    })
  }

  /**
   * 发送打字指示器
   */
  public sendTypingIndicator(conversationId: number, isTyping: boolean): void {
    if (!this.isConnected()) return

    this.socket!.emit('typing:indicator', {
      conversationId,
      isTyping
    })
  }

  /**
   * 加入对话房间
   */
  public joinConversation(conversationId: number): void {
    if (!this.isConnected()) return

    this.socket!.emit('conversation:join', { conversationId })
  }

  /**
   * 离开对话房间
   */
  public leaveConversation(conversationId: number): void {
    if (!this.isConnected()) return

    this.socket!.emit('conversation:leave', { conversationId })
  }

  /**
   * 请求重新生成消息
   */
  public regenerateMessage(messageId: number): void {
    if (!this.isConnected()) {
      throw new Error('WebSocket not connected')
    }

    this.socket!.emit('message:regenerate', { messageId })
  }

  /**
   * 停止AI回复生成
   */
  public stopGeneration(messageId: number): void {
    if (!this.isConnected()) return

    this.socket!.emit('stream:stop', { messageId })
  }

  /**
   * 事件监听器管理
   */
  public on<K extends keyof RealtimeEvents>(event: K, listener: RealtimeEvents[K]): void {
    const listeners = this.eventListeners.get(event) || []
    listeners.push(listener as Function)
    this.eventListeners.set(event, listeners)
  }

  public off<K extends keyof RealtimeEvents>(event: K, listener: RealtimeEvents[K]): void {
    const listeners = this.eventListeners.get(event) || []
    const index = listeners.indexOf(listener as Function)
    if (index > -1) {
      listeners.splice(index, 1)
    }
  }

  private emit<K extends keyof RealtimeEvents>(event: K, ...args: Parameters<RealtimeEvents[K]>): void {
    const listeners = this.eventListeners.get(event) || []
    listeners.forEach(listener => {
      try {
        listener(...args)
      } catch (error) {
        console.error(`Error in event listener for ${event}:`, error)
      }
    })
  }

  /**
   * 获取连接状态
   */
  public isConnected(): boolean {
    return this.socket?.connected || false
  }

  public getConnectionState(): string {
    return this.connectionState
  }

  /**
   * 断开连接
   */
  public disconnect(): void {
    this.stopHeartbeat()
    
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
    }
    
    this.connectionState = 'disconnected'
    this.reconnectAttempts = 0
  }

  /**
   * 强制重连
   */
  public forceReconnect(): void {
    this.disconnect()
    this.reconnectAttempts = 0
    this.connect()
  }

  /**
   * 获取连接统计信息
   */
  public getStats(): {
    connected: boolean
    connectionState: string
    reconnectAttempts: number
    socketId?: string
  } {
    return {
      connected: this.isConnected(),
      connectionState: this.connectionState,
      reconnectAttempts: this.reconnectAttempts,
      socketId: this.socket?.id
    }
  }
}

// 创建单例实例
let realtimeService: RealtimeService | null = null

export const getRealtimeService = (): RealtimeService => {
  if (!realtimeService) {
    realtimeService = new RealtimeService()
  }
  return realtimeService
}

export const disconnectRealtime = (): void => {
  if (realtimeService) {
    realtimeService.disconnect()
    realtimeService = null
  }
}

export default RealtimeService