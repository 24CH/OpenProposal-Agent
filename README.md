# OpenProposal-Agent

本科毕业论文开题报告智能审核系统 — 基于 LangGraph 多 Agent 协同架构。

## 项目结构

```
E:\自然语言处理\
├── proposal_review_agent/        # 核心审核引擎
│   ├── agents/                   # 8 个审核 Agent
│   │   ├── structure_check.py   # 结构完整性检查
│   │   ├── content_quality.py   # 内容质量检查
│   │   ├── format_check.py      # 格式规范检查
│   │   ├── reference_check.py   # 参考文献检查 (+ CrossRef 在线验证)
│   │   ├── innovation.py        # 创新性评估
│   │   ├── feasibility.py       # 可行性分析
│   │   ├── risk_assessment.py   # 风险评估
│   │   └── summary.py           # 导师评审意见生成
│   ├── graph/workflow.py        # LangGraph 并行工作流
│   ├── rag/                     # RAG 知识库 (Chroma 向量数据库)
│   ├── document/parser.py       # DOCX/PDF 解析器
│   ├── scoring/calculator.py    # 加权评分计算
│   └── output/report.py         # Markdown/JSON 报告生成
├── web/                          # Web 系统
│   ├── backend/api.py           # FastAPI 后端
│   └── frontend/                # React 前端 (Vite + Ant Design + Recharts)
├── test_review.py               # CLI 测试脚本
├── requirements.txt             # Python 依赖
└── .env                         # API Key 配置
```

## 快速开始

### 1. 环境准备

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装前端依赖
cd web/frontend
npm install
cd ../..
```

### 2. 配置 API Key

编辑项目根目录下的 `.env` 文件：

```
SILICONFLOW_API_KEY=你的硅基流动APIKey
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_MODEL=deepseek-ai/DeepSeek-V3.2
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
```

或设置环境变量：

```powershell
# PowerShell
$env:SILICONFLOW_API_KEY = "你的Key"
```

```bash
# Git Bash / Linux
export SILICONFLOW_API_KEY="你的Key"
```

### 3. 构建 RAG 知识库（首次运行）

```bash
python -m proposal_review_agent.main build-kb
```

### 4. 启动

#### 方式 A：命令行运行

```bash
# 审核单个文件
python -m proposal_review_agent.main review "开题报告.docx"
```

#### 方式 B：Web 界面

```bash
# 终端1 — 启动后端
python -m uvicorn web.backend.api:app --host 0.0.0.0 --port 8000 --reload

# 终端2 — 启动前端
cd web/frontend
npm run dev
```

浏览器打开 **http://localhost:5173**

## 评分体系

| 维度 | 权重 | Agent |
|------|------|-------|
| 内容质量 | 30% | ContentQuality |
| 结构完整性 | 20% | Structure |
| 参考文献 | 15% | Reference |
| 创新性 | 15% | Innovation |
| 可行性 | 10% | Feasibility |
| 格式规范 | 10% | Format |

## 审核结论

- ≥85 分：同意开题
- 60-84 分：修改后开题
- <60 分：重新开题

## 审核规范依据

严格对齐以下文件：
- 《本科毕业论文（设计）开题报告总体要求》
- 《本科毕业论文（设计）撰写基本规范》

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/upload | 上传开题报告 (DOCX/PDF) |
| GET | /api/review/{id}/status | 查询审核进度 |
| GET | /api/review/{id}/result | 获取审核结果 JSON |
| GET | /api/review/{id}/report | 下载 Markdown 报告 |
| GET | /api/review/{id}/report/json | 下载 JSON 结果 |

## 技术栈

- **LLM**: DeepSeek-V3.2 (硅基流动)
- **Agent 框架**: LangGraph
- **向量数据库**: Chroma
- **嵌入模型**: BAAI/bge-large-zh-v1.5
- **后端**: FastAPI + Uvicorn
- **前端**: React 18 + Ant Design 5 + Recharts
- **文献验证**: CrossRef API
