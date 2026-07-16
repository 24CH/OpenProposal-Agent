# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

OpenProposal-Agent：本科毕业论文开题报告智能审核系统。基于 LangGraph 多 Agent 协同架构，对上传的 DOCX/PDF 开题报告从结构、内容、格式、参考文献、创新性、可行性六个维度进行 AI 审核，输出加权评分、逐条规范检查、导师评审意见。

## 常用命令

### 后端

```bash
# 构建 RAG 知识库（首次运行或规范文档更新后）
python -m proposal_review_agent.main build-kb

# CLI 审核单个文件
python -m proposal_review_agent.main review "开题报告.docx"

# 启动后端 API（开发模式，热重载）
python -m uvicorn web.backend.api:app --host 0.0.0.0 --port 8000 --reload

# 快速测试（用项目自带的张三开题报告）
python test_review.py
```

### 前端

```bash
cd web/frontend
npm install        # 首次运行
npm run dev        # 开发模式（默认 5173 端口）
npm run build      # 生产构建
```

### 一键启动

```bash
python start_web.py   # 同时启动后端 + 前端，自动打开浏览器
```

## 环境配置

在项目根目录 `.env` 文件中配置（不提交到 git）。`.env` 值支持引号包裹（`KEY="value"`），引号会被自动剥离：

```
SILICONFLOW_API_KEY=你的硅基流动APIKey
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_MODEL=deepseek-ai/DeepSeek-V3.2
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5
# 可选配置
MAX_UPLOAD_SIZE_MB=50      # 上传大小限制，默认 50MB
MAX_REVIEW_WORKERS=3        # 并发审核线程数
CORS_ORIGINS=http://localhost:5173  # 允许的跨域来源
```

## 架构

### 三阶段 LangGraph 工作流

```
parse → (条件边: error? → finalize) → retrieve → [6 Agent 并行] → [risk] → finalize
                                                    ↓
                                               [summary?] ──────────↗
```

1. **parse** — DocumentParser 解析 DOCX/PDF → ProposalData。**解析失败时通过条件边直接跳到 finalize，避免下游 KeyError 崩溃。**
2. **retrieve** — 批量 embedding 查询（一次 API 调用覆盖 6 个维度）
3. **阶段1（并行）** — 6 个审核 Agent 独立运行，从 `state["rag_context"]` 读取预检索结果
4. **阶段2** — RiskAssessmentAgent 汇总风险；SummaryAgent 生成导师意见（可通过 `ENABLE_SUMMARY_AGENT` 开关）
5. **finalize** — 加权计分 + 生成 Markdown/JSON 报告

### 目录结构

```
proposal_review_agent/
  agents/           # 8 个 Agent：structure/format/content/reference/innovation/feasibility/risk/summary
    base.py         # 基类：LLM 调用（含3次重试）、JSON 提取、RAG 上下文检索、safe_str() 静态方法
  graph/
    workflow.py     # LangGraph 工作流定义（图编译缓存为模块级单例）
    state.py        # TypedDict(total=False) 状态定义——所有 key 可选，访问必须用 .get()
  rag/
    retriever.py    # 向量检索（单例模式 get_shared_retriever()）+ batch 检索
    knowledge_base.py # 知识库构建器（Chroma + OpenAIEmbeddingFunction）
    data/           # 规范文档：requirements.txt（开题报告要求）、writing_standards.txt（撰写规范）
  document/
    parser.py       # DOCX/PDF 解析 → ProposalData 结构化数据
    schema.py       # ProposalData / Reference 数据类
  scoring/
    calculator.py   # 加权评分（结构20% + 内容30% + 文献15% + 创新15% + 可行10% + 格式10%）
  output/
    report.py       # Markdown / JSON 报告生成
  config.py         # 所有配置常量（LLM、embedding、权重、截断长度等）
web/
  backend/api.py    # FastAPI：上传、轮询状态、获取结果/报告（ThreadPoolExecutor、文件名消毒、锁安全）
  frontend/         # React 18 + Ant Design 5 + Recharts
    src/App.jsx     # 主应用（650行，所有 UI 内联于此；6 个 components/*.jsx 为死代码未使用）
    src/main.jsx    # React 入口（使用 textContent 防 XSS，渲染失败时显示刷新按钮）
```

### Agent 机制

- 所有 Agent 继承 `BaseAgent`，实现 `run(proposal_data, **kwargs) -> dict`
- `BaseAgent.call_llm()` **自动注入当前日期上下文 + 3 次重试**（间隔 2s/4s/6s）
- `BaseAgent.safe_str(val)` — 静态方法，返回 `""` 而非 `None`，**所有 Agent 的 prompt 构建中涉及 `proposal_data` 字段切片时，必须用 `(field or '')[:N]` 防止 NoneType 崩溃**
- `BaseAgent.retrieve_context(dimension)` 优先返回预加载的 `_preloaded_context`（批量检索结果），fallback 到单独检索
- ReferenceCheckAgent 中 CrossRef 验证使用 `ThreadPoolExecutor` 并发（`CROSSREF_MAX_WORKERS=5`）
- 每个 Agent 输出结构化 JSON（含 score、rule_checks、suggestions 等）；LLM 返回 JSON 无类型校验，需注意 `score` 可能为字符串

### 文档解析器关键设计

`DocumentParser` 处理两种路径：

**DOCX 路径** (`_parse_docx`)：
- 遍历所有表格行，**聚合整行所有单元格文本**（非仅第一列）
- 使用 `_flexible_split_subsections()` 柔性拆分子章节
- 表格未提取到的字段用段落文本（`_extract_proposal_data`）兜底

