"""
Flask应用工厂
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from config import Config

# 初始化扩展
db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()
limiter = Limiter(key_func=get_remote_address)
talisman = Talisman()


def create_app(config_class=Config):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # 配置日志
    import logging
    if app.debug:
        app.logger.setLevel(logging.DEBUG)
    else:
        app.logger.setLevel(logging.INFO)
    
    # 初始化安全配置
    _init_security(app)
    
    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    
    # 配置CORS
    _configure_cors(app)
    
    # 配置速率限制
    _configure_rate_limiting(app)
    
    # 配置安全头
    _configure_security_headers(app)
    
    # 注册蓝图
    from app.api import bp as api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # JWT错误处理
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        """检查token是否被撤销"""
        from app.models.token_blacklist import TokenBlacklist
        jti = jwt_payload['jti']
        return TokenBlacklist.is_jti_blacklisted(jti)
    
    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        """撤销token回调"""
        return {
            'error': 'Token Revoked',
            'message': '令牌已被撤销'
        }, 401
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        """过期token回调"""
        return {
            'error': 'Token Expired',
            'message': '令牌已过期'
        }, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        """无效token回调"""
        return {
            'error': 'Invalid Token',
            'message': '无效的令牌'
        }, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        """缺少token回调"""
        return {
            'error': 'Authorization Required',
            'message': '需要授权令牌'
        }, 401
    
    return app


def _init_security(app):
    """初始化安全设置"""
    from app.utils.security import SecurityMiddleware
    
    # 初始化安全中间件
    security_middleware = SecurityMiddleware(app)


def _configure_cors(app):
    """配置CORS"""
    from app.utils.security import SecurityConfig
    
    # 使用统一的CORS配置
    cors_config = SecurityConfig.CORS_CONFIG.copy()
    
    # 如果设置了额外的前端URL，添加到允许列表
    if app.config.get('FRONTEND_URL'):
        additional_url = app.config['FRONTEND_URL']
        if additional_url not in cors_config['origins']:
            cors_config['origins'].append(additional_url)
    
    cors.init_app(app, **cors_config)


def _configure_rate_limiting(app):
    """配置速率限制"""
    from app.utils.security import SecurityConfig
    
    # 配置Redis存储（如果可用）
    if app.config.get('REDIS_URL'):
        app.config['RATELIMIT_STORAGE_URL'] = app.config['REDIS_URL']
    
    limiter.init_app(app)
    
    # 设置默认速率限制
    limiter.limit(SecurityConfig.RATE_LIMIT_CONFIG['default'])(lambda: None)


def _configure_security_headers(app):
    """配置安全头"""
    from app.utils.security import SecurityConfig
    
    # 使用统一的Talisman配置
    talisman.init_app(app, **SecurityConfig.TALISMAN_CONFIG)