@echo off
chcp 65001 >nul
echo ============================================
echo  OpenProposal-Agent 一键安装
echo ============================================
echo.

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.11+
    pause
    exit /b 1
)

REM 检查 Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Node.js，请先安装 Node.js 18+
    pause
    exit /b 1
)

REM 1. 创建 .env（如不存在）
if not exist .env (
    echo [1/4] 创建 .env 配置文件...
    copy .env.example .env >nul
    echo   请编辑 .env 文件，填入你的 SILICONFLOW_API_KEY
) else (
    echo [1/4] .env 已存在，跳过
)

REM 2. 安装 Python 依赖
echo [2/4] 安装 Python 依赖...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo [错误] Python 依赖安装失败
    pause
    exit /b 1
)

REM 3. 构建知识库
echo [3/4] 构建 RAG 知识库...
python -m proposal_review_agent.main build-kb
if %errorlevel% neq 0 (
    echo [警告] 知识库构建失败，审核可能无法正常工作
)

REM 4. 安装前端依赖
echo [4/4] 安装前端依赖...
cd web\frontend
call npm install
cd ..\..

echo.
echo ============================================
echo  安装完成！
echo.
echo  请先编辑 .env 文件，填入你的 API Key
echo  然后运行 run.bat 启动系统
echo ============================================
pause
