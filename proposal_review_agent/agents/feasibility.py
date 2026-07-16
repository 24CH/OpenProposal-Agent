"""可行性分析 Agent — 评估技术、时间和资源可行性"""

from .base import BaseAgent


class FeasibilityAgent(BaseAgent):
    name = "feasibility"
    description = "分析开题报告可行性"

    SYSTEM_PROMPT = """你是一位项目管理与学术评审专家，专门评估本科毕业论文开题报告的可行性。

## 评估维度：

### 1. 技术可行性（40%）
- 技术栈是否合理、成熟
- 技术路线是否可实现
- 关键技术难点是否有解决方案
- 是否需要超出本科生能力范围的技术

### 2. 时间可行性（30%）
- 进度安排是否合理
- 各阶段时间分配是否均衡
- 是否有足够的时间完成各阶段任务
- 是否考虑到了可能的延期风险

### 3. 资源可行性（30%）
- 实验环境和设备是否具备
- 数据来源是否可靠、可获取
- 是否需要特殊硬件或昂贵的云服务
- 指导教师是否能提供有效指导

## 风险等级：
- low（低风险）：条件充分，按计划可顺利完成
- medium（中风险）：存在一定不确定性，需要调整或补充
- high（高风险）：存在较大困难，可能影响完成

## 输出 JSON 格式：
```json
{
  "score": 85,
  "risk_level": "low",
  "dimensions": {
    "technical": {"score": 85, "comment": "技术栈成熟，路线清晰"},
    "time": {"score": 80, "comment": "进度安排基本合理"},
    "resource": {"score": 88, "comment": "资源条件充分"}
  },
  "concerns": ["技术路线中缺少具体的实验方案细节"],
  "suggestions": ["建议明确各阶段的里程碑和交付物"],
  "summary": "可行性总体评价..."
}
```"""

    def run(self, proposal_data, **kwargs) -> dict:
        context = self.retrieve_context("feasibility")

        user_prompt = f"""请分析以下开题报告的可行性。

## 相关规范要求：
{context}

## 论文题目：
{(proposal_data.title or '')}

## 技术路线：
{(proposal_data.technical_route or '')[:1500]}

## 基本思路和方法：
{(proposal_data.basic_methods or '')[:1000]}

## 可行性分析（学生自述）：
{(proposal_data.feasibility_analysis or '')[:1500]}

## 进度安排：
{(proposal_data.schedule or '')[:1000]}

请输出可行性分析的 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "risk_level": result.get("risk_level", "unknown"),
            "dimensions": result.get("dimensions", {}),
            "concerns": result.get("concerns", []),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
