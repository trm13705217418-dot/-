"""
管理员相关API路由
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from app.api import bp
from app.utils.decorators import admin_required
from app.utils.security import validate_request_data, security_headers
from app.models.token_blacklist import TokenBlacklist
from app.models.user import User, UserRole
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.feedback import MessageFeedback
from app.services.realtime_service import RealtimeService
from app.services.admin_service import AdminService
from app import db, limiter


@bp.route('/admin/users', methods=['GET'])
@admin_required
def get_all_users():
    """获取所有用户列表（管理员）"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        users = User.query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'total': users.total,
            'pages': users.pages,
            'current_page': page,
            'per_page': per_page
        }), 200
    except Exception as e:
        return jsonify({
            'error': 'Database Error',
            'message': str(e)
        }), 500


@bp.route('/admin/stats', methods=['GET'])
@admin_required
def get_system_stats():
    """获取系统统计信息（管理员）"""
    try:
        from app.models.conversation import Conversation
        from app.models.message import Message
        
        stats = {
            'total_users': User.query.count(),
            'total_conversations': Conversation.query.count(),
            'total_messages': Message.query.count(),
            'blacklisted_tokens': TokenBlacklist.query.count()
        }
        
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({
            'error': 'Database Error',
            'message': str(e)
        }), 500