**PDF/文本路径** (`_extract_proposal_data`)：
- 用 `_split_sections()` 按一级标题分割。**只匹配中文序号+顿号（`一、`～`五、`）**，不匹配数字+点号（`1.` `2.`）——那些是正文子标题，误匹配会切碎内容。部分文档用数字+顿号（`1、` `2、`）则作为备选格式
- 每个一级章节内调用 `_flexible_split_subsections()` 拆分子字段
- **`seen_sections` 防覆盖**：部分 PDF 末尾附有写作模板（如空白 `一、研究目标`），按章节标题顺序匹配后，已处理的章节号（一/二/三/四/五）不再重复赋值，防止模板空内容覆盖前面的真实数据

**`_flexible_split_subsections()` 三层匹配策略：**
1. 带编号子标题：支持 `（一）`、`(1)`、`2.1`、`1、`、`①` 等格式。**子标题后允许紧跟正文（同行），适配 PDF 中 `（一）研究目标：本文旨在...` 的常见格式**
2. 无编号纯关键词标题
3. 兜底：全部内容归入第一个字段

**已修复的典型 PDF 坑：**
- 子标题与正文同行（`（一）研究目标：内容...`）— 正则 `[\s：:]*(?:\n|$|(?=[^\s\n]))` 允许标题不以换行结尾
- 正文中 `1.总体目标` `2.具体目标` 被误认作一级标题 — `_split_sections` 只匹配 `一、`～`五、`，忽略 `1.` `2.`
- PDF 附录的写作模板（`一、研究目标` 空壳标题）覆盖真实内容 — `seen_sections` 机制跳过重复章节号

子章节字段定义在类变量 `MEANING_FIELDS` / `GOALS_FIELDS` / `METHODS_FIELDS` 中。

### 评分体系

| 维度 | 权重 | ≥85 分 | 60-84 分 | <60 分 |
|------|------|--------|----------|--------|
| 内容质量 | 30% | 同意开题 | 修改后开题 | 重新开题 |
| 结构完整性 | 20% |
| 参考文献 | 15% |
| 创新性 | 15% |
| 可行性 | 10% |
| 格式规范 | 10% |

### 前端设计规范

- **色彩**：深海军蓝(#0f172a)框架 + 暖金(#b8860b)强调 + 白底卡片(#fff)。不出现紫色
- **字体**：标题用 Noto Serif SC 衬线体，正文用系统无衬线
- **卡片**：统 10-16px 圆角，柔和阴影（`0 1px 3px rgba(0,0,0,0.04), 0 12px 40px rgba(0,0,0,0.06)`）
- **六维配色**：蓝/绿/金/紫/青/粉 各独立浅底色（定义在 `DIMS` 数组）
- **导师意见区**：仿纸暖底(#fefdfb) + 金色左边框
- 搜索关键词：`App.jsx`、`App.css`

### 关键技术点

- **LLM**：DeepSeek-V3.2 通过硅基流动 API（兼容 OpenAI SDK），temperature=0.1，max_tokens=4096
- **LLM 调用有 3 次重试**（在 `BaseAgent.call_llm()` 中，间隔递增）
- **Embedding**：BAAI/bge-large-zh-v1.5，同样走硅基流动
- **向量库**：Chroma PersistentClient，数据在 `proposal_review_agent/rag/chroma_db/`
- **前端代理**：Vite 开发服务器自动代理 `/api` 到 `localhost:8000`（配置在 `vite.config.js`）
- **后端**：FastAPI + uvicorn，任务存储在内存 dict（`_tasks_lock` 保护读写），使用 `ThreadPoolExecutor`（默认 3 并发）异步执行审核，TTL 24h 清理但不删除运行中任务
- **上传安全**：文件名消毒（去除危险字符和路径穿越），大小限制默认 50MB
- **任务轮询**：前端每 2 秒轮询 `/api/review/{id}/status`，完成后获取 `/api/review/{id}/result`
- **图编译缓存**：`_get_compiled_graph()` 模块级单例，避免每次审核重建 LangGraph 图
- **评分精度**：`calculate_total_score` 使用 `math.floor(total + 0.5)` 而非 `round()`，避免 Python 银行家舍入在 .5 边界上行为不一致
- **下载方式**：前端下载按钮用 `fetch` + `Blob` + `URL.createObjectURL` 触发下载，而非 `window.open`（可能被浏览器拦截为弹窗）
- **字体加载**：Noto Serif SC 通过 `index.html` 的 `<link media="print" onload="this.media='all'">` 异步加载，不阻塞首屏渲染。`App.css` 不再使用 `@import` 或 `*` 全局 reset（后者会破坏 Ant Design 组件间距）

## 代码约束与注意事项

### State 访问必须用 `.get()`

`ProposalReviewState` 是 `TypedDict(total=False)`，所有 key 都是可选的。**严禁**直接 `state["key"]` 访问，必须使用 `state.get("key")` 并处理 None。

### ProposalData 字段可能为 None

虽然 schema 默认为 `""`，但解析失败或部分提取时字段可能为 None。**所有涉及字段切片的地方必须用 `(field or "")[:N]`**，`len(field)` 也必须改为 `len(field or "")`。

### agent_results 必须过滤 None

传递给 RiskAssessmentAgent 和 SummaryAgent 的 `agent_results` dict 中，如果某个上游 Agent 未执行，对应值为 None。必须在传递前过滤：`{k: v for k, v in raw.items() if isinstance(v, dict)}`。

### 不要用 `[[]] * N` 创建列表

`[[]] * N` 所有子列表指向同一对象。用 `[[] for _ in range(N)]` 替代（见 `retriever.py` 的修复）。

### 前端轮询必须可清除

`App.jsx` 中使用 `pollingRef` 追踪所有活跃的 `setInterval`，`goBack` 和导航切换时必须清除，防止轮询泄漏和状态覆盖。
