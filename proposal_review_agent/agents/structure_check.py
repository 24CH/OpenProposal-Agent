"""结构完整性检查 Agent — 按开题报告大纲逐项检查"""

import json
from .base import BaseAgent


class StructureCheckAgent(BaseAgent):
    name = "structure_check"
    description = "检查开题报告结构完整性"

    SYSTEM_PROMPT = """你是一位严格的本科毕业论文开题报告审核专家。请按《本科毕业论文（设计）开题报告总体要求》逐项检查结构。

## 强制检查规则

### 开题报告必要组成部分（每项必查）

1. **论文题目** — 应以简短、明确的词语恰当概括核心内容，中文不超过24字
2. **研究现状** — 国内外现状分析，充分分析历史、现状和发展趋势
3. **研究意义** — 理论意义和现实意义、应用价值和可能达到的水平
4. **研究目标** — 简单明了地指出论文所要研究解决的具体问题
5. **研究内容** — 初步提出整个论文的写作大纲或内容结构
6. **关键问题** — 拟解决的关键科学/技术问题
7. **基本思路和方法** — 拟采用的基本理论、研究方法及其适用性
8. **技术路线** — 完整的技术路线和实验方案
9. **可行性分析** — 技术、时间、资源可行性
10. **进度安排** — 比较详细的研究计划和进度安排
11. **参考文献** — 10篇以上，外文2篇以上，且包含专著和期刊

### 子项检查

- 研究现状是否包含国内外两个方面
- 研究意义是否区分了理论意义和应用价值
- 研究目标是否具体、可衡量（非笼统描述）
- 技术路线是否有具体技术栈和实现步骤
- 进度安排是否有具体时间节点（不能仅有标题无内容）

## 输出 JSON 格式：
```json
{
  "score": 90,
  "rule_checks": [
    {"rule_id": "S1", "rule": "论文题目", "pass": true, "detail": "题目明确，18字，符合规范"},
    {"rule_id": "S10", "rule": "进度安排", "pass": false, "detail": "仅有标题，无实质内容"}
  ],
  "missing_sections": [],
  "incomplete_sections": ["进度安排"],
  "suggestions": ["进度安排章节必须补充详细的阶段计划和时间表"],
  "summary": "结构完整性总体评价..."
}
```
注意：rule_checks 中必须使用 "pass" 字段（布尔值）表示通过/不通过，使用 "rule" 字段存放章节名称。"""

    def run(self, proposal_data, **kwargs) -> dict:
        sections = proposal_data.sections
        context = self.retrieve_context("structure")

        # 构建每个章节的状态信息
        section_details = []
        for name, present in sections.items():
            detail = ""
            if name == "论文题目":
                detail = f"标题: {(proposal_data.title or '')[:60]}, 字数: {proposal_data.title_length}"
            elif name == "研究现状":
                detail = f"字数: {len(proposal_data.research_status or '')}字, 开头: {(proposal_data.research_status or '')[:80]}"
            elif name == "研究意义":
                detail = f"字数: {len(proposal_data.research_significance or '')}字"
            elif name == "研究目标":
                detail = f"字数: {len(proposal_data.research_goal or '')}字"
            elif name == "研究内容":
                detail = f"字数: {len(proposal_data.research_content or '')}字"
            elif name == "关键问题":
                detail = f"字数: {len(proposal_data.key_problems or '')}字"
            elif name == "基本思路和方法":
                detail = f"字数: {len(proposal_data.basic_methods or '')}字"
            elif name == "技术路线":
                detail = f"字数: {len(proposal_data.technical_route or '')}字"
            elif name == "可行性分析":
                detail = f"字数: {len(proposal_data.feasibility_analysis or '')}字"
            elif name == "进度安排":
                detail = f"字数: {len(proposal_data.schedule or '')}字, 内容: {(proposal_data.schedule or '')[:80]}"
            elif name == "参考文献":
                detail = f"共{len(proposal_data.references or [])}篇，外文{proposal_data.foreign_reference_count}篇"
            section_details.append(f"{'✓' if present else '✗'} {name}: {detail}")

        user_prompt = f"""请严格按《本科毕业论文（设计）开题报告总体要求》检查以下开题报告的结构完整性。

## RAG 检索到的规范条文：
{context}

## 各章节状态：
{chr(10).join(section_details)}

## 各章节内容摘要（前200字）：
- 研究现状: {(proposal_data.research_status or '')[:200]}
- 研究意义: {(proposal_data.research_significance or '')[:200]}
- 研究目标: {(proposal_data.research_goal or '')[:200]}
- 研究内容: {(proposal_data.research_content or '')[:200]}
- 关键问题: {(proposal_data.key_problems or '')[:200]}
- 基本思路: {(proposal_data.basic_methods or '')[:200]}
- 技术路线: {(proposal_data.technical_route or '')[:200]}
- 可行性: {(proposal_data.feasibility_analysis or '')[:200]}
- 进度安排: {(proposal_data.schedule or '')[:200] or '（空！）'}
- 参考文献: {proposal_data.reference_count}篇(外文{proposal_data.foreign_reference_count}篇)

请逐项检查上述11个必要部分，输出包含 rule_checks 的完整 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "rule_checks": result.get("rule_checks", []),
            "missing_sections": result.get("missing_sections", []),
            "incomplete_sections": result.get("incomplete_sections", []),
            "details": result.get("details", {}),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
