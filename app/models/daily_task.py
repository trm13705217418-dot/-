"""
每日任务模型
"""
from datetime import datetime, date, timedelta
from enum import Enum
from app import db


class TaskType(Enum):
    BREATHING = 'breathing'
    MEDITATION = 'meditation'
    MOOD_RECORD = 'mood_record'
    EXERCISE = 'exercise'
    READING = 'reading'
    GRATITUDE = 'gratitude'
    REFLECTION = 'reflection'
    RELAXATION = 'relaxation'


class TaskDifficulty(Enum):
    EASY = 'easy'
    MEDIUM = 'medium'
    HARD = 'hard'


class TaskTemplate(db.Model):
    """任务模板模型"""
    __tablename__ = 'task_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    type = db.Column(db.Enum(TaskType), nullable=False)
    difficulty = db.Column(db.Enum(TaskDifficulty), default=TaskDifficulty.EASY)
    
    # 显示属性
    icon = db.Column(db.String(50), default='fa-tasks')
    estimated_time = db.Column(db.Integer, default=5)  # 预计完成时间（分钟）
    points = db.Column(db.Integer, default=10)  # 完成任务获得的积分
    
    # 内容
    instructions = db.Column(db.Text)  # 详细说明
    tips = db.Column(db.Text)  # 提示
    
    # 配置
    is_active = db.Column(db.Boolean, default=True)
    frequency = db.Column(db.String(20), default='daily')  # daily, weekly, monthly
    sort_order = db.Column(db.Integer, default=0)
    
    # 统计
    completion_count = db.Column(db.Integer, default=0)
    total_points_awarded = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    daily_tasks = db.relationship('DailyTask', backref='template', lazy='dynamic')
    
    @property
    def type_name(self):
        type_map = {
            TaskType.BREATHING: '呼吸练习',
            TaskType.MEDITATION: '冥想练习',
            TaskType.MOOD_RECORD: '情绪记录',
            TaskType.EXERCISE: '身体运动',
            TaskType.READING: '阅读学习',
            TaskType.GRATITUDE: '感恩练习',
            TaskType.REFLECTION: '自我反思',
            TaskType.RELAXATION: '放松训练'
        }
        return type_map.get(self.type, '未知')
    
    @property
    def difficulty_name(self):
        difficulty_map = {
            TaskDifficulty.EASY: '简单',
            TaskDifficulty.MEDIUM: '中等',
            TaskDifficulty.HARD: '困难'
        }
        return difficulty_map.get(self.difficulty, '未知')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'type': self.type.value if self.type else None,
            'type_name': self.type_name,
            'difficulty': self.difficulty.value if self.difficulty else None,
            'difficulty_name': self.difficulty_name,
            'icon': self.icon,
            'estimated_time': self.estimated_time,
            'points': self.points,
            'instructions': self.instructions,
            'tips': self.tips,
            'completion_count': self.completion_count
        }
    
    def __repr__(self):
        return f'<TaskTemplate {self.title}>'


class DailyTask(db.Model):
    """每日任务模型"""
    __tablename__ = 'daily_tasks'
    
    id = db.Column(db.String(36), primary_key=True)  # UUID
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('task_templates.id'), nullable=False)
    
    # 任务信息
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    type = db.Column(db.Enum(TaskType), nullable=False)
    estimated_time = db.Column(db.Integer, default=5)
    points = db.Column(db.Integer, default=10)
    
    # 任务状态
    task_date = db.Column(db.Date, nullable=False, default=date.today)
    is_completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime)
    
    # 完成信息
    actual_time = db.Column(db.Integer)  # 实际花费时间（分钟）
    points_earned = db.Column(db.Integer, default=0)
    completion_note = db.Column(db.Text)  # 用户完成备注
    
    # 反馈
    user_rating = db.Column(db.Integer)  # 用户对任务的评分 1-5
    difficulty_feedback = db.Column(db.String(20))  # 用户反馈的难度
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', backref='daily_tasks')
    
    # 唯一约束
    __table_args__ = (
        db.UniqueConstraint('user_id', 'template_id', 'task_date', name='unique_user_template_date'),
    )
    
    def complete_task(self, actual_time=None, note=None, rating=None):
        """完成任务"""
        if self.is_completed:
            return False
        
        self.is_completed = True
        self.completed_at = datetime.utcnow()
        self.points_earned = self.points
        
        if actual_time:
            self.actual_time = actual_time
        if note:
            self.completion_note = note
        if rating:
            self.user_rating = rating
        
        # 更新模板统计
        if self.template:
            self.template.completion_count += 1
            self.template.total_points_awarded += self.points_earned
        
        # 更新用户统计
        user_stats = self.user.get_or_create_task_stats()
        user_stats.total_completed += 1
        user_stats.total_points += self.points_earned
        user_stats.update_streak()
        
        db.session.commit()
        return True
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'type': self.type.value if self.type else None,
            'estimated_time': self.estimated_time,
            'points': self.points,
            'task_date': self.task_date.isoformat() if self.task_date else None,
            'is_completed': self.is_completed,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'actual_time': self.actual_time,
            'points_earned': self.points_earned,
            'user_rating': self.user_rating,
            'template': self.template.to_dict() if self.template else None
        }
    
    def __repr__(self):
        return f'<DailyTask {self.title} - {self.task_date}>'


