@echo off
chcp 65001 >nul
title 食安小厨 - 高校食堂膳食智能助手
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.9+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b
)

if not exist "__pycache__" (
    echo [首次运行] 正在安装 Python 依赖，请稍等...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络连接
        pause
        exit /b
    )
)

cls
python run.py
pause