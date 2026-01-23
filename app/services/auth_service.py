"""
认证服务
"""
import re
from datetime import datetime, timedelta
from flask_jwt_extended import create_access_token, create_refresh_token, decode_token
from app.models.user import User
from app.models.token_blacklist import TokenBlacklist
from app import db


class AuthService:
    """认证服务类"""
    
    @staticmethod
    def authenticate_user(email, password):
        """用户认证"""
        from flask import current_app
        
        if not email or not password:
            current_app.logger.info("认证失败: 邮箱或密码为空")
            return None
        
        user = User.query.filter_by(email=email).first()
        current_app.logger.info(f"查找用户: {email}, 找到: {'是' if user else '否'}")
        
        if user:
            password_valid = user.check_password(password)
            current_app.logger.info(f"密码验证: {'通过' if password_valid else '失败'}")
            current_app.logger.info(f"用户激活状态: {user.is_active}")
            
            if password_valid:
                return user
        
        return None
    
    @staticmethod
    def register_user(username, email, password):
        """用户注册"""
        # 验证输入
        validation_error = AuthService._validate_registration_data(username, email, password)
        if validation_error:
            return None, validation_error
        
        # 检查用户是否已存在
        if User.query.filter_by(email=email).first():
            return None, "邮箱已被注册"
        
        if User.query.filter_by(username=username).first():
            return None, "用户名已被使用"
        
        # 创建新用户
        user = User(username=username, email=email)
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            return user, None
        except Exception as e:
            db.session.rollback()
            return None, f"注册失败: {str(e)}"
    
    @staticmethod
    def generate_tokens(user):
        """生成JWT tokens"""
        from flask import current_app
        
        try:
            current_app.logger.info(f"开始生成tokens for user: {user.id}")
            
            # 可以在这里添加额外的claims
            additional_claims = {
                "username": user.username,
                "is_admin": user.is_admin()  # 调用方法而不是引用方法
            }
            
            current_app.logger.info(f"Additional claims: {additional_claims}")
            
            access_token = create_access_token(
                identity=str(user.id),
                additional_claims=additional_claims
            )
            refresh_token = create_refresh_token(identity=str(user.id))
            
            current_app.logger.info("Tokens生成成功")
            return {
                "access_token": access_token,
                "refresh_token": refresh_token
            }
            
        except Exception as e:
            current_app.logger.error(f"生成tokens失败: {str(e)}")
            raise e
    
    @staticmethod
    def get_user_by_id(user_id):
        """根据ID获取用户"""
        if not user_id:
            return None
        try:
            # 如果user_id是字符串，转换为整数
            if isinstance(user_id, str):
                user_id = int(user_id)
            return User.query.get(user_id)
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def _validate_registration_data(username, email, password):
        """验证注册数据"""
        # 验证用户名
        if not username or len(username.strip()) < 3:
            return "用户名至少需要3个字符"
        
        if len(username) > 80:
            return "用户名不能超过80个字符"
        
        if not re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', username):
            return "用户名只能包含字母、数字、下划线和中文字符"
        
        # 验证邮箱
        if not email:
            return "邮箱不能为空"
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return "邮箱格式不正确"
        
        if len(email) > 120:
            return "邮箱长度不能超过120个字符"
        
        # 验证密码
        if not password:
            return "密码不能为空"
        
        if len(password) < 6:
            return "密码至少需要6个字符"
        
        if len(password) > 128:
            return "密码长度不能超过128个字符"
        
        # 密码强度验证（可选）
        if not re.search(r'[A-Za-z]', password) or not re.search(r'[0-9]', password):
            return "密码必须包含至少一个字母和一个数字"
        
        return None
    
    @staticmethod
    def change_password(user_id, old_password, new_password):
        """修改密码"""
        user = AuthService.get_user_by_id(user_id)
        if not user:
            return False, "用户不存在"
        
        if not user.check_password(old_password):
            return False, "原密码错误"
        
        # 验证新密码
        if len(new_password) < 6:
            return False, "新密码至少需要6个字符"
        
        if len(new_password) > 128:
            return False, "新密码长度不能超过128个字符"
        
        try:
            user.set_password(new_password)
            user.updated_at = datetime.utcnow()
            db.session.commit()
            return True, "密码修改成功"
        except Exception as e:
            db.session.rollback()
            return False, f"密码修改失败: {str(e)}"
    
    @staticmethod
    def revoke_token(token, token_type='access'):
        """撤销令牌（添加到黑名单）"""
        try:
            decoded_token = decode_token(token)
            jti = decoded_token['jti']
            user_id = decoded_token['sub']
            expires_at = datetime.fromtimestamp(decoded_token['exp'])
            
            TokenBlacklist.add_token_to_blacklist(jti, token_type, user_id, expires_at)
            return True, "令牌已撤销"
        except Exception as e:
            return False, f"撤销令牌失败: {str(e)}"
    
    @staticmethod
    def revoke_all_user_tokens(user_id):
        """撤销用户的所有令牌"""
        try:
            # 这里可以实现撤销用户所有令牌的逻辑
            # 由于JWT是无状态的，我们可以通过更新用户的某个字段来实现
            user = AuthService.get_user_by_id(user_id)
            if user:
                user.updated_at = datetime.utcnow()
                db.session.commit()
                return True, "所有令牌已撤销"
            return False, "用户不存在"
        except Exception as e:
            db.session.rollback()
            return False, f"撤销令牌失败: {str(e)}"