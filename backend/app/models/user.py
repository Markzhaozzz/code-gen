"""
用户相关数据模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..core.database import Base


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    
    # 用户配置
    preferred_language = Column(String(20), default="python")
    default_model = Column(String(50), default="claude-sonnet-4-20250514")
    api_quota = Column(Integer, default=100)  # 每日API调用配额
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关联关系
    sessions = relationship("UserSession", back_populates="user")
    code_requests = relationship("CodeRequest", back_populates="user")


class UserSession(Base):
    """用户会话模型"""
    __tablename__ = "user_sessions" 
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    session_name = Column(String(100), default="新会话")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关联关系
    user = relationship("User", back_populates="sessions")
    code_requests = relationship("CodeRequest", back_populates="session") 