class UserTaskStats(db.Model):
    """用户任务统计模型"""
    __tablename__ = 'user_task_stats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    
    # 基础统计
    total_completed = db.Column(db.Integer, default=0)
    total_points = db.Column(db.Integer, default=0)
    total_time = db.Column(db.Integer, default=0)  # 总花费时间（分钟）
    
    # 连续完成统计
    current_streak = db.Column(db.Integer, default=0)
    longest_streak = db.Column(db.Integer, default=0)
    last_completion_date = db.Column(db.Date)
    
    # 完成率
    completion_rate = db.Column(db.Float, default=0.0)  # 最近30天的完成率
    
    # 任务类型统计
    breathing_count = db.Column(db.Integer, default=0)
    meditation_count = db.Column(db.Integer, default=0)
    mood_record_count = db.Column(db.Integer, default=0)
    exercise_count = db.Column(db.Integer, default=0)
    reading_count = db.Column(db.Integer, default=0)
    gratitude_count = db.Column(db.Integer, default=0)
    reflection_count = db.Column(db.Integer, default=0)
    relaxation_count = db.Column(db.Integer, default=0)
    
    # 等级系统
    level = db.Column(db.Integer, default=1)
    experience_points = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', backref=db.backref('task_stats', uselist=False))
    
    def update_completion_rate(self):
        """更新完成率"""
        from sqlalchemy import func
        
        # 计算最近30天的完成率
        thirty_days_ago = date.today() - timedelta(days=30)
        
        total_tasks = DailyTask.query.filter(
            DailyTask.user_id == self.user_id,
            DailyTask.task_date >= thirty_days_ago
        ).count()
        
        completed_tasks = DailyTask.query.filter(
            DailyTask.user_id == self.user_id,
            DailyTask.task_date >= thirty_days_ago,
            DailyTask.is_completed == True
        ).count()
        
        if total_tasks > 0:
            self.completion_rate = (completed_tasks / total_tasks) * 100
        else:
            self.completion_rate = 0.0
    
    def update_streak(self):
        """更新连续完成天数"""
        today = date.today()
        
        if self.last_completion_date == today:
            # 今天已经完成过了
            return
        elif self.last_completion_date == today - timedelta(days=1):
            # 昨天完成了，连续天数+1
            self.current_streak += 1
        else:
            # 中断了，重新开始
            self.current_streak = 1
        
        # 更新最长连续天数
        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak
        
        self.last_completion_date = today
    
    def update_level(self):
        """更新等级"""
        new_level = (self.total_points // 1000) + 1
        if new_level != self.level:
            self.level = new_level
    
    def to_dict(self):
        return {
            'total_completed': self.total_completed,
            'total_points': self.total_points,
            'current_streak': self.current_streak,
            'longest_streak': self.longest_streak,
            'completion_rate': round(self.completion_rate, 1),
            'level': self.level,
            'experience_points': self.experience_points,
            'last_completion_date': self.last_completion_date.isoformat() if self.last_completion_date else None
        }
    
    def __repr__(self):
        return f'<UserTaskStats User:{self.user_id} Level:{self.level}>'


class MoodRecord(db.Model):
    """情绪记录模型"""
    __tablename__ = 'mood_records'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # 情绪数据
    mood_score = db.Column(db.Integer, nullable=False)  # 1-5分
    notes = db.Column(db.Text)
    factors = db.Column(db.JSON)  # 影响因素数组
    
    # 时间
    record_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', backref='mood_records')
    
    def to_dict(self):
        return {
            'id': self.id,
            'mood_score': self.mood_score,
            'notes': self.notes,
            'factors': self.factors or [],
            'record_date': self.record_date.isoformat() if self.record_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<MoodRecord {self.user_id} - {self.record_date}>'