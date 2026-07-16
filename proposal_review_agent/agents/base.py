"""Agent 基类 — 封装 LLM 调用和结构化输出"""

import json
import re
import time
from datetime import datetime
from openai import OpenAI
from ..config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from ..rag.retriever import Retriever

# LLM 调用重试配置
LLM_MAX_RETRIES = 3
LLM_RETRY_DELAY = 2.0  # 秒


class BaseAgent:
    """审核 Agent 基类"""

    name: str = "base"
    description: str = "基础审核Agent"

    def __init__(self, retriever: Retriever = None, context: str = ""):
        self._client = None
        if retriever is not None:
            self.retriever = retriever
        elif context:
            # 有预加载上下文时，用 dummy retriever 避免重复调用
            self.retriever = type('DummyRetriever', (), {'is_ready': False, 'retrieve_by_dimension': lambda d: ""})()
        else:
            self.retriever = Retriever()
        self._preloaded_context = context  # 预加载的 RAG 上下文

    @property
    def client(self):
        if self._client is None:
            self._client = OpenAI(
                api_key=LLM_API_KEY,
                base_url=LLM_BASE_URL,
            )
        return self._client

    @staticmethod
    def safe_str(val, default: str = "") -> str:
        """安全获取字符串值，防止 None 切片崩溃"""
        if val is None:
            return default
        if isinstance(val, str):
            return val
        return str(val)

    def retrieve_context(self, dimension: str) -> str:
        """获取该审核维度的 RAG 规范上下文"""
        if self._preloaded_context:
            return self._preloaded_context
        if self.retriever.is_ready:
            return self.retriever.retrieve_by_dimension(dimension)
        return ""

    def call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """调用 LLM（自动注入日期上下文 + 重试机制）"""
        date_context = (
            f"\n\n【重要时间上下文】当前日期是 {datetime.now().strftime('%Y年%m月%d日')}。"
            f"在判断文献时效性和年份时，请以当前日期为基准。"
            f"参考文献中2025、2026年的文献属于近期文献，是正常的。"
        )

        last_error = None
        for attempt in range(LLM_MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=LLM_MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt + date_context},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=LLM_TEMPERATURE,
                    max_tokens=LLM_MAX_TOKENS,
                )
                return response.choices[0].message.content
            except Exception as e:
                last_error = e
                if attempt < LLM_MAX_RETRIES - 1:
                    wait = LLM_RETRY_DELAY * (attempt + 1)
                    print(f"  [LLM] 调用失败 (尝试 {attempt+1}/{LLM_MAX_RETRIES}): {e}，{wait}s 后重试...")
                    time.sleep(wait)

        raise RuntimeError(f"LLM 调用失败（已重试 {LLM_MAX_RETRIES} 次）: {last_error}")

    def extract_json(self, text: str) -> dict:
        """从 LLM 回复中提取 JSON（容错处理）"""
        if not text:
            return {"raw_response": "", "parse_error": True}

        # 去掉首尾的 ```json ... ``` 标记（仅匹配首尾，不破坏内容）
        cleaned = text.strip()
        cleaned = re.sub(r'^```(?:json)?\s*\n?', '', cleaned)
        cleaned = re.sub(r'\n?```\s*$', '', cleaned)

        # 括号计数提取最外层 JSON
        start = cleaned.find('{')
        if start == -1:
            return {"raw_response": text, "parse_error": True}

        depth = 0
        end = start
        for i in range(start, len(cleaned)):
            if cleaned[i] == '{':
                depth += 1
            elif cleaned[i] == '}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break

        if end == start:
            end = len(cleaned)

        json_str = cleaned[start:end]
        if depth > 0:
            json_str += '}' * depth

        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        # 容错：修复字符串内未转义换行
        json_str = self._fix_unescaped_newlines(json_str)
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        return {"raw_response": text, "parse_error": True}

    def _fix_unescaped_newlines(self, json_str: str) -> str:
        """修复 JSON 字符串值内的未转义换行符"""
        result = []
        in_string = False
        escape_next = False
        for ch in json_str:
            if escape_next:
                result.append(ch)
                escape_next = False
                continue
            if ch == '\\':
                result.append(ch)
                escape_next = True
                continue
            if ch == '"':
                in_string = not in_string
                result.append(ch)
                continue
            if in_string and ch == '\n':
                result.append('\\n')
                continue
            result.append(ch)
        return ''.join(result)

    def run(self, proposal_data, **kwargs) -> dict:
        """执行审核 — 子类必须实现"""
        raise NotImplementedError
