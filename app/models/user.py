"""
用户模型
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from enum import Enum
from app import db


class UserRole(Enum):
    USER = 'user'           
    ADMIN = 'admin'         
    SUPER_ADMIN = 'super_admin'  


class User(UserMixin, db.Model):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nickname = db.Column(db.String(100))
    email = db.Column(db.String(120))
    avatar = db.Column(db.String(255), default='user')
    preferences = db.Column(db.Text)
    
    role = db.Column(db.Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_login = db.Column(db.DateTime)
    login_count = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    conversations = db.relationship('Conversation', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """检查是否为管理员"""
        return self.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN]
    
    def is_super_admin(self):
        """检查是否为超级管理员"""
        return self.role == UserRole.SUPER_ADMIN
    
    def update_login_info(self):
        """更新登录信息"""
        self.last_login = datetime.utcnow()
        self.login_count += 1
        db.session.commit()
    
    def get_latest_completed_result(self):
        """获取最新完成的评估结果"""
        from app.models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).order_by(AssessmentResult.completed_at.desc()).first()
    
    def get_role_display(self):
        """获取角色显示名称"""
        role_map = {
            UserRole.USER: '普通用户',
            UserRole.ADMIN: '管理员',
            UserRole.SUPER_ADMIN: '超级管理员'
        }
        return role_map.get(self.role, '未知')
    
    def assessment_count(self):
        """获取评估次数"""
        from app.models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).count()
    
    def latest_assessments(self, limit=5):
        """获取最新评估结果"""
        from app.models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).order_by(AssessmentResult.completed_at.desc()).limit(limit).all()
    
    def to_dict(self):
        """转换为字典"""
        import json
        preferences = {}
        if self.preferences:
            try:
                preferences = json.loads(self.preferences)
            except:
                preferences = {}
                
        return {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname,
            'email': self.email,
            'avatar': self.avatar,
            'role': self.role.value if self.role else 'user',
            'is_active': self.is_active,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'login_count': self.login_count,
            'preferences': preferences,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def update_preferences(self, preferences_dict):
        """更新用户偏好设置"""
        import json
        self.preferences = json.dumps(preferences_dict)
    
    def get_preferences(self):
        """获取用户偏好设置"""
        import json
        if self.preferences:
            try:
                return json.loads(self.preferences)
            except:
                return {}
        return {}
    
    def get_or_create_task_stats(self):
        """获取或创建用户任务统计"""
        from app.models.daily_task import UserTaskStats
        stats = UserTaskStats.query.filter_by(user_id=self.id).first()
        if not stats:
            stats = UserTaskStats(user_id=self.id)
            db.session.add(stats)
            db.session.commit()
        return stats
    
    def __repr__(self):
        return f'<User {self.username}>'