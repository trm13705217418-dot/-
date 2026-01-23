"""
实时通信API端点
实现SSE（Server-Sent Events）接口
"""
import uuid
import time
from flask import Response, request, stream_template, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import bp
from app.services.realtime_service import RealtimeService
from app.services.chat_service import ChatService
from app.utils.decorators import admin_required


@bp.route('/conversations/<int:conversation_id>/stream', methods=['GET'])
@jwt_required()
def stream_conversation(conversation_id):
    """
    对话实时流端点
    建立SSE连接，接收对话相关的实时事件
    """
    try:
        current_user_id = get_jwt_identity()
        
        # 验证用户是否有权限访问该对话
        conversation = ChatService.get_conversation(conversation_id, current_user_id)
        if not conversation:
            return jsonify({'error': '对话不存在或无权限访问'}), 404
        
        # 生成连接ID
        connection_id = f"conn_{uuid.uuid4().hex[:8]}_{int(time.time())}"
        
        # 添加连接记录
        RealtimeService.add_connection(connection_id, current_user_id, conversation_id)
        
        def event_stream():
            """事件流生成器"""
            try:
                # 发送连接建立事件
                yield RealtimeService.create_sse_response({
                    'type': 'connection_established',
                    'connection_id': connection_id,
                    'conversation_id': conversation_id,
                    'user_id': current_user_id,
                    'timestamp': time.time()
                }, 'connection')
                
                # 保持连接活跃的心跳循环
                heartbeat_count = 0
                while True:
                    # 发送心跳
                    yield RealtimeService.create_sse_response({
                        'type': 'heartbeat',
                        'connection_id': connection_id,
                        'count': heartbeat_count,
                        'timestamp': time.time()
                    }, 'heartbeat')
                    
                    heartbeat_count += 1
                    time.sleep(30)  # 每30秒发送一次心跳
                    
            except GeneratorExit:
                # 客户端断开连接
                RealtimeService.remove_connection(connection_id)
            except Exception as e:
                # 发送错误事件
                yield RealtimeService.create_sse_response({
                    'type': 'stream_error',
                    'connection_id': connection_id,
                    'error': str(e),
                    'timestamp': time.time()
                }, 'error')
                
                RealtimeService.remove_connection(connection_id)
        
        # 返回SSE响应
        return Response(
            event_stream(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Cache-Control'
            }
        )
        
    except Exception as e:
        return jsonify({'error': f'建立流连接失败: {str(e)}'}), 500


@bp.route('/conversations/<int:conversation_id>/messages/stream', methods=['POST'])
@jwt_required()
def stream_ai_message(conversation_id):
    """
    AI流式回复端点
    发送消息并接收AI的流式回复
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or 'content' not in data:
            return jsonify({'error': '消息内容不能为空'}), 400
        
        user_message = data['content'].strip()
        if not user_message:
            return jsonify({'error': '消息内容不能为空'}), 400
        
        # 验证对话权限
        conversation = ChatService.get_conversation(conversation_id, current_user_id)
        if not conversation:
            return jsonify({'error': '对话不存在或无权限访问'}), 404
        
        # 限制消息长度
        if len(user_message) > 2000:
            return jsonify({'error': '消息长度不能超过2000字符'}), 400
        
        # 先保存用户消息（在请求上下文中）
        try:
            user_msg = ChatService.add_message(conversation_id, 'user', user_message)
            # 立即获取消息数据，避免会话问题
            user_msg_data = {
                'id': user_msg.id,
                'role': user_msg.role,
                'content': user_msg.content,
                'timestamp': user_msg.timestamp.isoformat() if user_msg.timestamp else None
            }
        except Exception as e:
            return jsonify({'error': f'保存用户消息失败: {str(e)}'}), 500
        
        def ai_response_stream():
            """AI回复流生成器"""
            try:
                # 发送用户消息确认
                yield RealtimeService.create_sse_response({
                    'type': 'user_message_saved',
                    'conversation_id': conversation_id,
                    'message': user_msg_data,
                    'timestamp': time.time()
                }, 'user_message')
                
                # 流式生成AI回复
                for sse_data in RealtimeService.stream_ai_response(user_message, conversation_id, current_user_id):
                    yield sse_data
                
            except Exception as e:
                # 发送错误事件
                yield RealtimeService.create_sse_response({
                    'type': 'ai_response_error',
                    'conversation_id': conversation_id,
                    'error': str(e),
                    'timestamp': time.time()
                }, 'ai_error')
        
        # 返回SSE响应
        return Response(
            ai_response_stream(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Cache-Control'
            }
        )
        
    except Exception as e:
        return jsonify({'error': f'流式消息发送失败: {str(e)}'}), 500


@bp.route('/realtime/connections', methods=['GET'])
@jwt_required()
@admin_required
def get_realtime_connections():
    """
    获取实时连接统计（管理员功能）
    """
    try:
        # 清理过期连接
        RealtimeService.cleanup_old_connections()
        
        # 获取统计信息
        stats = RealtimeService.get_connection_stats()
        
        return jsonify({
            'success': True,
            'data': stats,
            'timestamp': time.time()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取连接统计失败: {str(e)}'}), 500


@bp.route('/realtime/test', methods=['GET'])
@jwt_required()
def test_sse_connection():
    """
    测试SSE连接端点
    用于验证SSE功能是否正常工作
    """
    try:
        current_user_id = get_jwt_identity()
        
        def test_stream():
            """测试流生成器"""
            try:
                # 发送测试开始事件
                yield RealtimeService.create_sse_response({
                    'type': 'test_start',
                    'user_id': current_user_id,
                    'message': 'SSE连接测试开始',
                    'timestamp': time.time()
                }, 'test')
                
                # 发送几个测试消息
                for i in range(5):
                    yield RealtimeService.create_sse_response({
                        'type': 'test_message',
                        'user_id': current_user_id,
                        'count': i + 1,
                        'message': f'这是第{i + 1}条测试消息',
                        'timestamp': time.time()
                    }, 'test')
                    
                    time.sleep(1)  # 每秒发送一条
                
                # 发送测试完成事件
                yield RealtimeService.create_sse_response({
                    'type': 'test_complete',
                    'user_id': current_user_id,
                    'message': 'SSE连接测试完成',
                    'timestamp': time.time()
                }, 'test')
                
            except Exception as e:
                yield RealtimeService.create_sse_response({
                    'type': 'test_error',
                    'error': str(e),
                    'timestamp': time.time()
                }, 'error')
        
        return Response(
            test_stream(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Cache-Control'
            }
        )
        
    except Exception as e:
        return jsonify({'error': f'SSE测试失败: {str(e)}'}), 500


@bp.route('/realtime/cleanup', methods=['POST'])
@jwt_required()
@admin_required
def cleanup_connections():
    """
    清理过期连接（管理员功能）
    """
    try:
        max_age = request.json.get('max_age_seconds', 3600) if request.json else 3600
        
        # 获取清理前的统计
        before_stats = RealtimeService.get_connection_stats()
        
        # 执行清理
        RealtimeService.cleanup_old_connections(max_age)
        
        # 获取清理后的统计
        after_stats = RealtimeService.get_connection_stats()
        
        cleaned_count = before_stats['total_connections'] - after_stats['total_connections']
        
        return jsonify({
            'success': True,
            'message': f'清理完成，移除了{cleaned_count}个过期连接',
            'before': before_stats,
            'after': after_stats,
            'cleaned_count': cleaned_count
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'清理连接失败: {str(e)}'}), 500