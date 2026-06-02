$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Live2D 情绪分析桌面应用 - 启动脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/3] 检查 Node.js 环境..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version
    Write-Host "Node.js 已安装: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "错误: 未找到 Node.js，请先安装 Node.js" -ForegroundColor Red
    Write-Host "下载地址: https://nodejs.org/" -ForegroundColor Gray
    Read-Host "按回车键退出"
    exit 1
}
Write-Host ""

Write-Host "[2/3] 检查 Python 环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "Python 已安装: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "错误: 未找到 Python，请先安装 Python 3.8+" -ForegroundColor Red
    Write-Host "下载地址: https://www.python.org/downloads/" -ForegroundColor Gray
    Read-Host "按回车键退出"
    exit 1
}
Write-Host ""

Write-Host "[3/3] 检查依赖是否已安装..." -ForegroundColor Yellow

if (-not (Test-Path "node_modules")) {
    Write-Host "正在安装 Node.js 依赖..." -ForegroundColor Cyan
    npm install
}

if (-not (Test-Path "backend\venv")) {
    Write-Host "正在创建 Python 虚拟环境..." -ForegroundColor Cyan
    Set-Location backend
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Set-Location ..
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  启动应用..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

npm start