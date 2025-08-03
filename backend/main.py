"""
AI代码生成助手 - FastAPI主启动文件
"""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import uvicorn

# 导入应用组件
from app.core.config import settings
from app.core.logging import setup_logging, get_logger, get_api_logger
from app.core.database import get_db
from app.api import auth, code


# 初始化日志系统
setup_logging()
logger = get_logger(__name__)
api_logger = get_api_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时的初始化
    logger.info(f"🚀 启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"📡 运行模式: {'调试' if settings.DEBUG else '生产'}")
    logger.info(f"🌐 CORS 允许来源: {settings.ALLOWED_ORIGINS}")
    
    yield
    
    # 关闭时的清理
    logger.info("🛑 应用正在关闭...")


# 创建FastAPI应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于AI的智能代码生成助手API服务",
    debug=settings.DEBUG,
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加受信任主机中间件（生产环境安全）
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", settings.HOST]
    )


# 请求日志中间件
@app.middleware("http")
async def log_requests(request, call_next):
    """记录所有HTTP请求"""
    import time
    start_time = time.time()
    
    # 记录请求开始
    api_logger.info(
        f"📥 {request.method} {request.url.path}",
        extra={
            "method": request.method,
            "path": request.url.path,
            "query": str(request.url.query),
            "client_ip": request.client.host if request.client else "unknown"
        }
    )
    
    # 处理请求
    response = await call_next(request)
    
    # 计算处理时间
    process_time = time.time() - start_time
    
    # 记录响应
    api_logger.info(
        f"📤 {request.method} {request.url.path} -> {response.status_code} ({process_time:.3f}s)",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time": process_time,
            "client_ip": request.client.host if request.client else "unknown"
        }
    )
    
    return response


# 根路径
@app.get("/")
async def root():
    """API根路径"""
    logger.info("🏠 访问根路径")
    return {
        "message": f"欢迎使用 {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "status": "running",
        "docs_url": "/docs",
        "redoc_url": "/redoc"
    }


# 健康检查
@app.get("/health")
async def health_check():
    """健康检查端点"""
    logger.info("🏥 健康检查")
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "timestamp": None,  # 可以添加时间戳
        "environment": "development" if settings.DEBUG else "production"
    }


# 注册API路由
app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
app.include_router(code.router, prefix="/api/v1/code", tags=["代码生成"])


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(
        f"❌ 未处理的异常: {type(exc).__name__}: {str(exc)}",
        extra={
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
            "path": request.url.path,
            "method": request.method
        }
    )
    
    if settings.DEBUG:
        raise exc
    else:
        raise HTTPException(
            status_code=500,
            detail="内部服务器错误，请稍后重试"
        )


def main():
    """启动应用"""
    logger.info(f"🌟 准备启动服务器...")
    logger.info(f"📍 地址: http://{settings.HOST}:{settings.PORT}")
    logger.info(f"📚 API文档: http://{settings.HOST}:{settings.PORT}/docs")
    logger.info(f"🛑 按 Ctrl+C 停止服务")
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=False,  # 我们使用自定义的请求日志
    )


if __name__ == "__main__":
    main()