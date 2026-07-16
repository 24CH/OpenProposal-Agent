"""系统配置"""

import os

# 加载 .env 文件（如存在），自动剥离引号
_env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
if os.path.exists(_env_path):
    with open(_env_path, 'r', encoding='utf-8') as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _key, _val = _line.split('=', 1)
                _key = _key.strip()
                _val = _val.strip()
                # 剥离两端引号（单引号或双引号）
                if len(_val) >= 2 and (_val[0] == _val[-1]) and _val[0] in ('"', "'"):
                    _val = _val[1:-1]
                os.environ.setdefault(_key, _val)

# 硅基流动 API 配置 (兼容 OpenAI SDK)
LLM_API_KEY = os.environ.get("SILICONFLOW_API_KEY", "")
LLM_BASE_URL = os.environ.get("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
LLM_MODEL = os.environ.get("SILICONFLOW_MODEL", "deepseek-ai/DeepSeek-V3.2")

# 嵌入模型配置 (硅基流动 BGE 中文嵌入模型)
EMBEDDING_API_KEY = os.environ.get("EMBEDDING_API_KEY", LLM_API_KEY)
EMBEDDING_BASE_URL = os.environ.get("EMBEDDING_BASE_URL", LLM_BASE_URL)
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-large-zh-v1.5")

# Chroma 向量数据库路径
CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rag", "chroma_db")

# RAG 检索配置
RAG_TOP_K = 5

# 评分权重 (设计文档定义)
SCORING_WEIGHTS = {
    "structure": 0.20,      # 结构完整性 20%
    "content": 0.30,        # 内容质量 30%
    "reference": 0.15,      # 参考文献规范 15%
    "innovation": 0.15,     # 创新性评估 15%
    "feasibility": 0.10,    # 可行性分析 10%
    "format": 0.10,         # 格式规范 10%
}

# 审核结论阈值
PASS_THRESHOLD = 85        # ≥85: 同意开题
REVISE_THRESHOLD = 60      # 60-84: 修改后开题, <60: 重新开题

# LLM 调用参数
LLM_TEMPERATURE = 0.1       # 低温度保证审核一致性
LLM_MAX_TOKENS = 4096       # 并行执行无需过长输出

# 文档文本截断长度（减少不必要的 LLM 输入 token）
CONTENT_TRUNCATION = {
    "format_check_text": 1000,       # 格式检查只需前 1000 字
    "content_research_status": 1500, # 内容质量 — 研究现状
    "content_research_significance": 1200,
    "content_research_goal": 1000,
    "content_research_content": 2000,
    "content_key_problems": 1000,
    "content_basic_methods": 1000,
    "content_technical_route": 1500,
    "content_feasibility": 1200,
    "content_schedule": 800,
    "structure_summary": 200,        # 结构检查 — 各章摘要
    "section_detail": 80,            # 结构检查 — 各章详情摘要
    "summary_research_status": 600,  # 导师意见 — 研究现状
    "summary_research_significance": 400,
    "summary_research_goal": 400,
    "summary_research_content": 800,
    "summary_key_problems": 400,
    "summary_technical_route": 600,
    "summary_feasibility": 400,
    "summary_schedule": 300,
}

# 任务存储 TTL（秒）：默认 24 小时后清理过期任务
TASK_TTL_SECONDS = 86400

# CrossRef 验证并发数
CROSSREF_MAX_WORKERS = 5

# 是否启用 SummaryAgent（按需关闭以加速）
ENABLE_SUMMARY_AGENT = True
