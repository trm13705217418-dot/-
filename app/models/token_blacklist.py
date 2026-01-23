"""
JWT令牌黑名单模型
"""
from datetime import datetime
from app import db


class TokenBlacklist(db.Model):
    """JWT令牌黑名单模型"""
    __tablename__ = 'token_blacklist'
    
    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), nullable=False, unique=True, index=True)  # JWT ID
    token_type = db.Column(db.String(10), nullable=False)  # 'access' 或 'refresh'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    revoked_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    
    def __repr__(self):
        return f'<TokenBlacklist {self.jti}>'
    
    @staticmethod
    def is_jti_blacklisted(jti):
        """检查JWT ID是否在黑名单中"""
        return TokenBlacklist.query.filter_by(jti=jti).first() is not None
    
    @staticmethod
    def add_token_to_blacklist(jti, token_type, user_id, expires_at):
        """将令牌添加到黑名单"""
        blacklisted_token = TokenBlacklist(
            jti=jti,
            token_type=token_type,
            user_id=user_id,
            expires_at=expires_at
        )
        db.session.add(blacklisted_token)
        db.session.commit()
    
    @staticmethod
    def cleanup_expired_tokens():
        """清理已过期的黑名单令牌"""
        expired_tokens = TokenBlacklist.query.filter(
            TokenBlacklist.expires_at < datetime.utcnow()
        ).all()
        
        for token in expired_tokens:
            db.session.delete(token)
        
        db.session.commit()
        return len(expired_tokens)