@echo off
chcp 65001 >nul
title 周易综合术数平台 - API服务器

echo ============================================
echo   周易综合术数平台 v4.0 - API 服务器
echo ============================================
echo.
echo  项目路径: %~dp0
echo  Python:   %~dp0..\..\myenv\python.exe
echo.

REM 切换到项目目录
cd /d "%~dp0"

REM 使用 myenv 中的 Python 启动服务器
echo 正在启动 API 服务器...
echo.
echo  API根路径: http://127.0.0.1:8000/
echo  API文档:   http://127.0.0.1:8000/docs
echo  前端开发:   cd ..\frontend ^&^& npm run dev
echo.
echo 按 Ctrl+C 停止服务器
echo --------------------------------------------
echo.

"..\..\myenv\python.exe" -m uvicorn zhouyi.app:create_app --factory --host 127.0.0.1 --port 8000

pause
