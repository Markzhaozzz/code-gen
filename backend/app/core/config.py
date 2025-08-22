"""
应用配置管理
"""
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用设置"""
    
    # 应用基础配置
    APP_NAME: str = "AI代码生成助手"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 安全配置
    SECRET_KEY: str = Field(..., description="JWT密钥")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24小时
    
    # 数据库配置
    DATABASE_URL: str = Field(..., description="PostgreSQL数据库URL")
    REDIS_URL: str = Field(..., description="Redis连接URL")
    
    # 大模型API配置
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    # 豆包(Ark)配置
    ARK_API_KEY: Optional[str] = None
    ARK_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"
    # 默认切换为豆包
    DEFAULT_MODEL_PROVIDER: str = "doubao"
    DEFAULT_MODEL_NAME: str = "doubao-1-5-pro-32k-250115"
    
    # LangChain配置
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: Optional[str] = None
    
    # 限流配置
    RATE_LIMIT_PER_MINUTE: int = 60
    MAX_REQUEST_SIZE: int = 1024 * 1024  # 1MB
    
    # CORS配置
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    ENABLE_CACHE: bool = True
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" 或 "colored"
    LOG_DIR: str = "logs"
    LOG_ROTATION: str = "10 MB"
    LOG_RETENTION: str = "30 days"
    LOG_COMPRESSION: str = "zip"
    
    # 项目生成配置
    PROJECTS_DIR: str = "generated_projects"
    MAX_PROJECT_SIZE_MB: int = 100  # 单个项目最大100MB
    MAX_PROJECTS_PER_USER: int = 10  # 每用户最多10个项目
    PROJECT_RETENTION_DAYS: int = 30  # 项目保留30天
    
    # 安全配置
    ENABLE_SECURITY_CHECKS: bool = True
    MAX_INPUT_LENGTH: int = 10000  # 最大输入长度
    SECURITY_CACHE_TTL: int = 3600  # 安全检查缓存1小时
    
    # 工作流配置
    ENABLE_PARALLEL_GENERATION: bool = True
    MAX_CONCURRENT_PROJECTS: int = 5  # 最大并发项目生成数
    GENERATION_TIMEOUT_MINUTES: int = 30  # 生成超时时间
    
    # 文件预览配置
    PREVIEW_MAX_FILE_SIZE_KB: int = 1024  # 预览文件最大1MB
    SUPPORTED_PREVIEW_EXTENSIONS: List[str] = [
        ".py", ".js", ".html", ".css", ".md", ".txt", ".json", ".yml", ".yaml"
    ]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 全局设置实例
settings = Settings() 