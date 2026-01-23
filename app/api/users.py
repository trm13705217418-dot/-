"""
用户相关API路由
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import bp
from app.services.user_service import UserService
from app.services.auth_service import AuthService
from app.utils.decorators import validate_json, admin_required


@bp.route('/users/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """获取当前用户资料"""
    user_id = get_jwt_identity()
    user = UserService.get_user_by_id(user_id)
    
    if not user:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'user': user.to_dict()
    }), 200


@bp.route('/users/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """更新当前用户资料"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': 'Bad Request',
            'message': '请求体不能为空'
        }), 400
    
    user, message = UserService.update_user_profile(user_id, data)
    
    if not user:
        return jsonify({
            'error': 'Update Failed',
            'message': message
        }), 400
    
    return jsonify({
        'message': message,
        'user': user.to_dict()
    }), 200


@bp.route('/users/statistics', methods=['GET'])
@jwt_required()
def get_user_statistics():
    """获取当前用户统计信息"""
    user_id = get_jwt_identity()
    stats = UserService.get_user_statistics(user_id)
    
    if stats is None:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在或获取统计信息失败'
        }), 404
    
    return jsonify({
        'statistics': stats
    }), 200


@bp.route('/users', methods=['GET'])
@admin_required
def get_users():
    """获取用户列表（管理员）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '').strip()
    role = request.args.get('role', '').strip()
    is_active = request.args.get('is_active')
    
    # 处理is_active参数
    if is_active is not None:
        is_active = is_active.lower() in ['true', '1', 'yes']
    
    # 限制每页数量
    per_page = min(per_page, 100)
    
    try:
        pagination = UserService.get_users_paginated(
            page=page,
            per_page=per_page,
            search=search if search else None,
            role=role if role else None,
            is_active=is_active
        )
        
        return jsonify({
            'users': [user.to_dict() for user in pagination.items],
            'pagination': {
                'total': pagination.total,
                'pages': pagination.pages,
                'current_page': page,
                'per_page': per_page,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
    except Exception as e:
        return jsonify({
            'error': 'Database Error',
            'message': str(e)
        }), 500


@bp.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_by_id(user_id):
    """根据ID获取用户信息（管理员）"""
    user = UserService.get_user_by_id(user_id)
    
    if not user:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在'
        }), 404
    
    # 获取用户统计信息
    stats = UserService.get_user_statistics(user_id)
    
    return jsonify({
        'user': user.to_dict(),
        'statistics': stats
    }), 200


@bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user_by_admin(user_id):
    """管理员更新用户信息"""
    current_user_id = get_jwt_identity()
    admin_user = AuthService.get_user_by_id(current_user_id)
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': 'Bad Request',
            'message': '请求体不能为空'
        }), 400
    
    user, message = UserService.update_user_by_admin(user_id, data, admin_user)
    
    if not user:
        return jsonify({
            'error': 'Update Failed',
            'message': message
        }), 400
    
    return jsonify({
        'message': message,
        'user': user.to_dict()
    }), 200


@bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """删除用户（软删除）"""
    current_user_id = get_jwt_identity()
    admin_user = AuthService.get_user_by_id(current_user_id)
    
    success, message = UserService.delete_user(user_id, admin_user)
    
    if not success:
        return jsonify({
            'error': 'Delete Failed',
            'message': message
        }), 400
    
    return jsonify({
        'message': message
    }), 200


@bp.route('/users/<int:user_id>/activate', methods=['POST'])
@admin_required
def activate_user(user_id):
    """激活用户"""
    current_user_id = get_jwt_identity()
    admin_user = AuthService.get_user_by_id(current_user_id)
    
    success, message = UserService.activate_user(user_id, admin_user)
    
    if not success:
        return jsonify({
            'error': 'Activation Failed',
            'message': message
        }), 400
    
    return jsonify({
        'message': message
    }), 200


@bp.route('/users/<int:user_id>/statistics', methods=['GET'])
@admin_required
def get_user_statistics_by_admin(user_id):
    """管理员获取用户统计信息"""
    stats = UserService.get_user_statistics(user_id)
    
    if stats is None:
        return jsonify({
            'error': 'User Not Found',
            'message': '用户不存在或获取统计信息失败'
        }), 404
    
    return jsonify({
        'statistics': stats
    }), 200