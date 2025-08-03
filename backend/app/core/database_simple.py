"""
简化版数据库连接和会话管理 - 支持SQLite和内存缓存
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import AsyncGenerator, Dict, Any, Optional
import json
import time

from .config import settings

# 创建异步数据库引擎
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite配置
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
    )
else:
    # PostgreSQL配置
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_pre_ping=True,
        pool_recycle=300,
    )

# 创建异步会话工厂
AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

# 创建基础模型类
Base = declarative_base()


class MemoryCache:
    """简单的内存缓存实现"""
    
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
    
    async def get(self, key: str) -> Optional[str]:
        """获取缓存值"""
        if key in self._cache:
            item = self._cache[key]
            if item['expires'] > time.time():
                return item['value']
            else:
                del self._cache[key]
        return None
    
    async def setex(self, key: str, ttl: int, value: str):
        """设置带过期时间的缓存值"""
        self._cache[key] = {
            'value': value,
            'expires': time.time() + ttl
        }
    
    async def close(self):
        """关闭连接（内存缓存无需关闭）"""
        pass


# 缓存客户端
if settings.REDIS_URL.startswith("memory"):
    cache_client = MemoryCache()
else:
    # 如果配置了真实的Redis URL，仍然使用Redis
    try:
        import redis.asyncio as redis
        cache_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
    except ImportError:
        # 如果没有安装redis，使用内存缓存
        cache_client = MemoryCache()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_cache():
    """获取缓存连接"""
    return cache_client


async def init_db():
    """初始化数据库"""
    async with engine.begin() as conn:
        # 创建所有表
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """关闭数据库连接"""
    await engine.dispose()
    await cache_client.close()