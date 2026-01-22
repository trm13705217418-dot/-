// API配置
export const API_CONFIG = {
  BASE_URL: import.meta.env.VITE_API_BASE_URL || '/api',
  WS_URL: import.meta.env.VITE_WS_URL || '',
  TIMEOUT: 10000,
  
  // API端点
  ENDPOINTS: {
    // 认证相关
    AUTH: {
      LOGIN: '/auth/login',
      REGISTER: '/auth/register',
      LOGOUT: '/auth/logout',
      REFRESH: '/auth/refresh',
      ME: '/auth/me',
      CHANGE_PASSWORD: '/auth/change-password',
      FORGOT_PASSWORD: '/auth/forgot-password',
      RESET_PASSWORD: '/auth/reset-password',
      REVOKE_ALL_TOKENS: '/auth/revoke-all-tokens'
    },
    
    // 用户相关
    USERS: {
      PROFILE: '/users/profile',
      UPDATE_PROFILE: '/users/profile',
      PREFERENCES: '/users/preferences'
    },
    
    // 聊天相关
    CHAT: {
      CONVERSATIONS: '/chat/conversations',
      MESSAGES: '/chat/messages',
      CREATE_CONVERSATION: '/chat/conversations',
      DELETE_CONVERSATION: '/chat/conversations',
      SEND_MESSAGE: '/chat/send'
    },
    
    // 反馈相关
    FEEDBACK: {
      SUBMIT: '/feedback',
      LIST: '/feedback'
    },
    
    // 管理员相关
    ADMIN: {
      OVERVIEW: '/admin/overview',
      USERS: '/admin/users/management',
      USER_STATUS: '/admin/users',
      USER_ROLE: '/admin/users',
      CONTENT: '/admin/content',
      HEALTH: '/admin/system/health',
      ACTIVITY: '/admin/stats/activity'
    }
  }
}

// 应用配置
export const APP_CONFIG = {
  TITLE: import.meta.env.VITE_APP_TITLE || '大学生心理健康关怀模型',
  VERSION: '2.0.0',
  
  // 功能开关
  FEATURES: {
    REAL_TIME_CHAT: true,
    VOICE_INPUT: false,
    DARK_MODE: true,
    ADMIN_PANEL: true
  },
  
  // 聊天配置
  CHAT: {
    MAX_MESSAGE_LENGTH: 1000,
    TYPING_INDICATOR_TIMEOUT: 3000,
    AUTO_SAVE_INTERVAL: 30000
  },
  
  // 文件上传配置
  UPLOAD: {
    MAX_FILE_SIZE: 10 * 1024 * 1024, // 10MB
    ALLOWED_TYPES: ['image/jpeg', 'image/png', 'image/gif', 'text/plain']
  }
}