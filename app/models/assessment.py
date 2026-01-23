"""
评估模型
"""
from datetime import datetime
from app import db
import json


class Assessment(db.Model):
    """评估模型"""
    __tablename__ = 'assessments'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False) 
    description = db.Column(db.Text)  
    instructions = db.Column(db.Text)  
    estimated_time = db.Column(db.Integer, default=10)  
    difficulty = db.Column(db.String(20), default='medium') 
    icon = db.Column(db.String(50), default='fa-clipboard-list')  
    is_active = db.Column(db.Boolean, default=True) 
    order_index = db.Column(db.Integer, default=0)  
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def question_count(self):
        return Question.query.filter_by(assessment_id=self.id).count()
    
    @property
    def completion_count(self):
        return AssessmentResult.query.filter_by(assessment_id=self.id, is_completed=True).count()
    
    @property
    def difficulty_text(self):
        difficulty_map = {
            'easy': '简单',
            'medium': '中等',
            'hard': '困难'
        }
        return difficulty_map.get(self.difficulty, '未知')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'estimated_time': self.estimated_time,
            'difficulty': self.difficulty,
            'difficulty_text': self.difficulty_text,
            'question_count': self.question_count,
            'completion_count': self.completion_count,
            'icon': self.icon
        }


class Question(db.Model):
    """问题模型"""
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)  # 题目内容
    title = db.Column(db.String(200))  # 题目标题（可选）
    options = db.Column(db.Text, nullable=False)  # JSON格式的选项
    order_index = db.Column(db.Integer, default=0)  # 排序
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    assessment = db.relationship('Assessment', backref=db.backref('questions', lazy='dynamic', cascade='all, delete-orphan'))
    
    def get_options(self):
        try:
            if self.options:
                return json.loads(self.options)
            return []
        except (json.JSONDecodeError, TypeError):
            # 默认选项
            return [
                {"text": "是", "score": 1},
                {"text": "否", "score": 0}
            ]
    
    def to_dict(self):
        return {
            'id': self.id,
            'assessment_id': self.assessment_id,
            'content': self.content,
            'title': self.title,
            'options': self.get_options(),
            'order_index': self.order_index
        }


class AssessmentResult(db.Model):
    """评估结果模型"""
    __tablename__ = 'assessment_results'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    total_score = db.Column(db.Integer, default=0)  # 总分
    level = db.Column(db.String(50))  # 等级评定
    interpretation = db.Column(db.Text)  # 结果解释
    suggestions = db.Column(db.Text)  # 改善建议
    is_completed = db.Column(db.Boolean, default=False)  # 是否完成
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    # 关系
    assessment = db.relationship('Assessment', backref=db.backref('results', lazy='dynamic'))
    user = db.relationship('User', backref=db.backref('assessment_results', lazy='dynamic'))
    
    @property
    def completion_time(self):
        if self.completed_at and self.started_at:
            delta = self.completed_at - self.started_at
            return round(delta.total_seconds() / 60, 1)
        return 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'assessment': self.assessment.to_dict() if self.assessment else None,
            'total_score': self.total_score,
            'level': self.level,
            'interpretation': self.interpretation,
            'suggestions': self.suggestions,
            'is_completed': self.is_completed,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'completion_time': self.completion_time
        }


class UserAnswer(db.Model):
    """用户答案模型"""
    __tablename__ = 'user_answers'
    
    id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey('assessment_results.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    answer_index = db.Column(db.Integer, nullable=False)  # 选择的选项索引
    answered_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    result = db.relationship('AssessmentResult', backref=db.backref('answers', lazy='dynamic'))
    question = db.relationship('Question', backref=db.backref('user_answers', lazy='dynamic'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'question_id': self.question_id,
            'answer_index': self.answer_index,
            'answered_at': self.answered_at.isoformat() if self.answered_at else None
        }


class ScoreRange(db.Model):
    """评分范围模型"""
    __tablename__ = 'score_ranges'
    
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessments.id'), nullable=False)
    min_score = db.Column(db.Integer, nullable=False)  # 最低分
    max_score = db.Column(db.Integer, nullable=False)  # 最高分
    name = db.Column(db.String(100), nullable=False)  # 等级名称
    description = db.Column(db.Text)  # 结果描述
    suggestions = db.Column(db.Text)  # 改善建议
    color = db.Column(db.String(20), default='green')  # 显示颜色
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    assessment = db.relationship('Assessment', backref=db.backref('score_ranges', lazy='dynamic', cascade='all, delete-orphan'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'min_score': self.min_score,
            'max_score': self.max_score,
            'name': self.name,
            'description': self.description,
            'suggestions': self.suggestions,
            'color': self.color
        }