@bp.route('/admin/overview', methods=['GET'])
@limiter.limit("200 per minute")
@admin_required
@security_headers
def get_system_overview():
    """获取系统概览统计"""
    try:
        overview = AdminService.get_system_overview()
        return jsonify({
            'success': True,
            'data': overview
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取系统概览失败: {str(e)}'}), 500


@bp.route('/admin/users/management', methods=['GET'])
@admin_required
def get_user_management():
    """获取用户管理数据"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        search = request.args.get('search', '').strip()
        role_filter = request.args.get('role', 'all')
        status_filter = request.args.get('status', 'all')
        
        if page < 1:
            return jsonify({'error': '页码必须大于0'}), 400
        
        data = AdminService.get_user_management_data(
            page=page,
            per_page=per_page,
            search=search if search else None,
            role_filter=role_filter,
            status_filter=status_filter
        )
        
        return jsonify({
            'success': True,
            'data': data
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取用户管理数据失败: {str(e)}'}), 500


@bp.route('/admin/users/<int:user_id>/status', methods=['PUT'])
@limiter.limit("50 per minute")
@admin_required
@validate_request_data(
    required_fields=['is_active']
)
@security_headers
def update_user_status_new(user_id):
    """更新用户状态（新版本）"""
    try:
        data = request.get_json()
        if not data or 'is_active' not in data:
            return jsonify({'error': '请提供is_active参数'}), 400
        
        is_active = data['is_active']
        if not isinstance(is_active, bool):
            return jsonify({'error': 'is_active必须是布尔值'}), 400
        
        result = AdminService.update_user_status(user_id, is_active)
        
        return jsonify({
            'success': True,
            'message': f'用户状态更新成功',
            'data': result
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'更新用户状态失败: {str(e)}'}), 500


@bp.route('/admin/users/<int:user_id>/role', methods=['PUT'])
@admin_required
def update_user_role_new(user_id):
    """更新用户角色（新版本）"""
    try:
        data = request.get_json()
        if not data or 'role' not in data:
            return jsonify({'error': '请提供role参数'}), 400
        
        new_role = data['role'].upper()
        valid_roles = ['USER', 'ADMIN', 'SUPER_ADMIN']
        
        if new_role not in valid_roles:
            return jsonify({'error': f'无效的角色，支持的角色: {valid_roles}'}), 400
        
        result = AdminService.update_user_role(user_id, new_role)
        
        return jsonify({
            'success': True,
            'message': f'用户角色更新成功',
            'data': result
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'更新用户角色失败: {str(e)}'}), 500


@bp.route('/admin/content/<content_type>', methods=['GET'])
@admin_required
def get_content_management(content_type):
    """获取内容管理数据"""
    try:
        valid_types = ['conversations', 'messages', 'feedback']
        if content_type not in valid_types:
            return jsonify({'error': f'无效的内容类型，支持: {valid_types}'}), 400
        
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        if page < 1:
            return jsonify({'error': '页码必须大于0'}), 400
        
        data = AdminService.get_content_management_data(
            page=page,
            per_page=per_page,
            content_type=content_type
        )
        
        return jsonify({
            'success': True,
            'data': data,
            'content_type': content_type
        }), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'获取内容管理数据失败: {str(e)}'}), 500


@bp.route('/admin/cleanup-tokens', methods=['POST'])
@admin_required
def cleanup_expired_tokens():
    """清理过期的黑名单令牌（管理员）"""
    try:
        cleaned_count = TokenBlacklist.cleanup_expired_tokens()
        return jsonify({
            'message': f'已清理 {cleaned_count} 个过期令牌'
        }), 200
    except Exception as e:
        return jsonify({
            'error': 'Cleanup Error',
            'message': str(e)
        }), 500


@bp.route('/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_detail(user_id):
    """获取用户详细信息（管理员）"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), 404
        
        # 获取用户统计信息
        user_stats = {
            'conversation_count': Conversation.query.filter_by(user_id=user_id).count(),
            'message_count': Message.query.join(Conversation).filter(Conversation.user_id == user_id).count(),
            'feedback_count': MessageFeedback.query.filter_by(user_id=user_id).count(),
            'last_login': user.last_login_at.isoformat() if user.last_login_at else None,
            'account_created': user.created_at.isoformat() if user.created_at else None
        }
        
        user_data = user.to_dict()
        user_data['statistics'] = user_stats
        
        return jsonify({'user': user_data}), 200
        
    except Exception as e:
        return jsonify({'error': f'获取用户详情失败: {str(e)}'}), 500


@bp.route('/admin/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user_admin(user_id):
    """更新用户信息（管理员）"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({'error': '请提供有效的JSON数据'}), 400
        
        # 可更新的字段
        updatable_fields = ['username', 'email', 'nickname', 'role', 'is_active']
        updated_fields = []
        
        for field in updatable_fields:
            if field in data:
                if field == 'role':
                    # 验证角色值
                    try:
                        role_value = UserRole(data[field]) if isinstance(data[field], str) else data[field]
                        setattr(user, field, role_value)
                        updated_fields.append(field)
                    except ValueError:
                        return jsonify({'error': f'无效的角色值: {data[field]}'}), 400
                else:
                    setattr(user, field, data[field])
                    updated_fields.append(field)
        
        if updated_fields:
            user.updated_at = datetime.now()
            db.session.commit()
            
            return jsonify({
                'message': f'用户信息更新成功',
                'updated_fields': updated_fields,
                'user': user.to_dict()
            }), 200
        else:
            return jsonify({'message': '没有字段需要更新'}), 200
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'更新用户信息失败: {str(e)}'}), 500


@bp.route('/admin/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user_admin(user_id):
    """删除用户（管理员）"""
    try:
        current_user_id = get_jwt_identity()
        if str(current_user_id) == str(user_id):
            return jsonify({'error': '不能删除自己的账户'}), 400
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': '用户不存在'}), 404
        
        # 软删除：设置为非活跃状态
        user.is_active = False
        user.updated_at = datetime.now()
        db.session.commit()
        
        return jsonify({'message': f'用户 {user.username} 已被禁用'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'删除用户失败: {str(e)}'}), 500


@bp.route('/admin/dashboard', methods=['GET'])
@admin_required
def get_dashboard_stats():
    """获取管理后台仪表板统计信息"""
    try:
        # 基础统计
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        total_conversations = Conversation.query.count()
        total_messages = Message.query.count()
        total_feedbacks = MessageFeedback.query.count()
        
        # 最近7天的用户注册统计
        seven_days_ago = datetime.now() - timedelta(days=7)
        recent_users = User.query.filter(User.created_at >= seven_days_ago).count()
        
        # 最近7天的对话统计
        recent_conversations = Conversation.query.filter(Conversation.created_at >= seven_days_ago).count()
        
        # 用户角色分布
        role_stats = db.session.query(
            User.role, func.count(User.id)
        ).group_by(User.role).all()
        
        role_distribution = {str(role): count for role, count in role_stats}
        
        # 反馈统计
        feedback_stats = db.session.query(
            MessageFeedback.feedback_type, func.count(MessageFeedback.id)
        ).group_by(MessageFeedback.feedback_type).all()
        
        feedback_distribution = {feedback_type: count for feedback_type, count in feedback_stats}
        
        # 实时连接统计
        realtime_stats = RealtimeService.get_connection_stats()
        
        dashboard_data = {
            'overview': {
                'total_users': total_users,
                'active_users': active_users,
                'total_conversations': total_conversations,
                'total_messages': total_messages,
                'total_feedbacks': total_feedbacks
            },
            'recent_activity': {
                'new_users_7d': recent_users,
                'new_conversations_7d': recent_conversations
            },
            'distributions': {
                'user_roles': role_distribution,
                'feedback_types': feedback_distribution
            },
            'realtime': realtime_stats,
            'generated_at': datetime.now().isoformat()
        }
        
        return jsonify(dashboard_data), 200
        
    except Exception as e:
        return jsonify({'error': f'获取仪表板数据失败: {str(e)}'}), 500


@bp.route('/admin/conversations', methods=['GET'])
@admin_required
def get_all_conversations():
    """获取所有对话列表（管理员）"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        user_id = request.args.get('user_id', type=int)
        
        query = Conversation.query
        
        # 按用户筛选
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        # 分页查询
        conversations = query.order_by(desc(Conversation.updated_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        # 获取对话详情
        conversation_list = []
        for conv in conversations.items:
            conv_data = conv.to_dict()
            
            # 添加用户信息
            user = User.query.get(conv.user_id)
            conv_data['user'] = {
                'id': user.id,
                'username': user.username,
                'email': user.email
            } if user else None
            
            # 添加消息统计
            message_count = Message.query.filter_by(conversation_id=conv.id).count()
            conv_data['message_count'] = message_count
            
            conversation_list.append(conv_data)
        
        return jsonify({
            'conversations': conversation_list,
            'pagination': {
                'page': conversations.page,
                'pages': conversations.pages,
                'per_page': conversations.per_page,
                'total': conversations.total,
                'has_next': conversations.has_next,
                'has_prev': conversations.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取对话列表失败: {str(e)}'}), 500


@bp.route('/admin/conversations/<int:conversation_id>', methods=['DELETE'])
@admin_required
def delete_conversation_admin(conversation_id):
    """删除对话（管理员）"""
    try:
        conversation = Conversation.query.get(conversation_id)
        if not conversation:
            return jsonify({'error': '对话不存在'}), 404
        
        # 删除对话（级联删除消息和反馈）
        db.session.delete(conversation)
        db.session.commit()
        
        return jsonify({'message': f'对话 {conversation_id} 已删除'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'删除对话失败: {str(e)}'}), 500


@bp.route('/admin/messages', methods=['GET'])
@admin_required
def get_recent_messages():
    """获取最近的消息列表（管理员）"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 200)
        role = request.args.get('role')  # 'user' 或 'assistant'
        
        query = Message.query
        
        # 按角色筛选
        if role in ['user', 'assistant']:
            query = query.filter_by(role=role)
        
        # 分页查询
        messages = query.order_by(desc(Message.timestamp)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        # 获取消息详情
        message_list = []
        for msg in messages.items:
            msg_data = msg.to_dict()
            
            # 添加对话信息
            conversation = Conversation.query.get(msg.conversation_id)
            if conversation:
                user = User.query.get(conversation.user_id)
                msg_data['conversation'] = {
                    'id': conversation.id,
                    'title': conversation.title,
                    'user': {
                        'id': user.id,
                        'username': user.username
                    } if user else None
                }
            
            # 添加反馈统计
            feedback_count = MessageFeedback.query.filter_by(message_id=msg.id).count()
            msg_data['feedback_count'] = feedback_count
            
            message_list.append(msg_data)
        
        return jsonify({
            'messages': message_list,
            'pagination': {
                'page': messages.page,
                'pages': messages.pages,
                'per_page': messages.per_page,
                'total': messages.total,
                'has_next': messages.has_next,
                'has_prev': messages.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取消息列表失败: {str(e)}'}), 500


@bp.route('/admin/system/health', methods=['GET'])
@admin_required
def get_system_health():
    """获取系统健康状态"""
    try:
        health_data = AdminService.get_system_health()
        
        # 根据健康状态设置HTTP状态码
        status_code = 200
        if health_data.get('status') == 'warning':
            status_code = 200  # 警告状态仍返回200，但在响应中标明
        elif health_data.get('status') == 'error':
            status_code = 503  # 服务不可用
        
        return jsonify({
            'success': True,
            'data': health_data
        }), status_code
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'获取系统健康状态失败: {str(e)}',
            'status': 'error'
        }), 500


@bp.route('/admin/stats/activity', methods=['GET'])
@admin_required
def get_activity_stats():
    """获取活动统计数据"""
    try:
        from datetime import datetime, timedelta
        from sqlalchemy import func
        from app.models.user import User
        from app.models.conversation import Conversation
        from app.models.message import Message
        
        # 获取时间范围参数
        days = request.args.get('days', 7, type=int)
        if days < 1 or days > 365:
            return jsonify({'error': '天数范围必须在1-365之间'}), 400
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 每日用户注册统计
        daily_registrations = db.session.query(
            func.date(User.created_at).label('date'),
            func.count(User.id).label('count')
        ).filter(
            User.created_at >= start_date
        ).group_by(
            func.date(User.created_at)
        ).order_by('date').all()
        
        # 每日对话创建统计
        daily_conversations = db.session.query(
            func.date(Conversation.created_at).label('date'),
            func.count(Conversation.id).label('count')
        ).filter(
            Conversation.created_at >= start_date
        ).group_by(
            func.date(Conversation.created_at)
        ).order_by('date').all()
        
        # 每日消息统计
        daily_messages = db.session.query(
            func.date(Message.timestamp).label('date'),
            func.count(Message.id).label('count')
        ).filter(
            Message.timestamp >= start_date
        ).group_by(
            func.date(Message.timestamp)
        ).order_by('date').all()
        
        # 格式化数据
        registrations_data = [
            {'date': str(item.date), 'count': item.count}
            for item in daily_registrations
        ]
        
        conversations_data = [
            {'date': str(item.date), 'count': item.count}
            for item in daily_conversations
        ]
        
        messages_data = [
            {'date': str(item.date), 'count': item.count}
            for item in daily_messages
        ]
        
        return jsonify({
            'success': True,
            'data': {
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': days
                },
                'registrations': registrations_data,
                'conversations': conversations_data,
                'messages': messages_data
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取活动统计失败: {str(e)}'}), 500


@bp.route('/admin/system/logs', methods=['GET'])
@admin_required
def get_system_logs():
    """获取系统日志（管理员）"""
    try:
        # 这里可以实现日志读取功能
        # 目前返回一个简化的日志信息
        
        logs = [
            {
                'timestamp': datetime.now().isoformat(),
                'level': 'INFO',
                'message': '系统运行正常',
                'source': 'system'
            },
            {
                'timestamp': (datetime.now() - timedelta(minutes=5)).isoformat(),
                'level': 'INFO',
                'message': f'当前活跃连接: {RealtimeService.get_connection_stats()["total_connections"]}',
                'source': 'realtime'
            }
        ]
        
        return jsonify({
            'logs': logs,
            'message': '日志功能正在开发中，当前显示模拟数据'
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'获取系统日志失败: {str(e)}'}), 500