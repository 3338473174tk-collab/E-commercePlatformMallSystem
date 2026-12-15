@echo off
title 聚宝商城 - 启动器
cd /d "%~dp0"

echo ========================================
echo    聚宝商城 一键启动
echo ========================================
echo.

:: 配置便携版 Node.js 路径
set "NODE_DIR=%~dp0tools\node\node-v20.12.2-win-x64"
set "PATH=%NODE_DIR%;%PATH%"

:: 启动 Redis（D:\Redis，已运行则跳过）
echo [0/3] 检查 Redis 服务 ...
powershell -Command "if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 6379 -InformationLevel Quiet)) { Start-Process -WindowStyle Hidden -FilePath 'D:\Redis\redis-server.exe' -ArgumentList 'D:\Redis\redis.windows.conf'; Write-Output 'Redis 已启动' } else { Write-Output 'Redis 已在运行' }"

:: 启动后端（FastAPI 端口 8000）
echo [1/3] 启动后端服务 http://127.0.0.1:8000 ...
start "聚宝商城-后端" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

:: 等待后端初始化
timeout /t 8 /nobreak >nul

:: 启动前端（Vite 端口 5173）
echo [2/3] 启动前端服务 http://localhost:5173 ...
start "聚宝商城-前端" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ========================================
echo  启动完成！
echo  前端商城:  http://localhost:5173
echo  后端API:   http://127.0.0.1:8000
echo  API文档:   http://127.0.0.1:8000/docs
echo  管理员:    admin / admin123456
echo ========================================
echo.
echo 浏览器正在打开商城...
timeout /t 5 /nobreak >nul
start http://localhost:5173
pause
