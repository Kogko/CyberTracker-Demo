from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text, DateTime, Table
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

# Django's default auth user
class User(Base):
    __tablename__ = "auth_user"
    id = Column(Integer, primary_key=True, index=True)
    password = Column(String(128))
    is_superuser = Column(Boolean, default=False)
    username = Column(String(150), unique=True, index=True)
    first_name = Column(String(150), default="")
    last_name = Column(String(150), default="")
    email = Column(String(254), default="")
    is_staff = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    date_joined = Column(DateTime)
    
    profile = relationship("UserProfile", back_populates="user", uselist=False)

class UserProfile(Base):
    __tablename__ = "news_userprofile"
    id = Column(Integer, primary_key=True, index=True)
    department = Column(String(150), default="")
    user_id = Column(Integer, ForeignKey("auth_user.id"), unique=True)
    
    user = relationship("User", back_populates="profile")

class Source(Base):
    __tablename__ = "news_source"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    slug = Column(String(50), unique=True)
    url = Column(String(200))
    source_type = Column(String(10), default="rss")
    
    articles = relationship("Article", back_populates="source")

class System(Base):
    __tablename__ = "news_system"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200))
    description = Column(Text, default="")
    
    articles = relationship("Article", secondary="news_article_systems", back_populates="systems")
    groups = relationship("ArticleGroup", secondary="news_group_systems", back_populates="systems")

class ArticleGroup(Base):
    __tablename__ = "news_articlegroup"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True)
    color = Column(String(10), default="#3b82f6")
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    articles = relationship("Article", secondary="news_article_groups", back_populates="groups")
    systems = relationship("System", secondary="news_group_systems", back_populates="groups")

# Many-to-Many association tables for Django mapping
article_systems = Table(
    'news_article_systems', Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('article_id', Integer, ForeignKey('news_article.id')),
    Column('system_id', Integer, ForeignKey('news_system.id'))
)

article_groups = Table(
    'news_article_groups', Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('article_id', Integer, ForeignKey('news_article.id')),
    Column('articlegroup_id', Integer, ForeignKey('news_articlegroup.id'))
)

group_systems = Table(
    'news_group_systems', Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('articlegroup_id', Integer, ForeignKey('news_articlegroup.id')),
    Column('system_id', Integer, ForeignKey('news_system.id'))
)

class Article(Base):
    __tablename__ = "news_article"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500))
    url = Column(String(200))
    published_at = Column(DateTime, nullable=True)
    summary = Column(Text, default="")
    gemini_summary = Column(Text, default="")
    gemini_risk_level = Column(String(20), default="")
    gemini_status = Column(String(20), default="")
    gemini_error = Column(Text, default="")
    cve_id = Column(String(100), default="")
    severity = Column(String(50), default="")
    category = Column(String(20), default="unknown")
    created_at = Column(DateTime, default=datetime.utcnow)
    source_id = Column(Integer, ForeignKey("news_source.id"))
    
    source = relationship("Source", back_populates="articles")
    systems = relationship("System", secondary=article_systems, back_populates="articles")
    groups = relationship("ArticleGroup", secondary=article_groups, back_populates="articles")
    review = relationship("Review", back_populates="article", uselist=False)

class Review(Base):
    __tablename__ = "news_review"
    id = Column(Integer, primary_key=True, index=True)
    reviewer_name = Column(String(150))
    is_related_to_plant = Column(Boolean, default=False)
    status = Column(String(20), default="pending")
    action_note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    article_id = Column(Integer, ForeignKey("news_article.id"), unique=True)
    
    article = relationship("Article", back_populates="review")

class UsageLog(Base):
    __tablename__ = "news_usagelog"
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(100))
    user_name = Column(String(150), default="")
    detail = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
