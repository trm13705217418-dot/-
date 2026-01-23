"""
文章模型
"""
from datetime import datetime
from enum import Enum
from app import db


class ArticleDifficulty(Enum):
    BEGINNER = 'beginner'
    INTERMEDIATE = 'intermediate'
    ADVANCED = 'advanced'


class ArticleStatus(Enum):
    DRAFT = 'draft'
    PUBLISHED = 'published'
    ARCHIVED = 'archived'


class Category(db.Model):
    """文章分类模型"""
    __tablename__ = 'article_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    slug = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)
    icon = db.Column(db.String(50), default='fa-book')  
    color = db.Column(db.String(7), default='#10b981')  
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    article_count = db.Column(db.Integer, default=0)  
    total_views = db.Column(db.Integer, default=0)  
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    articles_query = db.relationship('Article', backref='category', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'icon': self.icon,
            'color': self.color,
            'sort_order': self.sort_order,
            'is_active': self.is_active,
            'article_count': getattr(self, 'article_count', 0),
            'total_views': getattr(self, 'total_views', 0),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Category {self.name}>'


class Tag(db.Model):
    """文章标签模型"""
    __tablename__ = 'article_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    slug = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)
    color = db.Column(db.String(7), default='#6b7280')  
    use_count = db.Column(db.Integer, default=0)  
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'color': self.color,
            'use_count': self.use_count or 0,  
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Tag {self.name}>'


# 文章标签关联表
article_tags = db.Table('article_tag_relations',
    db.Column('article_id', db.Integer, db.ForeignKey('articles.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('article_tags.id'), primary_key=True)
)


class Article(db.Model):
    """文章模型"""
    __tablename__ = 'articles'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(300))
    slug = db.Column(db.String(200), nullable=False, unique=True)
    summary = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text, nullable=False)
    
    # 分类和标签
    category_id = db.Column(db.Integer, db.ForeignKey('article_categories.id'), nullable=False)
    tags = db.relationship('Tag', secondary=article_tags, backref=db.backref('articles', lazy='dynamic'))
    
    # 文章属性
    difficulty = db.Column(db.Enum(ArticleDifficulty), default=ArticleDifficulty.BEGINNER)
    read_time = db.Column(db.Integer, default=5) 
    status = db.Column(db.Enum(ArticleStatus), default=ArticleStatus.DRAFT)
    
    # 媒体文件
    image_url = db.Column(db.String(500))
    audio_url = db.Column(db.String(500))  
    
    # 统计信息
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    
    # SEO信息
    meta_title = db.Column(db.String(200))
    meta_description = db.Column(db.Text)
    meta_keywords = db.Column(db.String(500))
    
    # 作者信息
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    editor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # 时间戳
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime)
    
    # 关系
    author = db.relationship('User', foreign_keys=[author_id], backref='authored_articles')
    editor = db.relationship('User', foreign_keys=[editor_id], backref='edited_articles')
    bookmarks = db.relationship('ArticleBookmark', backref='article', lazy='dynamic', cascade='all, delete-orphan')
    ratings = db.relationship('ArticleRating', backref='article', lazy='dynamic', cascade='all, delete-orphan')
    
    def increment_view_count(self):
        """增加浏览次数"""
        self.view_count += 1
        if self.category:
            self.category.total_views += 1
        db.session.commit()
    
    def add_rating(self, user_id, rating_value):
        """添加评分"""
        existing_rating = ArticleRating.query.filter_by(
            article_id=self.id, 
            user_id=user_id
        ).first()
        
        if existing_rating:
            old_rating = existing_rating.rating
            existing_rating.rating = rating_value
            existing_rating.updated_at = datetime.utcnow()
        else:
            new_rating = ArticleRating(
                article_id=self.id,
                user_id=user_id,
                rating=rating_value
            )
            db.session.add(new_rating)
            self.rating_count += 1
        
        # 重新计算平均评分
        total_rating = sum(r.rating for r in self.ratings)
        self.rating = total_rating / self.rating_count if self.rating_count > 0 else 0
        
        db.session.commit()
    
    def is_bookmarked_by(self, user_id):
        """检查是否被用户收藏"""
        return self.bookmarks.filter_by(user_id=user_id).first() is not None
    
    def toggle_bookmark(self, user_id):
        """切换收藏状态"""
        bookmark = self.bookmarks.filter_by(user_id=user_id).first()
        if bookmark:
            db.session.delete(bookmark)
            return False
        else:
            new_bookmark = ArticleBookmark(article_id=self.id, user_id=user_id)
            db.session.add(new_bookmark)
            return True
    
    def get_related_articles(self, limit=6):
        """获取相关文章"""
        tag_ids = [tag.id for tag in self.tags]
        
        related = Article.query.filter(
            Article.id != self.id,
            Article.status == ArticleStatus.PUBLISHED,
            db.or_(
                Article.category_id == self.category_id,
                Article.tags.any(Tag.id.in_(tag_ids))
            )
        ).order_by(Article.view_count.desc()).limit(limit).all()
        
        return related
    
    def to_dict(self, include_content=False):
        """转换为字典"""
        data = {
            'id': self.id,
            'title': self.title,
            'subtitle': self.subtitle or '',
            'slug': self.slug,
            'summary': self.summary,
            'category_id': self.category_id,
            'difficulty': self.difficulty.value if self.difficulty else 'beginner',
            'difficulty_name': self.difficulty_name,
            'read_time': self.read_time or 5,
            'status': self.status.value if self.status else 'draft',
            'status_name': self.status_name,
            'image_url': self.image_url or '',
            'view_count': self.view_count or 0,
            'rating': float(self.rating) if self.rating else 0.0,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'meta_title': self.meta_title or '',
            'meta_description': self.meta_description or '',
            'meta_keywords': self.meta_keywords or '',
            'author_id': self.author_id
        }
        
        if include_content:
            data['content'] = self.content or ''
        
        # 添加分类信息
        if self.category:
            data['category'] = {
                'id': self.category.id,
                'name': self.category.name,
                'slug': self.category.slug,
                'icon': self.category.icon,
                'color': self.category.color
            }
        
        # 添加作者信息
        if self.author:
            data['author'] = {
                'id': self.author.id,
                'username': self.author.username
            }
        
        # 添加标签信息
        try:
            data['tags'] = [tag.name for tag in self.tags] if self.tags else []
        except Exception:
            data['tags'] = []
        
        return data
    
    @property
    def status_name(self):
        """状态显示名称"""
        status_names = {
            'draft': '草稿',
            'published': '已发布',
            'archived': '已归档'
        }
        return status_names.get(self.status.value if self.status else 'draft', '未知')
    
    @property
    def difficulty_name(self):
        """难度显示名称"""
        difficulty_names = {
            'beginner': '入门',
            'intermediate': '进阶',
            'advanced': '高级'
        }
        return difficulty_names.get(self.difficulty.value if self.difficulty else 'beginner', '未知')
    
    def __repr__(self):
        return f'<Article {self.title}>'


class ArticleBookmark(db.Model):
    """文章收藏模型"""
    __tablename__ = 'article_bookmarks'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    article_id = db.Column(db.Integer, db.ForeignKey('articles.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 唯一约束
    __table_args__ = (db.UniqueConstraint('user_id', 'article_id', name='unique_user_article_bookmark'),)
    
    user = db.relationship('User', backref='article_bookmarks')


class ArticleRating(db.Model):
    """文章评分模型"""
    __tablename__ = 'article_ratings'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    article_id = db.Column(db.Integer, db.ForeignKey('articles.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5分
    comment = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 唯一约束
    __table_args__ = (db.UniqueConstraint('user_id', 'article_id', name='unique_user_article_rating'),)
    
    user = db.relationship('User', backref='article_ratings')


class ArticleView(db.Model):
    """文章浏览记录模型"""
    __tablename__ = 'article_views'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    article_id = db.Column(db.Integer, db.ForeignKey('articles.id'), nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    reading_progress = db.Column(db.Float, default=0.0) 
    reading_time = db.Column(db.Integer, default=0) 
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref='article_view_records')
    article = db.relationship('Article', backref='view_records')