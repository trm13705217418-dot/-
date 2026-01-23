"""
装饰器工具
"""
from functools import wraps
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.auth_service import AuthService


def validate_json(required_fields=None):
    """验证JSON请求数据的装饰器"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 检查Content-Type
            if not request.is_json:
                return jsonify({
                    'error': 'Bad Request',
                    'message': '请求必须是JSON格式'
                }), 400
            
            # 获取JSON数据
            data = request.get_json()
            if not data:
                return jsonify({
                    'error': 'Bad Request',
                    'message': '请求体不能为空'
                }), 400
            
            # 验证必需字段
            if required_fields:
                missing_fields = []
                for field in required_fields:
                    if field not in data or not data.get(field):
                        missing_fields.append(field)
                
                if missing_fields:
                    return jsonify({
                        'error': 'Validation Error',
                        'message': f'缺少必需字段: {", ".join(missing_fields)}'
                    }), 400
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def admin_required(f):
    """管理员权限验证装饰器"""
    @wraps(f)
    @jwt_required()
    def decorated_function(*args, **kwargs):
        current_user_id = get_jwt_identity()
        user = AuthService.get_user_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': 'User Not Found',
                'message': '用户不存在'
            }), 404
        
        if not user.is_admin():
            return jsonify({
                'error': 'Forbidden',
                'message': '需要管理员权限'
            }), 403
        
        return f(*args, **kwargs)
    return decorated_function


def optional_jwt(f):
    """可选JWT验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # 尝试验证JWT
            jwt_required()(lambda: None)()
            current_user_id = get_jwt_identity()
            user = AuthService.get_user_by_id(current_user_id) if current_user_id else None
        except:
            # JWT验证失败，设置为匿名用户
            user = None
        
        # 将用户信息传递给视图函数
        return f(current_user=user, *args, **kwargs)
    return decorated_function