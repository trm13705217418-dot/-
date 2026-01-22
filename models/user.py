from models import db
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from enum import Enum

class UserRole(Enum):
    USER = 'user'           
    ADMIN = 'admin'         
    SUPER_ADMIN = 'super_admin'  

class User(UserMixin, db.Model):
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
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN]
    
    def is_super_admin(self):
        return self.role == UserRole.SUPER_ADMIN
    
    def update_login_info(self):
        self.last_login = datetime.utcnow()
        self.login_count += 1
        db.session.commit()
    
    def get_latest_completed_result(self):
        from models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).order_by(AssessmentResult.completed_at.desc()).first()
    
    def get_role_display(self):
        role_map = {
            UserRole.USER: '普通用户',
            UserRole.ADMIN: '管理员',
            UserRole.SUPER_ADMIN: '超级管理员'
        }
        return role_map.get(self.role, '未知')
    
    def assessment_count(self):
        from models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).count()
    
    def latest_assessments(self, limit=5):
        from models.assessment import AssessmentResult
        return AssessmentResult.query.filter_by(
            user_id=self.id,
            is_completed=True
        ).order_by(AssessmentResult.completed_at.desc()).limit(limit).all()
    
    def to_dict(self):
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
        import json
        self.preferences = json.dumps(preferences_dict)
    
    def get_preferences(self):
        import json
        if self.preferences:
            try:
                return json.loads(self.preferences)
            except:
                return {}
        return {}
    
    def __repr__(self):
        return f'<User {self.username}>'