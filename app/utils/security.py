"""
安全配置和中间件
"""
import re
import html
from typing import Dict, Any, Optional
from flask import request, jsonify, current_app
from functools import wraps
from werkzeug.exceptions import BadRequest


class SecurityConfig:
    """安全配置类"""
    
    # 统一CORS配置
    CORS_CONFIG = {
        'origins': [
            'http://localhost:3000',  # Vue开发服务器
            'http://localhost:5173',  # Vite开发服务器
            'http://127.0.0.1:3000',
            'http://127.0.0.1:5173',
            # 可以通过环境变量添加更多域名
        ],
        'methods': ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
        'allow_headers': [
            'Content-Type',
            'Authorization',
            'X-Requested-With',
            'Accept',
            'Origin'
        ],
        'supports_credentials': True,
        'max_age': 3600  # 1小时
    }
    
    # 速率限制配置
    RATE_LIMIT_CONFIG = {
        'default': '1000 per hour',  # 默认限制
        'auth': '10 per minute',     # 认证相关API
        'api': '100 per minute',     # 一般API
        'admin': '200 per minute',   # 管理员API
        'upload': '20 per minute',   # 上传相关
    }
    
    # 统一Talisman安全头配置
    TALISMAN_CONFIG = {
        'force_https': False,  # 统一设为False，避免开发环境问题
        'strict_transport_security': False,  # 统一设为False
        'content_security_policy': {
            'default-src': "'self'",
            'script-src': "'self' 'unsafe-inline' 'unsafe-eval'",  # 允许内联脚本，兼容开发
            'style-src': "'self' 'unsafe-inline'",
            'img-src': "'self' data: https:",
            'font-src': "'self' data:",
            'connect-src': "'self' https://generativelanguage.googleapis.com",  # Gemini API
            'frame-ancestors': "'none'",
        },
        'referrer_policy': 'strict-origin-when-cross-origin',
        'feature_policy': {
            'geolocation': "'none'",
            'microphone': "'none'",
            'camera': "'none'",
        }
    }


class InputValidator:
    """输入验证和清理类"""
    
    # 常用正则表达式
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_]{3,20}$')
    PASSWORD_PATTERN = re.compile(r'^.{8,128}$')  # 8-128字符
    
    # 危险字符模式
    XSS_PATTERNS = [
        re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL),
        re.compile(r'javascript:', re.IGNORECASE),
        re.compile(r'on\w+\s*=', re.IGNORECASE),
        re.compile(r'<iframe[^>]*>.*?</iframe>', re.IGNORECASE | re.DOTALL),
    ]
    
    SQL_INJECTION_PATTERNS = [
        re.compile(r'\b(union|select|insert|update|delete|drop|create|alter)\b', re.IGNORECASE),
        re.compile(r'[\'";]', re.IGNORECASE),
        re.compile(r'--', re.IGNORECASE),
        re.compile(r'/\*.*?\*/', re.IGNORECASE | re.DOTALL),
    ]
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """验证邮箱格式"""
        if not email or len(email) > 254:
            return False
        return bool(InputValidator.EMAIL_PATTERN.match(email))
    
    @staticmethod
    def validate_username(username: str) -> bool:
        """验证用户名格式"""
        if not username:
            return False
        return bool(InputValidator.USERNAME_PATTERN.match(username))
    
    @staticmethod
    def validate_password(password: str) -> bool:
        """验证密码格式"""
        if not password:
            return False
        return bool(InputValidator.PASSWORD_PATTERN.match(password))
    
    @staticmethod
    def sanitize_html(text: str) -> str:
        """清理HTML内容"""
        if not text:
            return text
        
        # HTML转义
        text = html.escape(text)
        
        # 移除危险的XSS模式
        for pattern in InputValidator.XSS_PATTERNS:
            text = pattern.sub('', text)
        
        return text
    
    @staticmethod
    def check_sql_injection(text: str) -> bool:
        """检查SQL注入攻击"""
        if not text:
            return False
        
        for pattern in InputValidator.SQL_INJECTION_PATTERNS:
            if pattern.search(text):
                return True
        
        return False
    
    @staticmethod
    def validate_json_input(data: Dict[str, Any], required_fields: list = None, 
                          max_length: Dict[str, int] = None) -> tuple[bool, str]:
        """
        验证JSON输入数据
        
        Args:
            data: 输入数据
            required_fields: 必需字段列表
            max_length: 字段最大长度限制
            
        Returns:
            (是否有效, 错误信息)
        """
        if not isinstance(data, dict):
            return False, "输入数据必须是JSON对象"
        
        # 检查必需字段
        if required_fields:
            missing_fields = []
            for field in required_fields:
                if field not in data or not data.get(field):
                    missing_fields.append(field)
            
            if missing_fields:
                return False, f"缺少必需字段: {', '.join(missing_fields)}"
        
        # 检查字段长度
        if max_length:
            for field, max_len in max_length.items():
                if field in data and isinstance(data[field], str):
                    if len(data[field]) > max_len:
                        return False, f"字段 {field} 长度超过限制 ({max_len})"
        
        # 检查SQL注入
        for key, value in data.items():
            if isinstance(value, str):
                if InputValidator.check_sql_injection(value):
                    return False, f"字段 {key} 包含非法字符"
        
        return True, ""


