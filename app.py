from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, current_user
from models import db, init_db
from models.user import User
from config import Config
import os

from routes.resources import resources_bp
from routes.admin_resources import admin_resources_bp
# 用于在启动时可选加载本地微调模型
from services.chat_service import ChatService
from config import AIConfig

def create_app():
    app = Flask(__name__)
    
    app.config.from_object(Config)
    
    init_db(app)

    # 可选：如果配置为使用本地模型，则在启动时预加载以减少第一次请求延迟
    try:
        if AIConfig.USE_LOCAL_MODEL:
            app.logger.info("配置为使用本地微调模型，正在预加载...")
            ChatService._init_local_pipeline()
            app.logger.info("本地模型预加载完成（或已失败，见日志）")
    except Exception:
        app.logger.exception("本地模型预加载发生异常")
    
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from routing.auth import auth_bp
    from routing.chat import chat_bp
    from routing.user import user_bp
    from routing.admin import admin_bp
    from routing.home import home_bp
    from routing.assessment import assessment_bp
    from routing.api_status import api_status_bp
    from routing.message_feedback import feedback_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(assessment_bp)
    app.register_blueprint(api_status_bp)
    app.register_blueprint(feedback_bp)
    

    app.register_blueprint(resources_bp)
    app.register_blueprint(admin_resources_bp)
    
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('chat.index'))
        return redirect(url_for('home.index'))
    
    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return render_template('errors/500.html'), 500
    
    return app
if __name__ == '__main__':
    app = create_app()
    print("访问地址: http://127.0.0.1:5001")
    print("聊天界面: http://127.0.0.1:5001/chat")
    print("管理后台: http://127.0.0.1:5001/admin")
    # 禁用 debug 模式避免自动重载导致模型重复加载和日志风暴
    app.run(debug=False, host='127.0.0.1', port=5001)