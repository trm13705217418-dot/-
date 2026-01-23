"""
实时通信服务
实现SSE（Server-Sent Events）和AI流式回复
"""
import json
import time
import threading
from typing import Generator, Dict, Any, Optional
from flask import current_app
from app.services.chat_service import ChatService


class RealtimeService:
    """实时通信服务类"""
    
    # 存储活跃的SSE连接
    _active_connections: Dict[str, Dict] = {}
    _lock = threading.Lock()
    
    @classmethod
    def add_connection(cls, connection_id: str, user_id: int, conversation_id: int):
        """添加SSE连接"""
        with cls._lock:
            cls._active_connections[connection_id] = {
                'user_id': user_id,
                'conversation_id': conversation_id,
                'created_at': time.time()
            }
            current_app.logger.info(f"添加SSE连接: {connection_id}, 用户: {user_id}")
    
    @classmethod
    def remove_connection(cls, connection_id: str):
        """移除SSE连接"""
        with cls._lock:
            if connection_id in cls._active_connections:
                del cls._active_connections[connection_id]
                current_app.logger.info(f"移除SSE连接: {connection_id}")
    
    @classmethod
    def get_active_connections(cls) -> Dict[str, Dict]:
        """获取活跃连接"""
        with cls._lock:
            return cls._active_connections.copy()
    
    @classmethod
    def cleanup_old_connections(cls, max_age_seconds: int = 3600):
        """清理过期连接"""
        current_time = time.time()
        with cls._lock:
            expired_connections = [
                conn_id for conn_id, info in cls._active_connections.items()
                if current_time - info['created_at'] > max_age_seconds
            ]
            for conn_id in expired_connections:
                del cls._active_connections[conn_id]
            
            if expired_connections:
                current_app.logger.info(f"清理过期连接: {len(expired_connections)}个")
    
    @staticmethod
    def create_sse_response(data: Dict[str, Any], event_type: str = "message") -> str:
        """创建SSE响应格式"""
        return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    
    @staticmethod
    def stream_ai_response(user_message: str, conversation_id: int, user_id: int) -> Generator[str, None, None]:
        """
        流式AI回复生成器
        
        Args:
            user_message: 用户消息
            conversation_id: 对话ID
            user_id: 用户ID
            
        Yields:
            SSE格式的数据流
        """
        try:
            # 发送开始事件
            yield RealtimeService.create_sse_response({
                'type': 'ai_response_start',
                'conversation_id': conversation_id,
                'timestamp': time.time()
            }, 'ai_start')
            
            # 获取AI回复（这里我们先模拟流式，后续可以集成真正的流式API）
            # 为了避免应用上下文问题，我们先用一个简单的模拟回复
            ai_response = "您好！我理解您的感受。作为一名心理咨询师，我建议您可以尝试深呼吸放松，关注当下的感受，给自己一些时间和空间。如果需要进一步的帮助，我随时在这里支持您。"
            
            # 模拟流式输出 - 将完整回复分块发送
            words = ai_response.split()
            chunk_size = 3  # 每次发送3个词
            
            accumulated_text = ""
            
            for i in range(0, len(words), chunk_size):
                chunk_words = words[i:i + chunk_size]
                chunk_text = " ".join(chunk_words)
                accumulated_text += chunk_text + " "
                
                # 发送文本块
                yield RealtimeService.create_sse_response({
                    'type': 'ai_response_chunk',
                    'conversation_id': conversation_id,
                    'chunk': chunk_text + " ",
                    'accumulated_text': accumulated_text.strip(),
                    'is_final': i + chunk_size >= len(words),
                    'timestamp': time.time()
                }, 'ai_chunk')
                
                # 模拟打字延迟
                time.sleep(0.1)
            
            # 发送完成事件
            yield RealtimeService.create_sse_response({
                'type': 'ai_response_complete',
                'conversation_id': conversation_id,
                'full_response': ai_response,
                'timestamp': time.time()
            }, 'ai_complete')
            
        except Exception as e:
            current_app.logger.error(f"流式AI回复错误: {str(e)}")
            
            # 发送错误事件
            yield RealtimeService.create_sse_response({
                'type': 'ai_response_error',
                'conversation_id': conversation_id,
                'error': str(e),
                'timestamp': time.time()
            }, 'ai_error')
    
    @staticmethod
    def stream_heartbeat() -> Generator[str, None, None]:
        """
        心跳流生成器
        保持SSE连接活跃
        """
        while True:
            yield RealtimeService.create_sse_response({
                'type': 'heartbeat',
                'timestamp': time.time()
            }, 'heartbeat')
            
            time.sleep(30)  # 每30秒发送一次心跳
    
    @staticmethod
    def stream_conversation_events(conversation_id: int, user_id: int) -> Generator[str, None, None]:
        """
        对话事件流生成器
        
        Args:
            conversation_id: 对话ID
            user_id: 用户ID
            
        Yields:
            SSE格式的事件流
        """
        try:
            # 发送连接建立事件
            yield RealtimeService.create_sse_response({
                'type': 'connection_established',
                'conversation_id': conversation_id,
                'user_id': user_id,
                'timestamp': time.time()
            }, 'connection')
            
            # 发送初始心跳
            yield RealtimeService.create_sse_response({
                'type': 'heartbeat',
                'timestamp': time.time()
            }, 'heartbeat')
            
            # 这里可以添加更多的实时事件处理
            # 比如其他用户的消息、系统通知等
            
        except Exception as e:
            current_app.logger.error(f"对话事件流错误: {str(e)}")
            
            yield RealtimeService.create_sse_response({
                'type': 'stream_error',
                'error': str(e),
                'timestamp': time.time()
            }, 'error')
    
    @staticmethod
    def broadcast_to_conversation(conversation_id: int, event_data: Dict[str, Any], event_type: str = "broadcast"):
        """
        向对话中的所有连接广播消息
        
        Args:
            conversation_id: 对话ID
            event_data: 事件数据
            event_type: 事件类型
        """
        active_connections = RealtimeService.get_active_connections()
        
        target_connections = [
            conn_id for conn_id, info in active_connections.items()
            if info['conversation_id'] == conversation_id
        ]
        
        if target_connections:
            current_app.logger.info(f"向对话 {conversation_id} 的 {len(target_connections)} 个连接广播消息")
            
            # 这里可以实现真正的广播逻辑
            # 由于SSE是单向的，我们主要用于记录和监控
    
    @staticmethod
    def get_connection_stats() -> Dict[str, Any]:
        """获取连接统计信息"""
        active_connections = RealtimeService.get_active_connections()
        
        # 按用户统计
        user_connections = {}
        conversation_connections = {}
        
        for conn_id, info in active_connections.items():
            user_id = info['user_id']
            conv_id = info['conversation_id']
            
            user_connections[user_id] = user_connections.get(user_id, 0) + 1
            conversation_connections[conv_id] = conversation_connections.get(conv_id, 0) + 1
        
        return {
            'total_connections': len(active_connections),
            'unique_users': len(user_connections),
            'active_conversations': len(conversation_connections),
            'user_connections': user_connections,
            'conversation_connections': conversation_connections,
            'connections': active_connections
        }