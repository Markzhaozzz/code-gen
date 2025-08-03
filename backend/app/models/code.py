"""
代码生成相关数据模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..core.database import Base


class CodeRequest(Base):
    """代码生成请求模型"""
    __tablename__ = "code_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    session_id = Column(Integer, ForeignKey("user_sessions.id"), nullable=True, index=True)
    
    # 请求内容
    requirement = Column(Text, nullable=False)  # 用户需求描述
    programming_language = Column(String(20), nullable=False, default="python")
    code_style = Column(String(20), default="standard")
    include_tests = Column(Boolean, default=False)
    include_docs = Column(Boolean, default=True)
    
    # 生成配置
    model_provider = Column(String(20), default="anthropic")
    model_name = Column(String(50), default="claude-sonnet-4-20250514")
    
    # 状态和结果
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关联关系
    user = relationship("User", back_populates="code_requests")
    session = relationship("UserSession", back_populates="code_requests")
    generated_codes = relationship("GeneratedCode", back_populates="request")


class GeneratedCode(Base):
    """生成的代码模型"""
    __tablename__ = "generated_codes"
    
    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("code_requests.id"), nullable=False, index=True)
    
    # 生成结果
    generated_code = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    suggestions = Column(JSON, nullable=True)  # 改进建议列表
    
    # 性能指标
    generation_time = Column(Float, nullable=True)  # 生成耗时（秒）
    tokens_used = Column(Integer, nullable=True)    # 使用的token数量
    
    # 质量评估
    is_valid = Column(Boolean, default=True)        # 代码是否有效
    syntax_errors = Column(JSON, nullable=True)     # 语法错误列表
    security_warnings = Column(JSON, nullable=True) # 安全警告
    
    # 用户反馈
    user_rating = Column(Integer, nullable=True)    # 用户评分 1-5
    user_feedback = Column(Text, nullable=True)     # 用户反馈
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关联关系
    request = relationship("CodeRequest", back_populates="generated_codes")


class CodeTemplate(Base):
    """代码模板模型"""
    __tablename__ = "code_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(20), nullable=False)
    category = Column(String(50), default="general")  # web, api, algorithm, etc.
    
    # 模板内容
    template_code = Column(Text, nullable=False)
    variables = Column(JSON, nullable=True)  # 模板变量定义
    
    # 使用统计
    usage_count = Column(Integer, default=0)
    is_public = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class CodeCache(Base):
    """代码生成缓存模型"""
    __tablename__ = "code_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    request_hash = Column(String(64), unique=True, nullable=False, index=True)
    
    # 请求参数
    requirement = Column(Text, nullable=False)
    language = Column(String(20), nullable=False)
    model_name = Column(String(50), nullable=False)
    
    # 缓存结果
    cached_code = Column(Text, nullable=False)
    cached_explanation = Column(Text, nullable=True)
    
    # 缓存统计
    hit_count = Column(Integer, default=1)
    last_accessed = Column(DateTime(timezone=True), server_default=func.now())
    
    created_at = Column(DateTime(timezone=True), server_default=func.now()) 