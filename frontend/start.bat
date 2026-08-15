@echo off
chcp 65001 >nul
title 周易综合术数平台 - 前端开发服务器

echo ============================================
echo   周易综合术数平台 v4.0 - 前端开发服务器
echo ============================================
echo.
echo  项目路径: %~dp0
echo.
echo  首次运行请先执行: npm install
echo.
echo 正在检查依赖...
echo.

if not exist "node_modules\" (
    echo [警告] node_modules 不存在，正在安装依赖...
    call npm install
    if errorlevel 1 (
        echo [错误] npm install 失败，请手动执行
        pause
        exit /b 1
    )
)

echo.
echo 正在启动 Vite 开发服务器...
echo.
echo  前端地址: http://localhost:5173
echo  API代理:   /api/* → http://localhost:8000
echo.
echo 按 Ctrl+C 停止服务器
echo --------------------------------------------
echo.

call npm run dev

pause
