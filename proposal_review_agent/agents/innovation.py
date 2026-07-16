"""创新性评估 Agent — 评估课题的创新性、学术价值和应用前景"""

from .base import BaseAgent


class InnovationAgent(BaseAgent):
    name = "innovation"
    description = "评估开题报告创新性"

    SYSTEM_PROMPT = """你是一位学术创新评审专家，专门评估本科毕业论文选题的创新性和学术价值。

## 评估维度：

### 1. 创新性（35%）
- 选题是否有新意
- 研究方法是否有创新
- 技术路线是否有特色
- 是否与现有研究有明确区别

### 2. 学术价值（25%）
- 对学科发展的理论贡献
- 是否填补研究空白
- 是否有学术探索意义

### 3. 技术先进性（20%）
- 所用技术是否前沿
- 技术方案是否领先
- 是否有技术难点突破

### 4. 实际应用价值（20%）
- 研究成果的应用前景
- 对行业的实际意义
- 是否解决实际问题

## 创新等级：
- 高（85-100分）：选题新颖，方法有突破，应用前景广阔
- 较高（70-84分）：有一定新意，方法有改进
- 一般（60-69分）：在前人基础上有所推进
- 较低（<60分）：缺乏新意，重复性工作

## 输出 JSON 格式：
```json
{
  "score": 75,
  "innovation_level": "较高",
  "dimensions": {
    "novelty": {"score": 70, "comment": "..."},
    "academic_value": {"score": 75, "comment": "..."},
    "technical_advancement": {"score": 80, "comment": "..."},
    "practical_value": {"score": 78, "comment": "..."}
  },
  "highlights": ["将RAG技术应用于图查询领域有创新性"],
  "limitations": ["Text-to-Cypher研究已有较多探索"],
  "suggestions": ["建议进一步突出与现有方法的差异化"],
  "summary": "创新性总体评价..."
}
```"""

    def run(self, proposal_data, **kwargs) -> dict:
        context = self.retrieve_context("innovation")

        user_prompt = f"""请评估以下开题报告的创新性。

## 相关规范要求：
{context}

## 论文题目：
{(proposal_data.title or '')}

## 研究现状：
{(proposal_data.research_status or '')[:1500]}

## 研究目标：
{(proposal_data.research_goal or '')[:800]}

## 研究内容：
{(proposal_data.research_content or '')[:1500]}

## 关键问题：
{(proposal_data.key_problems or '')[:800]}

## 技术路线：
{(proposal_data.technical_route or '')[:1000]}

请输出创新性评估的 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "innovation_level": result.get("innovation_level", "未评估"),
            "dimensions": result.get("dimensions", {}),
            "highlights": result.get("highlights", []),
            "limitations": result.get("limitations", []),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
