"""
消息反馈模型
"""
from models import db
from datetime import datetime

class MessageFeedback(db.Model):
    """消息反馈模型"""
    __tablename__ = 'message_feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey('messages.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    feedback_type = db.Column(db.String(10), nullable=False)  # 'like' 或 'dislike'
    comment = db.Column(db.Text)  # 可选的评论
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    message = db.relationship('Message', backref='feedbacks')
    user = db.relationship('User', backref='message_feedbacks')
    
    # 唯一约束：每个用户对每条消息只能有一个反馈
    __table_args__ = (
        db.UniqueConstraint('message_id', 'user_id', name='unique_user_message_feedback'),
    )
    
    def __repr__(self):
        return f'<MessageFeedback {self.id}: {self.feedback_type} by User {self.user_id} on Message {self.message_id}>'
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'message_id': self.message_id,
            'user_id': self.user_id,
            'feedback_type': self.feedback_type,
            'comment': self.comment,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }