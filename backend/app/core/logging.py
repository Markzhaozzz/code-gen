"""
日志配置模块
使用loguru进行日志管理，支持文件输出和格式化
"""
import os
import sys
from pathlib import Path
from loguru import logger
from .config import settings


def setup_logging():
    """设置日志配置"""
    
    # 移除默认的控制台处理器
    logger.remove()
    
    # 创建日志目录
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # 日志格式
    if settings.LOG_FORMAT == "json":
        log_format = (
            "{"
            "\"time\": \"{time:YYYY-MM-DD HH:mm:ss.SSS}\", "
            "\"level\": \"{level}\", "
            "\"module\": \"{module}\", "
            "\"function\": \"{function}\", "
            "\"line\": \"{line}\", "
            "\"message\": \"{message}\""
            "}"
        )
    else:
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )
    
    # 添加控制台输出
    logger.add(
        sys.stdout,
        format=log_format,
        level=settings.LOG_LEVEL,
        colorize=True if settings.LOG_FORMAT != "json" else False,
        backtrace=True,
        diagnose=True
    )
    
    # 添加文件输出 - 所有日志
    logger.add(
        log_dir / "app.log",
        format=log_format,
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True,
        encoding="utf-8"
    )
    
    # 添加错误日志文件
    logger.add(
        log_dir / "error.log",
        format=log_format,
        level="ERROR",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True,
        encoding="utf-8"
    )
    
    # 添加代码生成专用日志文件
    logger.add(
        log_dir / "code_generation.log",
        format=log_format,
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True,
        encoding="utf-8",
        filter=lambda record: "code_generation" in record["extra"]
    )
    
    # 添加API请求日志文件
    logger.add(
        log_dir / "api_requests.log",
        format=log_format,
        level="INFO",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        backtrace=True,
        diagnose=True,
        encoding="utf-8",
        filter=lambda record: "api_request" in record["extra"]
    )
    
    logger.info("日志系统初始化完成")


def get_logger(name: str = None):
    """获取logger实例"""
    if name:
        return logger.bind(module=name)
    return logger


# 为不同模块创建专用logger
def get_code_generation_logger():
    """获取代码生成专用logger"""
    return logger.bind(code_generation=True)


def get_api_logger():
    """获取API请求专用logger"""
    return logger.bind(api_request=True)


def get_auth_logger():
    """获取认证专用logger"""
    return logger.bind(auth=True)


def get_database_logger():
    """获取数据库操作专用logger"""
    return logger.bind(database=True)