"""
用户管理服务
"""
import re
import json
from datetime import datetime
from flask import current_app
from app.models.user import User, UserRole
from app import db


class UserService:
    """用户管理服务类"""
    
    @staticmethod
    def get_user_by_id(user_id):
        """根据ID获取用户"""
        if not user_id:
            return None
        try:
            if isinstance(user_id, str):
                user_id = int(user_id)
            return User.query.get(user_id)
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def get_users_paginated(page=1, per_page=20, search=None, role=None, is_active=None):
        """分页获取用户列表"""
        query = User.query
        
        # 搜索过滤
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                db.or_(
                    User.username.ilike(search_term),
                    User.email.ilike(search_term),
                    User.nickname.ilike(search_term)
                )
            )
        
        # 角色过滤
        if role:
            try:
                role_enum = UserRole(role)
                query = query.filter(User.role == role_enum)
            except ValueError:
                pass  # 忽略无效的角色值
        
        # 状态过滤
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        # 按创建时间倒序排列
        query = query.order_by(User.created_at.desc())
        
        return query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
    
    @staticmethod
    def update_user_profile(user_id, profile_data):
        """更新用户资料"""
        user = UserService.get_user_by_id(user_id)
        if not user:
            return None, "用户不存在"
        
        try:
            # 可更新的字段
            updatable_fields = ['nickname', 'email', 'avatar']
            updated_fields = []
            
            for field in updatable_fields:
                if field in profile_data:
                    value = profile_data[field]
                    
                    # 验证邮箱格式
                    if field == 'email' and value:
                        if not UserService._validate_email(value):
                            return None, "邮箱格式不正确"
                        
                        # 检查邮箱是否已被其他用户使用
                        existing_user = User.query.filter(
                            User.email == value,
                            User.id != user.id
                        ).first()
                        if existing_user:
                            return None, "邮箱已被其他用户使用"
                    
                    # 验证昵称长度
                    if field == 'nickname' and value:
                        if len(value) > 100:
                            return None, "昵称长度不能超过100个字符"
                    
                    # 验证头像URL
                    if field == 'avatar' and value:
                        if len(value) > 255:
                            return None, "头像URL长度不能超过255个字符"
                    
                    setattr(user, field, value)
                    updated_fields.append(field)
            
            # 更新偏好设置
            if 'preferences' in profile_data:
                preferences = profile_data['preferences']
                if isinstance(preferences, dict):
                    user.update_preferences(preferences)
                    updated_fields.append('preferences')
            
            if updated_fields:
                user.updated_at = datetime.utcnow()
                db.session.commit()
                return user, f"成功更新: {', '.join(updated_fields)}"
            else:
                return user, "没有需要更新的字段"
                
        except Exception as e:
            db.session.rollback()
            return None, f"更新失败: {str(e)}"
    
    @staticmethod
    def update_user_by_admin(user_id, admin_data, admin_user):
        """管理员更新用户信息"""
        user = UserService.get_user_by_id(user_id)
        if not user:
            return None, "用户不存在"
        
        # 检查权限：不能修改比自己权限高的用户
        if not UserService._can_modify_user(admin_user, user):
            return None, "权限不足，无法修改此用户"
        
        try:
            # 管理员可更新的字段
            admin_updatable_fields = ['username', 'nickname', 'email', 'avatar', 'role', 'is_active']
            updated_fields = []
            
            for field in admin_updatable_fields:
                if field in admin_data:
                    value = admin_data[field]
                    
                    # 验证用户名
                    if field == 'username' and value:
                        if not UserService._validate_username(value):
                            return None, "用户名格式不正确"
                        
                        existing_user = User.query.filter(
                            User.username == value,
                            User.id != user.id
                        ).first()
                        if existing_user:
                            return None, "用户名已被使用"
                    
                    # 验证邮箱
                    if field == 'email' and value:
                        if not UserService._validate_email(value):
                            return None, "邮箱格式不正确"
                        
                        existing_user = User.query.filter(
                            User.email == value,
                            User.id != user.id
                        ).first()
                        if existing_user:
                            return None, "邮箱已被使用"
                    
                    # 验证角色
                    if field == 'role' and value:
                        try:
                            role_enum = UserRole(value)
                            # 检查是否有权限设置此角色
                            if not UserService._can_set_role(admin_user, role_enum):
                                return None, f"权限不足，无法设置角色为 {value}"
                            value = role_enum
                        except ValueError:
                            return None, f"无效的角色值: {value}"
                    
                    setattr(user, field, value)
                    updated_fields.append(field)
            
            if updated_fields:
                user.updated_at = datetime.utcnow()
                db.session.commit()
                return user, f"成功更新: {', '.join(updated_fields)}"
            else:
                return user, "没有需要更新的字段"
                
        except Exception as e:
            db.session.rollback()
            return None, f"更新失败: {str(e)}"
    
    @staticmethod
    def delete_user(user_id, admin_user):
        """删除用户（软删除）"""
        user = UserService.get_user_by_id(user_id)
        if not user:
            return False, "用户不存在"
        
        # 检查权限
        if not UserService._can_modify_user(admin_user, user):
            return False, "权限不足，无法删除此用户"
        
        # 不能删除自己
        if user.id == admin_user.id:
            return False, "不能删除自己的账户"
        
        try:
            # 软删除：设置为非活跃状态
            user.is_active = False
            user.updated_at = datetime.utcnow()
            db.session.commit()
            return True, "用户已被禁用"
        except Exception as e:
            db.session.rollback()
            return False, f"删除失败: {str(e)}"
    
    @staticmethod
    def activate_user(user_id, admin_user):
        """激活用户"""
        user = UserService.get_user_by_id(user_id)
        if not user:
            return False, "用户不存在"
        
        # 检查权限
        if not UserService._can_modify_user(admin_user, user):
            return False, "权限不足，无法激活此用户"
        
        try:
            user.is_active = True
            user.updated_at = datetime.utcnow()
            db.session.commit()
            return True, "用户已激活"
        except Exception as e:
            db.session.rollback()
            return False, f"激活失败: {str(e)}"
    
    @staticmethod
    def get_user_statistics(user_id):
        """获取用户统计信息"""
        user = UserService.get_user_by_id(user_id)
        if not user:
            return None
        
        try:
            from app.models.conversation import Conversation
            from app.models.message import Message
            
            stats = {
                'total_conversations': Conversation.query.filter_by(user_id=user.id).count(),
                'total_messages': Message.query.join(Conversation).filter(
                    Conversation.user_id == user.id,
                    Message.role == 'user'
                ).count(),
                'login_count': user.login_count,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'account_age_days': (datetime.utcnow() - user.created_at).days if user.created_at else 0
            }
            
            return stats
        except Exception as e:
            current_app.logger.error(f"获取用户统计失败: {str(e)}")
            return None
    
    @staticmethod
    def _validate_email(email):
        """验证邮箱格式"""
        if not email:
            return False
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(email_pattern, email) is not None
    
    @staticmethod
    def _validate_username(username):
        """验证用户名格式"""
        if not username or len(username.strip()) < 3 or len(username) > 80:
            return False
        return re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', username) is not None
    
    @staticmethod
    def _can_modify_user(admin_user, target_user):
        """检查管理员是否可以修改目标用户"""
        # 超级管理员可以修改任何用户
        if admin_user.is_super_admin():
            return True
        
        # 普通管理员不能修改管理员和超级管理员
        if admin_user.is_admin() and not target_user.is_admin():
            return True
        
        return False
    
    @staticmethod
    def _can_set_role(admin_user, target_role):
        """检查管理员是否可以设置目标角色"""
        # 超级管理员可以设置任何角色
        if admin_user.is_super_admin():
            return True
        
        # 普通管理员只能设置普通用户角色
        if admin_user.is_admin() and target_role == UserRole.USER:
            return True
        
        return False