"""
数据模型模块
"""
# 导入所有模型以确保它们被注册到SQLAlchemy
from app.models.user import User, UserRole
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.feedback import MessageFeedback
from app.models.token_blacklist import TokenBlacklist
from app.models.article import (
    Article, Category, Tag, ArticleBookmark, ArticleRating, ArticleView,
    ArticleDifficulty, ArticleStatus, article_tags
)
from app.models.assessment import (
    Assessment, Question, AssessmentResult, UserAnswer, ScoreRange
)
from app.models.daily_task import (
    TaskTemplate, DailyTask, UserTaskStats, MoodRecord,
    TaskType, TaskDifficulty
)