"""
消息反馈服务
"""
from typing import Optional, Dict, Any, List
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.feedback import MessageFeedback
from app.models.message import Message
from app.models.user import User


class FeedbackService:
    """消息反馈服务类"""
    
    @staticmethod
    def create_or_update_feedback(user_id: int, message_id: int, feedback_type: str, comment: Optional[str] = None) -> Dict[str, Any]:
        """
        创建或更新消息反馈
        
        Args:
            user_id: 用户ID
            message_id: 消息ID
            feedback_type: 反馈类型 ('like' 或 'dislike')
            comment: 可选的评论
            
        Returns:
            包含反馈信息的字典
            
        Raises:
            ValueError: 当参数无效时
        """
        # 验证反馈类型
        if feedback_type not in ['like', 'dislike']:
            raise ValueError("反馈类型必须是 'like' 或 'dislike'")
        
        # 验证消息是否存在
        message = Message.query.get(message_id)
        if not message:
            raise ValueError(f"消息 {message_id} 不存在")
        
        # 验证用户是否存在
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户 {user_id} 不存在")
        
        # 查找现有反馈
        existing_feedback = MessageFeedback.query.filter_by(
            user_id=user_id,
            message_id=message_id
        ).first()
        
        if existing_feedback:
            # 更新现有反馈
            existing_feedback.feedback_type = feedback_type
            existing_feedback.comment = comment
            db.session.commit()
            
            return {
                'id': existing_feedback.id,
                'message_id': existing_feedback.message_id,
                'user_id': existing_feedback.user_id,
                'feedback_type': existing_feedback.feedback_type,
                'comment': existing_feedback.comment,
                'created_at': existing_feedback.created_at.isoformat(),
                'updated_at': existing_feedback.updated_at.isoformat(),
                'action': 'updated'
            }
        else:
            # 创建新反馈
            try:
                new_feedback = MessageFeedback(
                    user_id=user_id,
                    message_id=message_id,
                    feedback_type=feedback_type,
                    comment=comment
                )
                db.session.add(new_feedback)
                db.session.commit()
                
                return {
                    'id': new_feedback.id,
                    'message_id': new_feedback.message_id,
                    'user_id': new_feedback.user_id,
                    'feedback_type': new_feedback.feedback_type,
                    'comment': new_feedback.comment,
                    'created_at': new_feedback.created_at.isoformat(),
                    'updated_at': new_feedback.updated_at.isoformat(),
                    'action': 'created'
                }
            except IntegrityError:
                db.session.rollback()
                raise ValueError("创建反馈失败，可能存在重复记录")
    
    @staticmethod
    def get_feedback(user_id: int, message_id: int) -> Optional[Dict[str, Any]]:
        """
        获取用户对特定消息的反馈
        
        Args:
            user_id: 用户ID
            message_id: 消息ID
            
        Returns:
            反馈信息字典，如果不存在则返回None
        """
        feedback = MessageFeedback.query.filter_by(
            user_id=user_id,
            message_id=message_id
        ).first()
        
        if feedback:
            return feedback.to_dict()
        return None
    
    @staticmethod
    def get_message_feedback_summary(message_id: int) -> Dict[str, Any]:
        """
        获取消息的反馈统计摘要
        
        Args:
            message_id: 消息ID
            
        Returns:
            包含反馈统计的字典
        """
        # 验证消息是否存在
        message = Message.query.get(message_id)
        if not message:
            raise ValueError(f"消息 {message_id} 不存在")
        
        # 统计各类反馈数量
        like_count = MessageFeedback.query.filter_by(
            message_id=message_id,
            feedback_type='like'
        ).count()
        
        dislike_count = MessageFeedback.query.filter_by(
            message_id=message_id,
            feedback_type='dislike'
        ).count()
        
        total_count = like_count + dislike_count
        
        # 获取最近的评论（最多5条）
        recent_comments = MessageFeedback.query.filter(
            MessageFeedback.message_id == message_id,
            MessageFeedback.comment.isnot(None),
            MessageFeedback.comment != ''
        ).order_by(MessageFeedback.created_at.desc()).limit(5).all()
        
        comments = []
        for feedback in recent_comments:
            comments.append({
                'id': feedback.id,
                'user_id': feedback.user_id,
                'feedback_type': feedback.feedback_type,
                'comment': feedback.comment,
                'created_at': feedback.created_at.isoformat()
            })
        
        return {
            'message_id': message_id,
            'like_count': like_count,
            'dislike_count': dislike_count,
            'total_count': total_count,
            'like_percentage': round((like_count / total_count * 100) if total_count > 0 else 0, 1),
            'recent_comments': comments
        }
    
    @staticmethod
    def delete_feedback(user_id: int, message_id: int) -> bool:
        """
        删除用户对特定消息的反馈
        
        Args:
            user_id: 用户ID
            message_id: 消息ID
            
        Returns:
            删除成功返回True，反馈不存在返回False
        """
        feedback = MessageFeedback.query.filter_by(
            user_id=user_id,
            message_id=message_id
        ).first()
        
        if feedback:
            db.session.delete(feedback)
            db.session.commit()
            return True
        return False
    
    @staticmethod
    def get_user_feedbacks(user_id: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        获取用户的所有反馈记录（分页）
        
        Args:
            user_id: 用户ID
            page: 页码
            per_page: 每页数量
            
        Returns:
            包含分页反馈记录的字典
        """
        # 验证用户是否存在
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户 {user_id} 不存在")
        
        # 分页查询用户反馈
        pagination = MessageFeedback.query.filter_by(user_id=user_id)\
            .order_by(MessageFeedback.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        feedbacks = []
        for feedback in pagination.items:
            feedback_dict = feedback.to_dict()
            # 添加消息内容预览
            message = Message.query.get(feedback.message_id)
            if message:
                feedback_dict['message_preview'] = message.content[:100] + '...' if len(message.content) > 100 else message.content
                feedback_dict['message_role'] = message.role
            feedbacks.append(feedback_dict)
        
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
    def get_feedback_statistics(user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        获取反馈统计信息
        
        Args:
            user_id: 可选的用户ID，如果提供则只统计该用户的反馈
            
        Returns:
            包含统计信息的字典
        """
        query = MessageFeedback.query
        if user_id:
            # 验证用户是否存在
            user = User.query.get(user_id)
            if not user:
                raise ValueError(f"用户 {user_id} 不存在")
            query = query.filter_by(user_id=user_id)
        
        total_feedbacks = query.count()
        like_count = query.filter_by(feedback_type='like').count()
        dislike_count = query.filter_by(feedback_type='dislike').count()
        
        # 统计有评论的反馈数量
        comment_count = query.filter(
            MessageFeedback.comment.isnot(None),
            MessageFeedback.comment != ''
        ).count()
        
        return {
            'total_feedbacks': total_feedbacks,
            'like_count': like_count,
            'dislike_count': dislike_count,
            'comment_count': comment_count,
            'like_percentage': round((like_count / total_feedbacks * 100) if total_feedbacks > 0 else 0, 1),
            'comment_percentage': round((comment_count / total_feedbacks * 100) if total_feedbacks > 0 else 0, 1)
        }