"""
聊天相关API路由
"""
from flask import request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import bp
from app.services.chat_service import ChatService


@bp.route('/conversations', methods=['GET'])
@jwt_required()
def get_conversations():
    """获取用户的对话列表"""
    try:
        user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # 限制每页数量
        per_page = min(per_page, 100)
        
        result = ChatService.get_user_conversations(user_id, page, per_page)
        
        return jsonify({
            'success': True,
            'data': result
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"获取对话列表失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations', methods=['POST'])
@jwt_required()
def create_conversation():
    """创建新对话"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json() or {}
        
        title = data.get('title', '').strip()
        if not title:
            title = '新的对话'
        
        # 限制标题长度
        if len(title) > 100:
            return jsonify({
                'success': False,
                'message': '对话标题不能超过100个字符'
            }), 400
        
        conversation = ChatService.create_conversation(user_id, title)
        
        return jsonify({
            'success': True,
            'data': conversation.to_dict(),
            'message': '对话创建成功'
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"创建对话失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations/<int:conversation_id>', methods=['GET'])
@jwt_required()
def get_conversation(conversation_id):
    """获取特定对话信息"""
    try:
        user_id = get_jwt_identity()
        
        conversation = ChatService.get_conversation(conversation_id, user_id)
        
        return jsonify({
            'success': True,
            'data': conversation.to_dict()
        }), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 404
    except Exception as e:
        current_app.logger.error(f"获取对话失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations/<int:conversation_id>', methods=['PUT'])
@jwt_required()
def update_conversation(conversation_id):
    """更新对话信息"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供要更新的数据'
            }), 400
        
        title = data.get('title', '').strip()
        if not title:
            return jsonify({
                'success': False,
                'message': '对话标题不能为空'
            }), 400
        
        # 限制标题长度
        if len(title) > 100:
            return jsonify({
                'success': False,
                'message': '对话标题不能超过100个字符'
            }), 400
        
        conversation = ChatService.update_conversation_title(conversation_id, user_id, title)
        
        return jsonify({
            'success': True,
            'data': conversation.to_dict(),
            'message': '对话更新成功'
        }), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 404
    except Exception as e:
        current_app.logger.error(f"更新对话失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations/<int:conversation_id>', methods=['DELETE'])
@jwt_required()
def delete_conversation(conversation_id):
    """删除对话"""
    try:
        user_id = get_jwt_identity()
        
        ChatService.delete_conversation(conversation_id, user_id)
        
        return jsonify({
            'success': True,
            'message': '对话删除成功'
        }), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 404
    except Exception as e:
        current_app.logger.error(f"删除对话失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations/<int:conversation_id>/messages', methods=['GET'])
@jwt_required()
def get_messages(conversation_id):
    """获取对话的消息列表"""
    try:
        user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # 限制每页数量
        per_page = min(per_page, 100)
        
        result = ChatService.get_conversation_messages(conversation_id, user_id, page, per_page)
        
        return jsonify({
            'success': True,
            'data': result
        }), 200
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 404
    except Exception as e:
        current_app.logger.error(f"获取消息列表失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/conversations/<int:conversation_id>/messages', methods=['POST'])
@jwt_required()
def send_message(conversation_id):
    """发送消息"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请提供消息内容'
            }), 400
        
        content = data.get('content', '').strip()
        if not content:
            return jsonify({
                'success': False,
                'message': '消息内容不能为空'
            }), 400
        
        # 限制消息长度
        if len(content) > 2000:
            return jsonify({
                'success': False,
                'message': '消息内容不能超过2000个字符'
            }), 400
        
        result = ChatService.send_message(conversation_id, user_id, content)
        
        return jsonify({
            'success': True,
            'data': result,
            'message': '消息发送成功'
        }), 201
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 404
    except Exception as e:
        current_app.logger.error(f"发送消息失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500