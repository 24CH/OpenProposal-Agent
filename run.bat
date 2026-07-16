@echo off
chcp 65001 >nul
echo ============================================
echo  OpenProposal-Agent 启动中...
echo ============================================
echo.
echo  后端 API: http://localhost:8000
echo  前端界面: http://localhost:5173
echo.
echo  按 Ctrl+C 停止所有服务
echo ============================================
echo.

REM 启动后端（新窗口）
start "OpenProposal-后端" cmd /c "python -m uvicorn web.backend.api:app --host 0.0.0.0 --port 8000"

REM 等待后端启动
timeout /t 3 >nul

REM 启动前端（新窗口）
cd web\frontend
start "OpenProposal-前端" cmd /c "npm run dev"
cd ..\..

REM 自动打开浏览器
timeout /t 2 >nul
start http://localhost:5173

echo 服务已启动，关闭窗口即可停止
pause
