"""综合评审 Agent — 汇总所有Agent结果，生成导师评审意见"""

from .base import BaseAgent
from ..scoring.calculator import calculate_total_score, get_review_conclusion


class SummaryAgent(BaseAgent):
    name = "summary"
    description = "综合评审并生成导师意见"

    SYSTEM_PROMPT = """你是一位经验丰富的高校毕业论文指导教师，需要根据多个维度的审核结果，综合撰写开题报告评审意见。

## 评审意见要求：
1. 总体评价（肯定优点）
2. 存在的问题（逐一指出）
3. 修改建议（具体、可操作）
4. 审核结论（同意开题 / 修改后开题 / 重新开题）

## 写作风格：
- 专业、严谨、客观
- 既指出不足，也肯定优点
- 建议具体，学生能够据此修改
- 语气建设性，不打击学生积极性

## 输出 JSON 格式：
```json
{
  "advisor_opinion": "导师评审意见全文...",
  "key_suggestions": ["建议1", "建议2", "建议3"],
  "summary": "一句话总结评审结果"
}
```"""

    def run(self, proposal_data, agent_results: dict = None, **kwargs) -> dict:
        """基于所有Agent结果生成导师评审意见"""

        # 构建各维度结果摘要
        results_summary = ""
        scores_summary = {}

        if isinstance(agent_results, dict):
            dim_map = {
                "structure_check": "结构完整性",
                "content_quality": "内容质量",
                "format_check": "格式规范",
                "reference_check": "参考文献",
                "innovation": "创新性",
                "feasibility": "可行性",
            }
            for key, label in dim_map.items():
                r = agent_results.get(key)
                if isinstance(r, dict):
                    score = r.get("score", "N/A")
                    scores_summary[label] = score
                    # 收集团队发现的问题
                    issues = r.get("issues") or r.get("weaknesses") or r.get("concerns") or []
                    results_summary += f"\n### {label}（{score}分）\n"
                    if issues:
                        for issue in issues[:5]:
                            results_summary += f"- ⚠️ {issue}\n"
                    else:
                        # 即使没有问题，也记录摘要信息
                        summary_text = r.get("summary", "")
                        if summary_text:
                            results_summary += f"- {summary_text[:200]}\n"

            # 计算总分
            total = calculate_total_score(agent_results)
            conclusion = get_review_conclusion(total)
        else:
            total = 0
            conclusion = "未评定"

        user_prompt = f"""请根据以下开题报告内容和各维度审核结果，以导师身份撰写评审意见。

## 论文基本信息：
- 题目: {(proposal_data.title or '')}
- 学生: {(proposal_data.student_name or '')}
- 专业: {(proposal_data.major or '')}
- 参考文献: {proposal_data.reference_count}篇（外文{proposal_data.foreign_reference_count}篇）

## 综合评分: {total}/100 | 预判结论: {conclusion}

## 各维度审核发现：
{results_summary if results_summary else '（无各维度结果，请基于开题报告内容直接评价）'}

## 开题报告全文摘要：
研究现状: {(proposal_data.research_status or '')[:800]}
研究意义: {(proposal_data.research_significance or '')[:500]}
研究目标: {(proposal_data.research_goal or '')[:500]}
研究内容: {(proposal_data.research_content or '')[:1000]}
关键问题: {(proposal_data.key_problems or '')[:500]}
技术路线: {(proposal_data.technical_route or '')[:800]}
可行性分析: {(proposal_data.feasibility_analysis or '')[:500]}
进度安排: {(proposal_data.schedule or '')[:300] or '（缺失）'}

请以导师口吻撰写评审意见（包括总体评价、存在问题、修改建议三部分），并给出3-5条关键建议。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "advisor_opinion": result.get("advisor_opinion", ""),
            "key_suggestions": result.get("key_suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
