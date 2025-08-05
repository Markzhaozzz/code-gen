# AI代码生成助手

## 📖 项目简介

基于Claude AI的智能代码生成助手，支持自然语言描述生成高质量代码。使用LangChain框架集成大模型，提供简洁易用的Web界面。

**🎉 最新更新**: JavaScript错误已修复，前端界面完全正常！

## ✨ 核心功能

- 🤖 **智能代码生成**: 根据自然语言描述生成可执行代码
- 🌍 **多语言支持**: Python、JavaScript、HTML/CSS、Java、C++、Go、Rust等
- 🧠 **Claude AI驱动**: 使用最新的Claude-4-Sonnet模型
- ⚡ **代码执行**: Python代码自动执行，HTML网页实时预览
- 📋 **完善日志**: 结构化日志记录，性能监控
- 🎯 **即时生成**: 20-30秒响应，高质量输出
- 💻 **简洁界面**: 直观的Web界面，即开即用

## 🛠 技术栈

- **后端**: Python + FastAPI + LangChain
- **前端**: HTML + JavaScript (无框架依赖)
- **AI模型**: Anthropic Claude-4-Sonnet
- **部署**: 本地运行，无需Docker

## 🚀 快速开始

### 1. 环境要求
- **Python 3.9+** (推荐3.11+)
- **Anthropic API Key** (必需)
- **Windows系统** (推荐，已测试)

### 2. 配置环境变量
首先创建环境配置文件：
```bash
# 复制环境变量模板
copy env_example.txt .env

# 编辑 .env 文件，设置您的API密钥
ANTHROPIC_API_KEY=sk-ant-your-actual-api-key-here
```

### 3. 一键启动 (推荐)
```bash
# Windows用户 - 自动安装依赖并启动
.\start.bat
```

### 4. 访问应用 ⭐ **重要**
启动成功后，在浏览器中访问：

**✅ 正确访问地址：** http://localhost:8001/

**❌ 常见错误：**
- 不要直接双击 `enhanced_code_generator.html` 文件
- 不要使用 `file:///` 开头的本地文件地址
- 如果浏览器显示 `file://` 地址，请清除浏览器缓存或使用无痕模式

**🔧 如果无法访问：**
```bash
# 检查服务器状态
curl http://localhost:8001/health

# 应该返回：{"status": "healthy", "server": "simple"}
```

### 5. 手动启动 (可选)
如果自动启动失败，可以手动执行：
```bash
# 1. 创建虚拟环境
python -m venv backend/venv

# 2. 激活虚拟环境
backend\venv\Scripts\activate

# 3. 安装基础依赖
pip install pydantic-settings fastapi uvicorn langchain-core langchain-anthropic langgraph python-dotenv

# 4. 复制环境配置到backend目录
copy .env backend\.env

# 5. 启动服务器
cd backend
python simple_server.py
```

### 5. 验证启动
启动成功后，您将看到：
```
✅ ANTHROPIC_API_KEY 已配置
🌟 服务器已启动，监听端口 8001
```

访问以下地址确认服务正常：
- **健康检查**: http://localhost:8001/health
- **主界面**: http://localhost:8001/ ⭐ **这是你要访问的页面**
- **API文档**: http://localhost:8001/docs (如果可用)

**⚠️ 重要提醒：**
- 不要直接双击 `enhanced_code_generator.html` 文件
- 必须通过服务器访问：`http://localhost:8001/`
- 如果浏览器地址栏显示 `file:///` 开头，说明访问错误

### 6. 开始使用
1. **打开Web界面**: 访问 http://localhost:8001/
2. **描述需求**: 在输入框中描述你想要的项目功能
3. **AI生成代码**: AI将自动生成完整的项目代码
4. **查看项目**: 右侧可查看项目列表和历史版本
5. **迭代开发**: 选择项目后可提出修改需求

## 📁 项目结构

```
AI代码生成助手/
├── backend/                    # 后端代码
│   ├── app/                   # FastAPI应用核心
│   │   ├── api/              # API路由模块
│   │   │   ├── auth.py       # 认证路由
│   │   │   ├── code.py       # 代码生成路由
│   │   │   └── project.py    # 项目管理路由
│   │   ├── core/             # 核心配置
│   │   │   ├── config.py     # 应用配置
│   │   │   ├── database.py   # 数据库配置
│   │   │   └── logging.py    # 日志配置
│   │   ├── models/           # 数据模型
│   │   └── services/         # 业务服务
│   │       ├── langgraph_project_service.py  # LangGraph工作流
│   │       ├── project_generation_service.py # 项目生成服务
│   │       └── security_service.py           # 安全服务
│   ├── simple_server.py       # 🚀 简化HTTP服务器(当前使用)
│   ├── simple_project_manager.py # 项目管理器
│   ├── main.py               # FastAPI完整版入口
│   ├── requirements.txt      # Python依赖列表
│   ├── .env                  # 环境配置文件
│   ├── logs/                 # 日志文件目录
│   └── venv/                 # Python虚拟环境
├── generated_projects/        # 🎯 生成的项目存储目录
│   ├── {user_id}/           # 用户项目目录
│   │   └── {project_id}/    # 具体项目文件
├── enhanced_code_generator.html  # Web界面(增强版)
├── project_generator.html    # Web界面(项目版)
├── start.bat                 # 🚀 一键启动脚本
├── .env                      # 环境变量配置
├── env_example.txt          # 环境变量模板
└── README.md                # 📖 项目说明文档
```

## 📊 服务状态监控

