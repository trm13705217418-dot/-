"""
消息反馈API端点
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import bp
from app.services.feedback_service import FeedbackService
from app.utils.decorators import admin_required


@bp.route('/messages/<int:message_id>/feedback', methods=['POST'])
@jwt_required()
def create_or_update_feedback(message_id):
    """
    创建或更新消息反馈
    
    Body:
    {
        "feedback_type": "like|dislike",
        "comment": "可选的评论"
    }
    """
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请提供有效的JSON数据'}), 400
        
        feedback_type = data.get('feedback_type')
        comment = data.get('comment', '').strip()
        
        if not feedback_type:
            return jsonify({'error': '反馈类型不能为空'}), 400
        
        # 限制评论长度
        if comment and len(comment) > 500:
            return jsonify({'error': '评论长度不能超过500字符'}), 400
        
        result = FeedbackService.create_or_update_feedback(
            user_id=current_user_id,
            message_id=message_id,
            feedback_type=feedback_type,
            comment=comment if comment else None
        )
        
        return jsonify({
            'message': f'反馈{result["action"]}成功',
            'feedback': result
        }), 200 if result['action'] == 'updated' else 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/messages/<int:message_id>/feedback', methods=['GET'])
@jwt_required()
def get_user_feedback(message_id):
    """
    获取当前用户对特定消息的反馈
    """
    try:
        current_user_id = get_jwt_identity()
        
        feedback = FeedbackService.get_feedback(
            user_id=current_user_id,
            message_id=message_id
        )
        
        if feedback:
            return jsonify({'feedback': feedback}), 200
        else:
            return jsonify({'message': '未找到反馈记录'}), 404
            
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/messages/<int:message_id>/feedback', methods=['DELETE'])
@jwt_required()
def delete_feedback(message_id):
    """
    删除当前用户对特定消息的反馈
    """
    try:
        current_user_id = get_jwt_identity()
        
        success = FeedbackService.delete_feedback(
            user_id=current_user_id,
            message_id=message_id
        )
        
        if success:
            return jsonify({'message': '反馈删除成功'}), 200
        else:
            return jsonify({'message': '未找到要删除的反馈'}), 404
            
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/messages/<int:message_id>/feedback/summary', methods=['GET'])
@jwt_required()
def get_message_feedback_summary(message_id):
    """
    获取消息的反馈统计摘要
    """
    try:
        summary = FeedbackService.get_message_feedback_summary(message_id)
        return jsonify({'summary': summary}), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/users/feedbacks', methods=['GET'])
@jwt_required()
def get_user_feedbacks():
    """
    获取当前用户的所有反馈记录（分页）
    
    Query Parameters:
    - page: 页码（默认1）
    - per_page: 每页数量（默认20，最大100）
    """
    try:
        current_user_id = get_jwt_identity()
        
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        if page < 1:
            return jsonify({'error': '页码必须大于0'}), 400
        if per_page < 1:
            return jsonify({'error': '每页数量必须大于0'}), 400
        
        result = FeedbackService.get_user_feedbacks(
            user_id=current_user_id,
            page=page,
            per_page=per_page
        )
        
        return jsonify(result), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/users/feedback-statistics', methods=['GET'])
@jwt_required()
def get_user_feedback_statistics():
    """
    获取当前用户的反馈统计信息
    """
    try:
        current_user_id = get_jwt_identity()
        
        statistics = FeedbackService.get_feedback_statistics(user_id=current_user_id)
        return jsonify({'statistics': statistics}), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/admin/feedback-statistics', methods=['GET'])
@jwt_required()
@admin_required
def get_global_feedback_statistics():
    """
    获取全局反馈统计信息（管理员功能）
    """
    try:
        statistics = FeedbackService.get_feedback_statistics()
        return jsonify({'statistics': statistics}), 200
        
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500


@bp.route('/admin/users/<int:user_id>/feedbacks', methods=['GET'])
@jwt_required()
@admin_required
def get_user_feedbacks_admin(user_id):
    """
    获取指定用户的反馈记录（管理员功能）
    
    Query Parameters:
    - page: 页码（默认1）
    - per_page: 每页数量（默认20，最大100）
    """
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        
        if page < 1:
            return jsonify({'error': '页码必须大于0'}), 400
        if per_page < 1:
            return jsonify({'error': '每页数量必须大于0'}), 400
        
        result = FeedbackService.get_user_feedbacks(
            user_id=user_id,
            page=page,
            per_page=per_page
        )
        
        return jsonify(result), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': '服务器内部错误'}), 500