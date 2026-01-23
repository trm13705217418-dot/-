"""
聊天服务
处理对话和消息的业务逻辑，集成AI服务
"""
import os
import random
from typing import List, Optional, Dict, Any
from datetime import datetime
from flask import current_app
from app import db
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


class ChatService:
    """聊天服务类"""
    
    @staticmethod
    def get_user_conversations(user_id: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """获取用户的对话列表"""
        try:
            # 分页查询用户的对话
            conversations = Conversation.query.filter_by(user_id=user_id)\
                .order_by(Conversation.updated_at.desc())\
                .paginate(page=page, per_page=per_page, error_out=False)
            
            return {
                'conversations': [conv.to_dict() for conv in conversations.items],
                'total': conversations.total,
                'pages': conversations.pages,
                'current_page': page,
                'per_page': per_page
            }
        except Exception as e:
            current_app.logger.error(f"获取用户对话列表失败: {str(e)}")
            raise Exception(f"获取对话列表失败: {str(e)}")
    
    @staticmethod
    def create_conversation(user_id: int, title: str = None) -> Conversation:
        """创建新对话"""
        try:
            # 验证用户存在
            user = User.query.get(user_id)
            if not user:
                raise ValueError("用户不存在")
            
            # 创建对话
            conversation = Conversation(
                user_id=user_id,
                title=title or '新的对话'
            )
            
            db.session.add(conversation)
            db.session.commit()
            
            current_app.logger.info(f"用户 {user_id} 创建了新对话 {conversation.id}")
            return conversation
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"创建对话失败: {str(e)}")
            raise Exception(f"创建对话失败: {str(e)}")
    
    @staticmethod
    def get_conversation(conversation_id: int, user_id: int) -> Optional[Conversation]:
        """获取特定对话信息"""
        try:
            conversation = Conversation.query.filter_by(
                id=conversation_id, 
                user_id=user_id
            ).first()
            
            if not conversation:
                raise ValueError("对话不存在或无权限访问")
            
            return conversation
            
        except ValueError as e:
            # ValueError应该被重新抛出，让上层处理为404
            raise e
        except Exception as e:
            current_app.logger.error(f"获取对话失败: {str(e)}")
            raise Exception(f"获取对话失败: {str(e)}")
    
    @staticmethod
    def get_conversation_messages(conversation_id: int, user_id: int, page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        """获取对话的消息列表"""
        try:
            # 验证对话权限
            conversation = ChatService.get_conversation(conversation_id, user_id)
            
            # 分页查询消息
            messages = Message.query.filter_by(conversation_id=conversation_id)\
                .order_by(Message.timestamp.asc())\
                .paginate(page=page, per_page=per_page, error_out=False)
            
            return {
                'messages': [msg.to_dict() for msg in messages.items],
                'total': messages.total,
                'pages': messages.pages,
                'current_page': page,
                'per_page': per_page,
                'conversation': conversation.to_dict()
            }
            
        except Exception as e:
            current_app.logger.error(f"获取消息列表失败: {str(e)}")
            raise Exception(f"获取消息列表失败: {str(e)}")
    
    @staticmethod
    def send_message(conversation_id: int, user_id: int, content: str) -> Dict[str, Any]:
        """发送消息并获取AI回复"""
        try:
            # 验证对话权限
            conversation = ChatService.get_conversation(conversation_id, user_id)
            
            # 创建用户消息
            user_message = Message(
                conversation_id=conversation_id,
                role='user',
                content=content.strip()
            )
            
            db.session.add(user_message)
            db.session.flush()  # 获取消息ID但不提交
            
            # 获取AI回复
            ai_response = ChatService._get_ai_response(content, conversation_id)
            
            # 创建AI回复消息
            ai_message = Message(
                conversation_id=conversation_id,
                role='assistant',
                content=ai_response
            )
            
            db.session.add(ai_message)
            
            # 更新对话的最后更新时间
            conversation.updated_at = datetime.utcnow()
            
            db.session.commit()
            
            current_app.logger.info(f"用户 {user_id} 在对话 {conversation_id} 中发送了消息")
            
            return {
                'user_message': user_message.to_dict(),
                'ai_message': ai_message.to_dict()
            }
            
        except ValueError as e:
            db.session.rollback()
            # ValueError应该被重新抛出，让上层处理为404
            raise e
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"发送消息失败: {str(e)}")
            raise Exception(f"发送消息失败: {str(e)}")
    
    @staticmethod
    def update_conversation_title(conversation_id: int, user_id: int, title: str) -> Conversation:
        """更新对话标题"""
        try:
            conversation = ChatService.get_conversation(conversation_id, user_id)
            
            conversation.title = title.strip()
            conversation.updated_at = datetime.utcnow()
            
            db.session.commit()
            
            current_app.logger.info(f"用户 {user_id} 更新了对话 {conversation_id} 的标题")
            return conversation
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"更新对话标题失败: {str(e)}")
            raise Exception(f"更新对话标题失败: {str(e)}")
    
    @staticmethod
    def delete_conversation(conversation_id: int, user_id: int) -> bool:
        """删除对话"""
        try:
            conversation = ChatService.get_conversation(conversation_id, user_id)
            
            db.session.delete(conversation)
            db.session.commit()
            
            current_app.logger.info(f"用户 {user_id} 删除了对话 {conversation_id}")
            return True
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"删除对话失败: {str(e)}")
            raise Exception(f"删除对话失败: {str(e)}")
    
    @staticmethod
    def add_message(conversation_id: int, role: str, content: str) -> Message:
        """添加消息到对话"""
        try:
            # 验证对话存在
            conversation = Conversation.query.get(conversation_id)
            if not conversation:
                raise ValueError("对话不存在")
            
            # 创建消息
            message = Message(
                conversation_id=conversation_id,
                role=role,
                content=content
            )
            
            db.session.add(message)
            db.session.commit()
            
            # 更新对话的最后更新时间
            conversation.updated_at = datetime.now()
            db.session.commit()
            
            current_app.logger.info(f"添加消息到对话 {conversation_id}: {role}")
            return message
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"添加消息失败: {str(e)}")
            raise Exception(f"添加消息失败: {str(e)}")
    
    @staticmethod
    def _get_ai_response(user_message: str, conversation_id: int) -> str:
        """获取AI回复（集成Gemini AI服务）"""
        try:
            # 获取API密钥列表
            api_keys = current_app.config.get('GEMINI_API_KEYS', [])
            if not api_keys or not any(key.strip() for key in api_keys):
                return "抱歉，AI服务暂时不可用，请稍后再试。"
            
            # 多API密钥轮询
            for attempt in range(len(api_keys)):
                try:
                    api_key = random.choice([key for key in api_keys if key.strip()])
                    if not api_key:
                        continue
                    
                    # 设置环境变量
                    os.environ['GOOGLE_API_KEY'] = api_key
                    
                    # 导入并使用Gemini
                    from google import genai
                    
                    client = genai.Client(api_key=api_key)
                    
                    # 获取对话历史作为上下文
                    context = ChatService._get_conversation_context(conversation_id)
                    
                    # 构建提示词
                    prompt = ChatService._build_prompt(user_message, context)
                    
                    # 调用AI服务
                    response = client.models.generate_content(
                        model=current_app.config.get('GEMINI_LLM_MODEL', 'gemini-2.5-flash-preview-05-20'),
                        contents=prompt
                    )
                    
                    if response.candidates and response.candidates[0].content.parts:
                        ai_response = response.candidates[0].content.parts[0].text
                        current_app.logger.info(f"AI回复成功，使用API密钥: {api_key[:10]}...")
                        return ai_response
                    else:
                        current_app.logger.warning(f"AI回复为空，尝试下一个API密钥")
                        continue
                        
                except Exception as api_error:
                    current_app.logger.warning(f"API密钥 {api_key[:10]}... 调用失败: {str(api_error)}")
                    continue
            
            # 所有API密钥都失败了
            return "抱歉，AI服务暂时繁忙，请稍后再试。"
            
        except Exception as e:
            current_app.logger.error(f"获取AI回复失败: {str(e)}")
            return "抱歉，处理您的消息时出现了问题，请稍后再试。"
    
    @staticmethod
    def _get_conversation_context(conversation_id: int, limit: int = 10) -> List[Dict[str, str]]:
        """获取对话上下文（最近的消息历史）"""
        try:
            messages = Message.query.filter_by(conversation_id=conversation_id)\
                .order_by(Message.timestamp.desc())\
                .limit(limit)\
                .all()
            
            # 反转顺序，使其按时间正序
            messages.reverse()
            
            context = []
            for msg in messages:
                context.append({
                    'role': msg.role,
                    'content': msg.content
                })
            
            return context
            
        except Exception as e:
            current_app.logger.error(f"获取对话上下文失败: {str(e)}")
            return []
    
    @staticmethod
    def _build_prompt(user_message: str, context: List[Dict[str, str]]) -> str:
        """构建AI提示词"""
        # 基础系统提示
        system_prompt = """你是一个专业的心理健康咨询师，具有以下特点：
1. 温和、关怀、专业的语气
2. 善于倾听和理解用户的情感需求
3. 提供实用的心理健康建议和应对策略
4. 保持积极正面的态度
5. 尊重用户的隐私和感受

请根据对话历史和用户的最新消息，提供专业、温暖的回复。"""
        
        # 构建完整提示
        prompt = system_prompt + "\n\n"
        
        # 添加对话历史
        if context:
            prompt += "对话历史:\n"
            for msg in context:
                role_name = "用户" if msg['role'] == 'user' else "咨询师"
                prompt += f"{role_name}: {msg['content']}\n"
            prompt += "\n"
        
        # 添加当前用户消息
        prompt += f"用户: {user_message}\n"
        prompt += "咨询师:"
        
        return prompt