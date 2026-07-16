"""FastAPI 路由 — 开题报告审核 API"""

import os, sys, uuid, json, threading, time, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from proposal_review_agent.graph.workflow import run_review
from proposal_review_agent.config import TASK_TTL_SECONDS

app = FastAPI(title="OpenProposal-Agent API", version="1.0")

# CORS: 限制为本地开发和生产域名
ALLOWED_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# 上传限制
MAX_UPLOAD_SIZE_MB = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "50"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# 并发限制
MAX_WORKERS = int(os.environ.get("MAX_REVIEW_WORKERS", "3"))
_review_executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)

# 存储审核任务
_tasks: dict[str, dict] = {}
_tasks_lock = threading.Lock()
UPLOAD_DIR = Path(os.path.dirname(os.path.abspath(__file__))).parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def _sanitize_filename(filename: str) -> str:
    """清理文件名，移除危险字符和路径穿越"""
    # 取基础文件名（去掉路径）
    name = Path(filename).name
    # 移除 Windows/Linux 危险字符
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)
    # 防止以点开头（隐藏文件）
    name = name.lstrip('.')
    if not name:
        name = "uploaded_file"
    return name


def _cleanup_expired_tasks():
    """清理过期的审核任务，跳过正在运行的任务"""
    now = time.time()
    expired = []
    with _tasks_lock:
        for task_id, task in list(_tasks.items()):
            if task.get("status") in ("running", "pending"):
                continue  # 不删除正在执行的任务
            if now - task.get("created_at", 0) > TASK_TTL_SECONDS:
                expired.append(task_id)
        for task_id in expired:
            del _tasks[task_id]
    if expired:
        print(f"[清理] 删除 {len(expired)} 个过期任务（TTL={TASK_TTL_SECONDS}s）")


def _cleanup_scheduler():
    """后台定时器，每 5 分钟执行一次过期清理"""
    while True:
        time.sleep(300)
        _cleanup_expired_tasks()


# 启动后台任务清理线程
_cleanup_thread = threading.Thread(target=_cleanup_scheduler, daemon=True)
_cleanup_thread.start()


class TaskStatus(BaseModel):
    task_id: str
    status: str
    progress: str
    result: dict | None


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传开题报告并启动审核"""
    if not file.filename or not file.filename.lower().endswith(('.docx', '.pdf')):
        raise HTTPException(400, "仅支持 DOCX 和 PDF 格式")

    task_id = uuid.uuid4().hex[:12]
    safe_name = _sanitize_filename(file.filename)
    file_path = UPLOAD_DIR / f"{task_id}_{safe_name}"

    # 读取并限制大小
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"文件过大，最大 {MAX_UPLOAD_SIZE_MB}MB")
    file_path.write_bytes(content)

    now = time.time()
    task = {
        "task_id": task_id,
        "status": "pending",
        "progress": "已上传，等待审核...",
        "result": None,
        "file_path": str(file_path),
        "filename": file.filename,
        "created_at": now,
    }
    with _tasks_lock:
        _tasks[task_id] = task

    # 使用线程池（限制并发）
    _review_executor.submit(_run_review_task, task_id, str(file_path))

    return {"task_id": task_id, "status": "pending"}


def _run_review_task(task_id: str, file_path: str):
    """后台运行审核（线程安全）"""
    with _tasks_lock:
        task = _tasks.get(task_id)
        if not task:
            return
        task["status"] = "running"
        task["started_at"] = time.time()
        task["progress"] = "正在解析文档..."

    try:
        result = run_review(file_path)
        with _tasks_lock:
            if task_id in _tasks:
                t = _tasks[task_id]
                # 检查 run_review 是否返回了错误
                if "error" in result and not result.get("json_output"):
                    t["status"] = "failed"
                    t["progress"] = f"审核失败: {result['error']}"
                    t["result"] = result
                else:
                    t["status"] = "completed"
                    t["progress"] = "审核完成"
                    t["result"] = result
                t["finished_at"] = time.time()
    except Exception as e:
        with _tasks_lock:
            if task_id in _tasks:
                t = _tasks[task_id]
                t["status"] = "failed"
                t["progress"] = f"审核失败: {str(e)}"
                t["result"] = {"error": str(e)}
                t["finished_at"] = time.time()


@app.get("/api/review/{task_id}/status")
async def get_status(task_id: str):
    """查询审核进度"""
    with _tasks_lock:
        task = _tasks.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")

    started_at = task.get("started_at")
    elapsed = None
    if started_at:
        if task["status"] == "completed" or task["status"] == "failed":
            elapsed = round((task.get("finished_at", time.time()) - started_at), 1)
        else:
            elapsed = round((time.time() - started_at), 1)

    return {
        "task_id": task_id,
        "status": task["status"],
        "progress": task["progress"],
        "filename": task.get("filename", ""),
        "elapsed_seconds": elapsed,
    }


@app.get("/api/review/{task_id}/result")
async def get_result(task_id: str):
    """获取完整审核结果"""
    with _tasks_lock:
        task = _tasks.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    if task["status"] == "failed":
        return {
            "task_id": task_id,
            "status": "failed",
            "progress": task.get("progress", ""),
            "error": task.get("result", {}).get("error", "未知错误"),
        }
    if task["status"] != "completed":
        return {"task_id": task_id, "status": task["status"], "progress": task["progress"]}
    result = task.get("result")
    if not result or not isinstance(result, dict):
        return {"task_id": task_id, "status": task["status"], "error": "结果数据异常"}
    return result.get("json_output", {})


@app.get("/api/review/{task_id}/report")
async def get_report(task_id: str):
    """下载 Markdown 报告"""
    with _tasks_lock:
        task = _tasks.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    result = task.get("result") or {}
    report = result.get("report", "")
    if not report:
        raise HTTPException(404, "报告尚未生成")

    # 使用内存中的报告内容，不再写临时文件
    filename = f"审核报告_{task.get('filename', 'report')}.md"
    return JSONResponse(
        {"report": report, "filename": filename},
        headers={"X-Report-Filename": filename},
    )


@app.get("/api/review/{task_id}/report/json")
async def get_report_json(task_id: str):
    """下载 JSON 结果"""
    with _tasks_lock:
        task = _tasks.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    result = task.get("result") or {}
    json_output = result.get("json_output", {})
    return JSONResponse(json_output)