### 实时日志监控
启动后在终端可以看到实时日志：
```
2025-08-04 22:14:47 | INFO | ✅ ANTHROPIC_API_KEY 已配置
2025-08-04 22:14:47 | INFO | 🌟 服务器已启动，监听端口 8001
2025-08-04 22:16:00 | INFO | 📥 GET /health from 127.0.0.1
2025-08-04 22:18:05 | INFO | 📋 获取项目列表成功，共 3 个项目
```

### 服务检查命令
```bash
# 检查端口监听
netstat -an | findstr :8001

# 查看Python进程
tasklist | findstr python

# 健康检查
curl http://localhost:8001/health
```

### 预期响应
```json
{
  "status": "healthy", 
  "server": "simple"
}
```

## 🎯 使用示例

### 示例请求
```
需求: "创建一个计算斐波那契数列的函数"
语言: Python
```

### 示例输出
```python
def fibonacci(n):
    """
    计算斐波那契数列的第n项
    Args:
        n (int): 位置索引
    Returns:
        int: 斐波那契数值
    """
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

# 优化版本 - 使用动态规划
def fibonacci_dp(n):
    if n <= 1:
        return n
    
    dp = [0, 1]
    for i in range(2, n + 1):
        dp.append(dp[i-1] + dp[i-2])
    
    return dp[n]
```

## 🔧 配置说明

### 环境变量
```bash
# 必填 - Anthropic API密钥
ANTHROPIC_API_KEY=sk-ant-your-key

# 服务器配置
HOST=0.0.0.0
PORT=8000

# 安全配置
SECRET_KEY=your-super-secret-key-change-this-in-production

# 数据库配置（可选，用于完整版）
DATABASE_URL=postgresql+asyncpg://codegen_user:codegen_pass@localhost:5432/codegen_db
REDIS_URL=redis://localhost:6379/0

# 模型配置
DEFAULT_MODEL_PROVIDER=anthropic
DEFAULT_MODEL_NAME=claude-sonnet-4-20250514
```

## 📡 API使用说明

### 健康检查
```bash
GET http://localhost:8001/health
```

### 代码生成
```bash
POST http://localhost:8001/api/v1/code/generate
Content-Type: application/json

{
  "requirement": "创建一个计算斐波那契数列的Python函数",
  "language": "python"
}
```

### 项目管理
```bash
# 获取项目列表
GET http://localhost:8001/api/v1/projects

# 获取项目详情
GET http://localhost:8001/api/v1/projects/{project_id}

# 更新项目
POST http://localhost:8001/api/v1/projects/{project_id}/update
```

## ⚠️ 故障排除

### 1. 启动失败
**问题**: `python main.py` 报错找不到文件
**解决**: 使用 `python backend/simple_server.py` 或运行 `start.bat`

### 2. 依赖安装失败
**问题**: `asyncpg` 或 `aiohttp` 编译失败，需要Visual C++
**解决**: 
```bash
# 只安装基础依赖，跳过编译包
pip install pydantic-settings fastapi uvicorn langchain-core langchain-anthropic langgraph python-dotenv
```

### 3. API Key配置问题
**问题**: `ValidationError: Field required [type=missing]`
**解决**: 
- 确保 `.env` 文件在项目根目录
- 确保 `backend/.env` 文件存在
- 检查API Key格式正确

### 4. 端口被占用
**问题**: 8001端口被占用
**解决**: 
```bash
# 查找占用进程
netstat -an | findstr :8001
# 或修改 simple_server.py 中的端口号
```

### 5. AI生成失败
**现象**: 日志显示 "AI生成失败，切换到本地模式"
**原因**: API配额不足或网络问题
**结果**: 系统会自动使用本地模板生成，功能依然可用

## ✅ 启动成功确认

### 成功启动的标志
当看到以下信息时，表示服务已成功启动：

```bash
✅ AI代码生成助手已启动！
📋 使用说明:
   1. 在浏览器中输入代码需求
   2. 选择编程语言  
   3. 点击"生成代码"
   4. Claude AI将为您生成智能代码

✅ ANTHROPIC_API_KEY 已配置
🌟 服务器已启动，监听端口 8001
```

### 测试服务
```bash
# 快速测试
curl http://localhost:8001/health

# 预期返回
{"status": "healthy", "server": "simple"}
```

## 🎯 当前版本特性

### v0.1.0 (当前版本)
- ✅ **简化HTTP服务器** - 基于Python标准库，启动迅速
- ✅ **Claude AI集成** - 支持最新Claude-3.5-Sonnet模型
- ✅ **LangGraph工作流** - 双工作流架构(简化版+完整版)
- ✅ **项目管理系统** - 支持项目创建、更新、版本控制
- ✅ **自动降级机制** - AI不可用时切换到本地模板
- ✅ **实时日志监控** - 结构化日志，易于调试
- ✅ **安全输入检查** - 内置安全验证机制
- ✅ **Windows优化** - 专门针对Windows环境测试

## 🚀 未来功能规划

- [ ] 代码解释与分析
- [ ] 代码优化建议  
- [ ] 多语言代码转换
- [ ] 单元测试自动生成
- [ ] 项目模板生成
- [ ] 代码审查功能
- [ ] Docker部署支持
- [ ] Web UI界面完善

## 🤝 贡献指南

欢迎提交Issue和Pull Request来改进项目！

## 📄 许可证

MIT License - 详见 LICENSE 文件

## 🔗 相关链接

- [Anthropic Claude API](https://docs.anthropic.com/)
- [LangChain文档](https://python.langchain.com/)
- [FastAPI文档](https://fastapi.tiangolo.com/)

---

**现在就开始使用Claude AI生成您的第一个智能代码吧！** 🚀