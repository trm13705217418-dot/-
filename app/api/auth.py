"""
认证相关API路由
"""
from flask import request, jsonify
from flask_jwt_extended import (
    create_access_token, 
    create_refresh_token, 
    jwt_required, 
    get_jwt_identity,
    get_jwt
)
from app.api import bp
from app.services.auth_service import AuthService
from app.utils.decorators import validate_json
from app.utils.security import validate_request_data, security_headers
from app import limiter


@bp.route('/auth/login', methods=['POST'])
@limiter.limit("10 per minute")
@validate_request_data(
    required_fields=['email', 'password'],
    max_length={'email': 254, 'password': 128}
)
@security_headers
def login():
    """用户登录"""
    from flask import current_app
    
    data = request.get_json()
    email = data.get('email').strip().lower()
    password = data.get('password')
    
    current_app.logger.info(f"登录尝试 - 邮箱: {email}, 密码长度: {len(password)}")
    
    # 验证用户凭据
    user = AuthService.authenticate_user(email, password)
    current_app.logger.info(f"认证结果: {'成功' if user else '失败'}")
    
    if not user:
        current_app.logger.info("返回401错误")
        return jsonify({
            'error': 'Invalid credentials',
            'message': '邮箱或密码错误'
        }), 401
    
    try:
        current_app.logger.info("开始生成tokens")
        # 生成JWT tokens
        tokens = AuthService.generate_tokens(user)
        access_token = tokens['access_token']
        refresh_token = tokens['refresh_token']
        current_app.logger.info("Tokens生成完成")
        
        current_app.logger.info("开始转换用户信息")
        user_dict = user.to_dict()
        current_app.logger.info("用户信息转换完成")
        
        response_data = {
            'message': '登录成功',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user_dict
        }
        current_app.logger.info("准备返回成功响应")
        
        return jsonify(response_data), 200
        
    except Exception as e:
        current_app.logger.error(f"登录处理异常: {str(e)}")
        import traceback
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'error': 'Internal Server Error',
            'message': '服务器内部错误'
        }), 500


@bp.route('/auth/register', methods=['POST'])
@limiter.limit("5 per minute")
@validate_request_data(
    required_fields=['username', 'email', 'password'],
    max_length={'username': 20, 'email': 254, 'password': 128}
)
@security_headers
def register():
    """用户注册"""
    data = request.get_json()
    username = data.get('username').strip()
    email = data.get('email').strip().lower()
    password = data.get('password')
    
    # 基本验证
    if len(username) < 3:
        return jsonify({
            'error': 'Validation Error',
            'message': '用户名至少需要3个字符'
        }), 400
    
    if len(password) < 6:
        return jsonify({
            'error': 'Validation Error',
            'message': '密码至少需要6个字符'
        }), 400
    
    # 注册用户
    user, error = AuthService.register_user(username, email, password)
    if not user:
        return jsonify({
            'error': 'Registration Error',
            'message': error
        }), 400
    
    # 生成JWT tokens
    access_token, refresh_token = AuthService.generate_tokens(user)
    
    return jsonify({
        'message': '注册成功',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 201


@bp.route('/auth/refresh', methods=['POST'])
@limiter.limit("20 per minute")
@jwt_required(refresh=True)
@security_headers
def refresh():
    """刷新访问令牌"""
    current_user_id = get_jwt_identity()
    
    # 验证用户是否存在
    user = AuthService.get_user_by_id(current_user_id)
    if not user:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在'
        }), 404
    
    # 生成新的访问令牌
    new_access_token = create_access_token(identity=str(user.id))
    
    return jsonify({
        'message': '令牌刷新成功',
        'access_token': new_access_token
    }), 200


@bp.route('/auth/logout', methods=['POST'])
@limiter.limit("30 per minute")
@jwt_required()
@security_headers
def logout():
    """用户登出"""
    from flask import request
    
    # 获取当前令牌
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    
    if token:
        # 将令牌添加到黑名单
        success, message = AuthService.revoke_token(token, 'access')
        if not success:
            return jsonify({
                'error': 'Logout Error',
                'message': message
            }), 400
    
    return jsonify({
        'message': '登出成功'
    }), 200


@bp.route('/auth/me', methods=['GET'])
@limiter.limit("100 per minute")
@jwt_required()
@security_headers
def get_current_user():
    """获取当前用户信息"""
    current_user_id = get_jwt_identity()
    user = AuthService.get_user_by_id(current_user_id)
    
    if not user:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'user': user.to_dict()
    }), 200


@bp.route('/auth/change-password', methods=['POST'])
@limiter.limit("5 per minute")
@jwt_required()
@validate_request_data(
    required_fields=['old_password', 'new_password'],
    max_length={'old_password': 128, 'new_password': 128}
)
@security_headers
def change_password():
    """修改密码"""
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    success, message = AuthService.change_password(current_user_id, old_password, new_password)
    
    if success:
        return jsonify({
            'message': message
        }), 200
    else:
        return jsonify({
            'error': 'Password Change Failed',
            'message': message
        }), 400


@bp.route('/auth/revoke-all-tokens', methods=['POST'])
@limiter.limit("3 per minute")
@jwt_required()
@security_headers
def revoke_all_tokens():
    """撤销用户的所有令牌"""
    current_user_id = get_jwt_identity()
    
    success, message = AuthService.revoke_all_user_tokens(current_user_id)
    
    if success:
        return jsonify({
            'message': message
        }), 200
    else:
        return jsonify({
            'error': 'Token Revocation Failed',
            'message': message
        }), 400