def validate_request_data(required_fields: list = None, max_length: Dict[str, int] = None):
    """
    请求数据验证装饰器
    
    Args:
        required_fields: 必需字段列表
        max_length: 字段最大长度限制
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # 检查Content-Type
            if not request.is_json:
                return jsonify({
                    'error': 'Bad Request',
                    'message': '请求必须是JSON格式'
                }), 400
            
            # 获取JSON数据
            try:
                data = request.get_json()
            except Exception:
                return jsonify({
                    'error': 'Bad Request',
                    'message': '无效的JSON格式'
                }), 400
            
            # 验证数据
            is_valid, error_msg = InputValidator.validate_json_input(
                data, required_fields, max_length
            )
            
            if not is_valid:
                return jsonify({
                    'error': 'Validation Error',
                    'message': error_msg
                }), 400
            
            # 清理HTML内容
            for key, value in data.items():
                if isinstance(value, str):
                    data[key] = InputValidator.sanitize_html(value)
            
            # 将清理后的数据添加到request对象
            request.validated_json = data
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def security_headers(f):
    """添加安全响应头的装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        response = f(*args, **kwargs)
        
        # 如果response是tuple，需要转换为Response对象
        if isinstance(response, tuple):
            from flask import make_response
            response = make_response(response)
        
        # 添加安全头
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        return response
    return decorated_function


class SecurityMiddleware:
    """安全中间件类"""
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """初始化安全中间件"""
        app.before_request(self.before_request)
        app.after_request(self.after_request)
    
    def before_request(self):
        """请求前处理"""
        # 检查请求大小
        if request.content_length and request.content_length > 10 * 1024 * 1024:  # 10MB
            return jsonify({
                'error': 'Request Too Large',
                'message': '请求体过大'
            }), 413
        
        # 检查User-Agent
        user_agent = request.headers.get('User-Agent', '')
        if not user_agent or len(user_agent) > 500:
            current_app.logger.warning(f"可疑的User-Agent: {user_agent}")
        
        # 记录可疑请求
        if self._is_suspicious_request():
            current_app.logger.warning(
                f"可疑请求: {request.method} {request.url} "
                f"from {request.remote_addr}"
            )
    
    def after_request(self, response):
        """请求后处理"""
        # 移除敏感信息头
        response.headers.pop('Server', None)
        response.headers.pop('X-Powered-By', None)
        
        return response
    
    def _is_suspicious_request(self) -> bool:
        """检查是否为可疑请求"""
        # 检查路径遍历攻击
        if '../' in request.path or '..\\' in request.path:
            return True
        
        # 检查常见攻击路径
        suspicious_paths = [
            '/admin', '/wp-admin', '/phpmyadmin', 
            '/.env', '/config', '/backup'
        ]
        
        for path in suspicious_paths:
            if path in request.path.lower():
                return True
        
        return False