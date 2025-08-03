@echo off
chcp 65001 >nul
echo.
echo 🤖 AI代码生成助手 启动脚本
echo ================================
echo.

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到Python。请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "backend\venv\Scripts\python.exe" (
    echo 📦 创建Python虚拟环境...
    python -m venv backend\venv
    if errorlevel 1 (
        echo ❌ 创建虚拟环境失败
        pause
        exit /b 1
    )
)

REM 激活虚拟环境并安装依赖
echo 🔧 安装依赖包...
call backend\venv\Scripts\activate.bat
pip install -r backend\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/ --trusted-host pypi.tuna.tsinghua.edu.cn

REM 检查环境变量文件
if not exist ".env" (
    echo 📝 创建环境配置文件...
    copy env_example.txt .env
    echo.
    echo ⚠️  请编辑 .env 文件，配置您的 ANTHROPIC_API_KEY
    echo 然后重新运行此脚本
    pause
    exit /b 1
)

REM 启动服务器
echo.
echo 🚀 启动AI代码生成服务器...
echo 📡 服务器地址: http://localhost:8001
echo 🌐 前端界面: test_api.html
echo 🛑 按 Ctrl+C 停止服务器
echo.
start /b .\backend\venv\Scripts\python.exe backend\simple_server.py

REM 等待服务器启动
timeout /t 3 /nobreak >nul

REM 打开前端界面
echo 🌐 打开AI代码生成器界面...
start test_api.html

echo.
echo ✅ AI代码生成助手已启动！
echo 📋 使用说明:
echo    1. 在浏览器中输入代码需求
echo    2. 选择编程语言
echo    3. 点击"生成代码"
echo    4. Claude AI将为您生成智能代码
echo.
pause