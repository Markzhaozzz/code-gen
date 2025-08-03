"""
数据库兼容性模块 - 自动选择使用简化版或完整版数据库配置
"""
import os

# 根据环境变量或数据库URL判断使用哪种配置
try:
    from .config import settings
    if settings.DATABASE_URL.startswith("sqlite") or settings.REDIS_URL.startswith("memory"):
        # 使用简化版
        from .database_simple import *
        print("📝 使用简化版数据库配置 (SQLite + 内存缓存)")
    else:
        # 使用完整版
        from .database import *
        print("📝 使用完整版数据库配置 (PostgreSQL + Redis)")
except Exception as e:
    # 如果完整版导入失败，回退到简化版
    try:
        from .database_simple import *
        print("📝 回退到简化版数据库配置")
    except Exception as e2:
        print(f"❌ 数据库配置导入失败: {e2}")
        raise