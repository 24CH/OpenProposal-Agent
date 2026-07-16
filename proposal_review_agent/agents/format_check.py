"""格式规范检查 Agent — 检查开题报告格式是否符合学校撰写规范"""

import json
import re
from .base import BaseAgent


class FormatCheckAgent(BaseAgent):
    name = "format_check"
    description = "检查开题报告基础格式规范"

    SYSTEM_PROMPT = """你是一位开题报告格式审核专家。请结合开题报告写作场景，检查可从文本中判断的基础格式与学术表述规范。

## 当前保留的检查规则（仅检查这些规则）

### 1. 题目规范
- 【规则1.1】中文题目不超过24个字
- 【规则1.2】题目避免使用不常见的缩略词、缩写字
- 【规则1.3】题目恰当概括论文核心内容

### 2. 名词术语与缩写规范
- 【规则2.1】特定含义的名词术语或新名词首次出现时，应在括号内注明其全称。如：LLM（Large Language Model）
- 【规则2.2】外国人名一般采用英文原名，参考文献中按姓前名后的原则缩写
- 【规则2.3】科技术语尽量采用规范词或国家标准中规定的名称

### 3. 数字规范
- 【规则3.1】年份一律使用4位数字表示
- 【规则3.2】无特别约定情况下，一般均采用阿拉伯数字
- 【规则3.3】小于1的数，需在小数点之前加0（相关系数、比率、概率值除外，如 r=.26, p<.05）

### 4. 纯文本难以检测的项目
- 行距、字体、页边距等版式项目如无法从纯文本判断，可标记为“无法检测”，但不得扣分，也不得作为主要问题。

## 输出 JSON 格式：
```json
{
  "score": 85,
  "rule_checks": [
    {"rule_id": "1.1", "rule": "中文题目不超过24字", "pass": true, "detail": "当前18字"},
    {"rule_id": "2.1", "rule": "首次出现的英文缩写标注全称", "pass": false, "detail": "LLM/RAG/CUI/API/SQL等均未标注全称"}
  ],
  "issues": ["首次出现的LLM/RAG/CUI/API/SQL未标注全称"],
  "suggestions": ["在首次出现LLM时标注为'大型语言模型（Large Language Model, LLM）'"],
  "summary": "格式总体评价..."
}
```

评分说明：
- 仅对当前保留规则评分
- 无法检测的项目标记为“无法检测”，不扣分
- 题目、术语缩写、数字写法相关问题可作为主要格式问题指出
- 不得因标题编号样式、标题前空格、段首缩进对开题报告扣分"""

    def run(self, proposal_data, **kwargs) -> dict:
        context = self.retrieve_context("format")

        # 格式检查：安全获取原始文本
        raw = proposal_data.raw_text or ""
        text_sample = raw[:1000]

        # 检测缩写
        abbreviations = re.findall(r'\b[A-Z]{2,}(?:\s*/\s*[A-Z]{2,})*\b', text_sample)
        abbr_list = list(set(abbreviations))[:20]

        user_prompt = f"""请根据当前保留规则检查以下开题报告的基础格式规范。

## RAG 检索到的规范条文：
{context}

## 开题报告基本信息：
- 论文题目: {(proposal_data.title or '')}
- 中文题目字数: {proposal_data.title_length}字
- 检测到的英文缩写: {', '.join(abbr_list) if abbr_list else '无'}

## 开题报告摘要（前1000字）：
{text_sample}

请仅检查当前列出的保留规则，输出包含 rule_checks 的完整 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "rule_checks": result.get("rule_checks", []),
            "checks": result.get("checks", {}),
            "issues": result.get("issues", []),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
