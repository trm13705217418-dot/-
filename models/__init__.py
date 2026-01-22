from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def init_db(app):
    db.init_app(app)
    

    from .user import User
    from .conversation import Conversation, Message
    from .article import Article, Category, Tag
    from .assessment import Assessment, Question, AssessmentResult, UserAnswer
    from .daily_task import TaskTemplate, DailyTask, UserTaskStats, MoodRecord
    from .feedback import MessageFeedback  # 新增
    
    with app.app_context():

        db.create_all()
        print("数据库表创建完成")