@echo off
chcp 65001 >nul
echo ========================================
echo   Live2D 情绪分析桌面应用 - 启动脚本
echo ========================================
echo.

echo [1/3] 检查 Node.js 环境...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到 Node.js，请先安装 Node.js
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)
echo Node.js 已安装
echo.

echo [2/3] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo Python 已安装
echo.

echo [3/3] 检查依赖是否已安装...
if not exist "node_modules" (
    echo 正在安装 Node.js 依赖...
    call npm install
)

if not exist "backend\venv" (
    echo 正在创建 Python 虚拟环境...
    cd backend
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
    cd ..
)

echo.
echo ========================================
echo   启动应用...
echo ========================================
echo.

call npm start

pause