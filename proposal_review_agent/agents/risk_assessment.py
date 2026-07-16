"""风险评估 Agent — 汇总各Agent结果，判定整体风险等级"""

import json
from .base import BaseAgent


class RiskAssessmentAgent(BaseAgent):
    name = "risk_assessment"
    description = "综合评估开题报告风险等级"

    SYSTEM_PROMPT = """你是一位学术风险管理专家，负责综合评估本科毕业论文开题报告的总体风险。

## 风险判定规则：

### 低风险（low）— 满足以下所有条件：
- 文献充实、调研充分
- 技术路线清晰、可行
- 各章节内容完整
- 进度安排合理
- 综合评分 ≥ 80

### 中风险（medium）— 存在以下任一情况：
- 部分章节内容不完整
- 文献数量或质量不足
- 技术路线有模糊之处
- 进度安排不够合理
- 综合评分 60-79

### 高风险（high）— 存在以下任一情况：
- 选题过大，难以在本科阶段完成
- 核心技术无法实现
- 技术路线严重模糊或缺失
- 文献严重不足
- 综合评分 < 60

## 输出 JSON 格式：
```json
{
  "overall_risk": "low",
  "risk_factors": ["研究现状分析较为充分", "技术路线清晰"],
  "mitigation_suggestions": ["建议增加实验方案的详细描述"],
  "conclusion": "综合判断：该课题总体风险可控，建议在导师指导下按计划推进。"
}
```"""

    def run(self, proposal_data, agent_results: dict = None, **kwargs) -> dict:
        """基于所有Agent的结果进行风险综合评估"""
        if not isinstance(agent_results, dict):
            agent_results = {}

        # 汇总各Agent分数
        scores_summary = {}
        total_issues = []
        for agent_name, result in agent_results.items():
            if isinstance(result, dict):
                scores_summary[agent_name] = result.get("score", "N/A")
                issues = result.get("issues", []) or result.get("concerns", []) or []
                total_issues.extend(issues)

        user_prompt = f"""请根据以下各审核维度的结果，综合评估开题报告的整体风险。

## 各维度评分：
{json.dumps(scores_summary, ensure_ascii=False, indent=2)}

## 各维度发现的问题：
{json.dumps(total_issues, ensure_ascii=False, indent=2)}

## 论文基本信息：
- 题目: {(proposal_data.title or '')}
- 参考文献: {proposal_data.reference_count}篇（外文{proposal_data.foreign_reference_count}篇）
- 进度安排: {'有' if proposal_data.schedule else '缺失'}

请输出风险综合评估的 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "overall_risk": result.get("overall_risk", "unknown"),
            "risk_factors": result.get("risk_factors", []),
            "mitigation_suggestions": result.get("mitigation_suggestions", []),
            "conclusion": result.get("conclusion", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
