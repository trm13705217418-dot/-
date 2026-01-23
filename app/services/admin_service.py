"""
管理后台服务
提供管理员功能的业务逻辑
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import func, desc, and_, or_
from flask import current_app
from app import db
from app.models.user import User, UserRole
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.feedback import MessageFeedback
from app.services.realtime_service import RealtimeService


class AdminService:
    """管理后台服务类"""
    
    @staticmethod
    def get_system_overview() -> Dict[str, Any]:
        """
        获取系统概览统计
        
        Returns:
            系统统计数据
        """
        try:
            # 用户统计
            total_users = User.query.count()
            active_users = User.query.filter_by(is_active=True).count()
            admin_users = User.query.filter(User.role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN])).count()
            
            # 最近7天新注册用户
            week_ago = datetime.now() - timedelta(days=7)
            new_users_week = User.query.filter(User.created_at >= week_ago).count()
            
            # 对话统计
            total_conversations = Conversation.query.count()
            active_conversations = Conversation.query.filter(
                Conversation.updated_at >= datetime.now() - timedelta(days=1)
            ).count()
            
            # 消息统计
            total_messages = Message.query.count()
            user_messages = Message.query.filter_by(role='user').count()
            ai_messages = Message.query.filter_by(role='assistant').count()
            
            # 今日消息数
            today = datetime.now().date()
            today_messages = Message.query.filter(
                func.date(Message.timestamp) == today
            ).count()
            
            # 反馈统计
            total_feedbacks = MessageFeedback.query.count()
            positive_feedbacks = MessageFeedback.query.filter_by(feedback_type='like').count()
            negative_feedbacks = MessageFeedback.query.filter_by(feedback_type='dislike').count()
            
            # 实时连接统计
            realtime_stats = RealtimeService.get_connection_stats()
            
            return {
                'users': {
                    'total': total_users,
                    'active': active_users,
                    'admins': admin_users,
                    'new_this_week': new_users_week,
                    'active_rate': round((active_users / total_users * 100) if total_users > 0 else 0, 1)
                },
                'conversations': {
                    'total': total_conversations,
                    'active_today': active_conversations,
                    'avg_per_user': round(total_conversations / total_users if total_users > 0 else 0, 1)
                },
                'messages': {
                    'total': total_messages,
                    'user_messages': user_messages,
                    'ai_messages': ai_messages,
                    'today': today_messages,
                    'avg_per_conversation': round(total_messages / total_conversations if total_conversations > 0 else 0, 1)
                },
                'feedback': {
                    'total': total_feedbacks,
                    'positive': positive_feedbacks,
                    'negative': negative_feedbacks,
                    'positive_rate': round((positive_feedbacks / total_feedbacks * 100) if total_feedbacks > 0 else 0, 1)
                },
                'realtime': realtime_stats,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            current_app.logger.error(f"获取系统概览失败: {str(e)}")
            raise Exception(f"获取系统概览失败: {str(e)}")
    
    @staticmethod
    def get_user_management_data(page: int = 1, per_page: int = 20, search: str = None, 
                               role_filter: str = None, status_filter: str = None) -> Dict[str, Any]:
        """
        获取用户管理数据
        
        Args:
            page: 页码
            per_page: 每页数量
            search: 搜索关键词
            role_filter: 角色筛选
            status_filter: 状态筛选
            
        Returns:
            用户管理数据
        """
        try:
            query = User.query
            
            # 搜索过滤
            if search:
                search_pattern = f"%{search}%"
                query = query.filter(
                    or_(
                        User.username.ilike(search_pattern),
                        User.email.ilike(search_pattern)
                    )
                )
            
            # 角色过滤
            if role_filter and role_filter != 'all':
                if role_filter == 'admin':
                    query = query.filter(User.role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN]))
                elif role_filter == 'user':
                    query = query.filter_by(role=UserRole.USER)
            
            # 状态过滤
            if status_filter and status_filter != 'all':
                if status_filter == 'active':
                    query = query.filter_by(is_active=True)
                elif status_filter == 'inactive':
                    query = query.filter_by(is_active=False)
            
            # 分页查询
            pagination = query.order_by(desc(User.created_at)).paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            users = []
            for user in pagination.items:
                # 获取用户统计信息
                user_conversations = Conversation.query.filter_by(user_id=user.id).count()
                user_messages = Message.query.join(Conversation).filter(
                    Conversation.user_id == user.id,
                    Message.role == 'user'
                ).count()
                
                last_activity = None
                last_conv = Conversation.query.filter_by(user_id=user.id).order_by(
                    desc(Conversation.updated_at)
                ).first()
                if last_conv:
                    last_activity = last_conv.updated_at.isoformat()
                
                users.append({
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.role.value if user.role else 'USER',
                    'is_active': user.is_active,
                    'created_at': user.created_at.isoformat(),
                    'last_activity': last_activity,
                    'stats': {
                        'conversations': user_conversations,
                        'messages': user_messages
                    }
                })
            
            return {
                'users': users,
                'pagination': {
                    'page': pagination.page,
                    'pages': pagination.pages,
                    'per_page': pagination.per_page,
                    'total': pagination.total,
                    'has_next': pagination.has_next,
                    'has_prev': pagination.has_prev
                },
                'filters': {
                    'search': search,
                    'role_filter': role_filter,
                    'status_filter': status_filter
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"获取用户管理数据失败: {str(e)}")
            raise Exception(f"获取用户管理数据失败: {str(e)}")
    
    @staticmethod
    def update_user_status(user_id: int, is_active: bool) -> Dict[str, Any]:
        """
        更新用户状态
        
        Args:
            user_id: 用户ID
            is_active: 是否激活
            
        Returns:
            更新结果
        """
        try:
            user = User.query.get(user_id)
            if not user:
                raise ValueError(f"用户 {user_id} 不存在")
            
            old_status = user.is_active
            user.is_active = is_active
            db.session.commit()
            
            current_app.logger.info(f"管理员更新用户 {user_id} 状态: {old_status} -> {is_active}")
            
            return {
                'user_id': user_id,
                'username': user.username,
                'old_status': old_status,
                'new_status': is_active,
                'updated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"更新用户状态失败: {str(e)}")
            raise Exception(f"更新用户状态失败: {str(e)}")
    
    @staticmethod
    def update_user_role(user_id: int, new_role: str) -> Dict[str, Any]:
        """
        更新用户角色
        
        Args:
            user_id: 用户ID
            new_role: 新角色
            
        Returns:
            更新结果
        """
        try:
            user = User.query.get(user_id)
            if not user:
                raise ValueError(f"用户 {user_id} 不存在")
            
            # 验证角色
            valid_roles = ['USER', 'ADMIN', 'SUPER_ADMIN']
            if new_role not in valid_roles:
                raise ValueError(f"无效的角色: {new_role}")
            
            old_role = user.role.value if user.role else 'USER'
            user.role = UserRole[new_role]
            db.session.commit()
            
            current_app.logger.info(f"管理员更新用户 {user_id} 角色: {old_role} -> {new_role}")
            
            return {
                'user_id': user_id,
                'username': user.username,
                'old_role': old_role,
                'new_role': new_role,
                'updated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"更新用户角色失败: {str(e)}")
            raise Exception(f"更新用户角色失败: {str(e)}")
    
    @staticmethod
    def get_content_management_data(page: int = 1, per_page: int = 20, 
                                  content_type: str = 'conversations') -> Dict[str, Any]:
        """
        获取内容管理数据
        
        Args:
            page: 页码
            per_page: 每页数量
            content_type: 内容类型 (conversations, messages, feedback)
            
        Returns:
            内容管理数据
        """
        try:
            if content_type == 'conversations':
                return AdminService._get_conversations_data(page, per_page)
            elif content_type == 'messages':
                return AdminService._get_messages_data(page, per_page)
            elif content_type == 'feedback':
                return AdminService._get_feedback_data(page, per_page)
            else:
                raise ValueError(f"不支持的内容类型: {content_type}")
                
        except Exception as e:
            current_app.logger.error(f"获取内容管理数据失败: {str(e)}")
            raise Exception(f"获取内容管理数据失败: {str(e)}")
    
    @staticmethod
    def _get_conversations_data(page: int, per_page: int) -> Dict[str, Any]:
        """获取对话管理数据"""
        pagination = Conversation.query.order_by(desc(Conversation.updated_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        conversations = []
        for conv in pagination.items:
            user = User.query.get(conv.user_id)
            message_count = Message.query.filter_by(conversation_id=conv.id).count()
            
            conversations.append({
                'id': conv.id,
                'title': conv.title,
                'user': {
                    'id': user.id if user else None,
                    'username': user.username if user else 'Unknown',
                    'email': user.email if user else 'Unknown'
                },
                'message_count': message_count,
                'created_at': conv.created_at.isoformat(),
                'updated_at': conv.updated_at.isoformat()
            })
        
        return {
            'conversations': conversations,
            'pagination': {
                'page': pagination.page,
                'pages': pagination.pages,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }
    
    @staticmethod
    def _get_messages_data(page: int, per_page: int) -> Dict[str, Any]:
        """获取消息管理数据"""
        pagination = Message.query.order_by(desc(Message.timestamp)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        messages = []
        for msg in pagination.items:
            conversation = Conversation.query.get(msg.conversation_id)
            user = User.query.get(conversation.user_id) if conversation else None
            
            messages.append({
                'id': msg.id,
                'role': msg.role,
                'content': msg.content[:200] + '...' if len(msg.content) > 200 else msg.content,
                'full_content_length': len(msg.content),
                'conversation': {
                    'id': conversation.id if conversation else None,
                    'title': conversation.title if conversation else 'Unknown'
                },
                'user': {
                    'id': user.id if user else None,
                    'username': user.username if user else 'Unknown'
                },
                'timestamp': msg.timestamp.isoformat()
            })
        
        return {
            'messages': messages,
            'pagination': {
                'page': pagination.page,
                'pages': pagination.pages,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }
    
    @staticmethod
    def _get_feedback_data(page: int, per_page: int) -> Dict[str, Any]:
        """获取反馈管理数据"""
        pagination = MessageFeedback.query.order_by(desc(MessageFeedback.created_at)).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        feedbacks = []
        for feedback in pagination.items:
            message = Message.query.get(feedback.message_id)
            user = User.query.get(feedback.user_id)
            
            feedbacks.append({
                'id': feedback.id,
                'feedback_type': feedback.feedback_type,
                'comment': feedback.comment,
                'message': {
                    'id': message.id if message else None,
                    'content': message.content[:100] + '...' if message and len(message.content) > 100 else (message.content if message else 'Unknown'),
                    'role': message.role if message else 'Unknown'
                },
                'user': {
                    'id': user.id if user else None,
                    'username': user.username if user else 'Unknown'
                },
                'created_at': feedback.created_at.isoformat()
            })
        
        return {
            'feedbacks': feedbacks,
            'pagination': {
                'page': pagination.page,
                'pages': pagination.pages,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }
    
    @staticmethod
    def get_system_health() -> Dict[str, Any]:
        """
        获取系统健康状态
        
        Returns:
            系统健康数据
        """
        try:
            # 数据库连接测试
            db_healthy = True
            db_error = None
            try:
                db.session.execute('SELECT 1')
            except Exception as e:
                db_healthy = False
                db_error = str(e)
            
            # 实时连接状态
            realtime_stats = RealtimeService.get_connection_stats()
            
            # 最近错误日志（这里简化，实际可以从日志文件读取）
            recent_errors = []  # 可以扩展为从日志系统获取
            
            # 系统资源（简化版本）
            try:
                import psutil
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                
                system_metrics = {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'disk_percent': disk.percent
                }
            except ImportError:
                system_metrics = {
                    'note': 'System metrics unavailable (psutil not installed)'
                }
            
            return {
                'database': {
                    'healthy': db_healthy,
                    'error': db_error
                },
                'realtime': {
                    'active_connections': realtime_stats['total_connections'],
                    'unique_users': realtime_stats['unique_users']
                },
                'system': system_metrics,
                'errors': recent_errors,
                'timestamp': datetime.now().isoformat(),
                'status': 'healthy' if db_healthy and system_metrics.get('cpu_percent', 0) < 80 and system_metrics.get('memory_percent', 0) < 80 else 'warning'
            }
            
        except Exception as e:
            current_app.logger.error(f"获取系统健康状态失败: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }