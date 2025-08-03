# 日志系统使用指南

## 概述

本项目已集成 `loguru` 日志组件，提供强大的日志记录功能。日志会自动写入文件，并支持按大小轮转和压缩。

## 日志配置

### 配置文件位置
- `backend/app/core/config.py` - 主要配置
- `backend/app/core/logging.py` - 日志设置

### 配置选项
```python
LOG_LEVEL: str = "INFO"           # 日志级别: DEBUG, INFO, WARNING, ERROR
LOG_FORMAT: str = "json"          # 日志格式: "json" 或 "colored"
LOG_DIR: str = "logs"             # 日志目录
LOG_ROTATION: str = "10 MB"       # 轮转大小
LOG_RETENTION: str = "30 days"    # 保存天数
LOG_COMPRESSION: str = "zip"      # 压缩格式
```

## 日志文件

### 自动生成的日志文件
- `logs/app.log` - 应用主日志（所有级别）
- `logs/error.log` - 错误日志（ERROR 级别）
- `logs/code_generation.log` - 代码生成专用日志
- `logs/api_requests.log` - API请求日志
- `logs/simple_server.log` - 简单服务器日志
- `logs/simple_server_error.log` - 简单服务器错误日志

### 日志轮转和清理
- 文件达到 10MB 自动轮转
- 保留 30 天的日志文件
- 旧文件自动压缩为 ZIP 格式

## 如何使用

### 1. FastAPI 应用日志

```python
from app.core.logging import get_logger, get_code_generation_logger

# 通用日志记录器
logger = get_logger(__name__)
logger.info("这是一条信息日志")
logger.warning("这是一条警告日志")
logger.error("这是一条错误日志")

# 代码生成专用日志记录器
code_gen_logger = get_code_generation_logger()
code_gen_logger.info("代码生成开始", extra={"user_id": 123, "language": "python"})
```

### 2. 简单服务器日志

简单服务器 (`simple_server.py`) 已经自动配置了日志，会记录：
- 所有HTTP请求和响应
- 代码生成过程
- 错误和异常

### 3. 启动应用查看日志

#### 启动 FastAPI 应用:
```bash
cd backend
python main.py
```

#### 启动简单服务器:
```bash
cd backend
python simple_server.py
```

## 日志级别说明

- `DEBUG` - 调试信息，开发时使用
- `INFO` - 正常操作信息
- `WARNING` - 警告信息，需要注意但不会中断程序
- `ERROR` - 错误信息，程序出现问题

## 日志格式

### JSON 格式 (生产环境推荐)
```json
{
  "time": "2024-01-15 10:30:45.123",
  "level": "INFO",
  "module": "code_service",
  "function": "generate_code",
  "line": 42,
  "message": "开始代码生成任务"
}
```

### 彩色格式 (开发环境)
```
2024-01-15 10:30:45.123 | INFO     | code_service:generate_code:42 | 开始代码生成任务
```

## 实时查看日志

### 查看所有日志
```bash
# Windows
tail -f logs/app.log

# 或使用 PowerShell
Get-Content logs/app.log -Wait
```

### 查看错误日志
```bash
# Windows PowerShell
Get-Content logs/error.log -Wait
```

### 查看代码生成日志
```bash
# Windows PowerShell
Get-Content logs/code_generation.log -Wait
```

## 环境变量配置

在 `.env` 文件中可以覆盖默认配置：

```env
LOG_LEVEL=DEBUG
LOG_FORMAT=colored
LOG_DIR=custom_logs
LOG_ROTATION=50 MB
LOG_RETENTION=7 days
```

## 日志记录最佳实践

### 1. 使用合适的日志级别
```python
logger.debug("调试信息：变量值为 {}", value)
logger.info("用户 {} 登录成功", user_id)
logger.warning("API配额不足，剩余: {}", quota)
logger.error("数据库连接失败: {}", error_msg)
```

### 2. 使用结构化日志
```python
logger.info(
    "代码生成完成",
    extra={
        "user_id": user_id,
        "language": language,
        "generation_time": 2.5,
        "success": True
    }
)
```

### 3. 记录关键操作
- 用户登录/登出
- API调用开始和结束
- 数据库操作
- 错误和异常
- 性能指标

## 故障排查

### 查看最近的错误
```bash
# 查看最近100行错误日志
tail -n 100 logs/error.log
```

### 搜索特定错误
```bash
# 在日志中搜索特定内容
findstr "ERROR" logs/app.log
```

### 监控日志文件大小
```bash
# 查看日志文件大小
dir logs /s
```

## 注意事项

1. **敏感信息**: 不要记录密码、API密钥等敏感信息
2. **性能**: 过多的DEBUG日志会影响性能
3. **磁盘空间**: 定期检查日志文件大小和磁盘空间
4. **权限**: 确保应用有权限写入日志目录

## 日志示例

启动应用后，你会看到类似的日志：

```
2024-01-15 10:30:45.123 | INFO     | logging | 日志系统初始化完成
2024-01-15 10:30:45.124 | INFO     | main | 🚀 启动 AI代码生成助手 v0.1.0
2024-01-15 10:30:45.200 | INFO     | main | 📥 GET / from 127.0.0.1
2024-01-15 10:30:46.100 | INFO     | code_service | 🎯 开始代码生成任务
2024-01-15 10:30:48.500 | INFO     | code_service | ✅ 代码生成成功，代码长度: 156
```

这样你就可以轻松监控应用的运行状态和排查问题了！