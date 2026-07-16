"""一键启动 OpenProposal-Agent Web 系统"""
import os, sys, subprocess, time, webbrowser, signal

BASE = os.path.dirname(os.path.abspath(__file__))

def main():
    print("=" * 60)
    print(" OpenProposal-Agent Web 系统")
    print("=" * 60)

    # 启动 FastAPI 后端
    print("\n[1/2] 启动后端 API (port 8000)...")
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "web.backend.api:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd=BASE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    # 启动 Vite 前端
    frontend_dir = os.path.join(BASE, "web", "frontend")
    print("[2/2] 启动前端 (port 5173)...")

    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    frontend = subprocess.Popen(
        [npm, "run", "dev"],
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=(sys.platform == "win32"),
    )

    print("\n" + "=" * 60)
    print(" 后端 API: http://localhost:8000")
    print(" 前端界面: http://localhost:5173")
    print("=" * 60)
    print("\n按 Ctrl+C 停止服务\n")

    time.sleep(2)
    webbrowser.open("http://localhost:5173")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在关闭...")
        frontend.terminate()
        backend.terminate()
        print("已停止")


if __name__ == "__main__":
    main()
