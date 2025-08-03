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
- Python 3.8+
- Anthropic API Key

### 2. 一键启动
```bash
# Windows用户
start.bat

# 或手动启动
python -m venv backend/venv
backend/venv/Scripts/activate
pip install -r backend/requirements.txt
python backend/simple_server.py
```

### 3. 配置API密钥
编辑 `.env` 文件，设置您的API密钥：
```
ANTHROPIC_API_KEY=sk-ant-your-api-key-here
```

### 4. 开始使用
1. 打开浏览器访问 `test_api.html`
2. 输入代码需求（如：创建一个排序算法）
3. 选择编程语言
4. 点击"生成代码"
5. 获得Claude AI生成的智能代码

## 📁 项目结构

```
AI代码生成助手/
├── backend/                 # 后端代码
│   ├── app/                # FastAPI应用
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   └── services/      # 业务服务
│   ├── simple_server.py   # 简化服务器(当前使用)
│   ├── requirements.txt   # Python依赖
│   └── venv/              # 虚拟环境
├── test_api.html           # Web界面
├── start.bat              # 启动脚本
├── .env                   # 环境配置
├── PRD.md                 # 产品需求文档
├── TECH_DESIGN.md         # 技术设计文档
└── README.md              # 项目说明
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

# 可选 - 模型配置
DEFAULT_MODEL_PROVIDER=anthropic
DEFAULT_MODEL_NAME=claude-sonnet-4-20250514
```

## 🚀 未来功能规划

- [ ] 代码解释与分析
- [ ] 代码优化建议  
- [ ] 多语言代码转换
- [ ] 单元测试自动生成
- [ ] 项目模板生成
- [ ] 代码审查功能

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