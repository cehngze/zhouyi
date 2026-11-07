@echo off
chcp 65001 >nul
title 周易综合术数平台 - API服务器

echo ============================================
echo   周易综合术数平台 v4.0 - API 服务器
echo ============================================
echo.
echo  项目路径: %~dp0
echo  Python: 当前已激活环境的 python
echo.

REM 切换到项目目录
cd /d "%~dp0"

REM 使用当前已激活环境，统一托管 Node 与 FastAPI
echo 正在启动 API 服务器...
echo.
echo  API根路径: http://127.0.0.1:8000/
echo  API文档:   http://127.0.0.1:8000/docs
echo  前端开发:   cd ..\frontend ^&^& npm run dev
echo.
echo 按 Ctrl+C 停止服务器
echo --------------------------------------------
echo.

python start_local.py %*
set "START_EXIT_CODE=%ERRORLEVEL%"

pause
exit /b %START_EXIT_CODE%
