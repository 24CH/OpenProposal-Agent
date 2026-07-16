"""内容质量检查 Agent — 按开题报告总体要求逐项审核"""

import json
from .base import BaseAgent


class ContentQualityAgent(BaseAgent):
    name = "content_quality"
    description = "检查开题报告内容质量"

    SYSTEM_PROMPT = """你是一位经验丰富的本科毕业论文指导教师。请严格按《本科毕业论文（设计）开题报告总体要求》逐项审核开题报告的内容质量。

## 强制检查规则

### 一、研究现状（30分）
- 【规则1.1】充分分析本研究领域的历史、现状和发展趋势
- 【规则1.2】着重说明该选题在国内外的研究动态
- 【规则1.3】阐述本人对开展此课题研究工作的设想
- 【规则1.4】国内研究现状分析是否充分
- 【规则1.5】国外研究现状分析是否充分
- 【规则1.6】是否分析了现有研究的不足和问题

### 二、研究意义（20分）
- 【规则2.1】明确阐述选题的理论意义
- 【规则2.2】明确阐述选题的现实意义和应用价值
- 【规则2.3】说明可能达到的学术水平
- 【规则2.4】研究意义是否具体，而非泛泛而谈

### 三、研究目标与内容（30分）
- 【规则3.1】简单明了地指出论文所要研究解决的具体问题
- 【规则3.2】研究目标是否明确、具体、可衡量
- 【规则3.3】研究内容是否充实、逻辑清晰
- 【规则3.4】是否简单阐述了解决上述问题在学术上的推进或作用
- 【规则3.5】是否初步提出整个论文的写作大纲或内容结构
- 【规则3.6】是否简介了论文所研究问题的基本概念和背景
- 【规则3.7】拟解决的关键问题是否精准定位

### 四、研究思路与方法（20分）
- 【规则4.1】是否说明了研究范围、学术渊源
- 【规则4.2】是否明确了拟采用的基本理论、研究方法
- 【规则4.3】是否论述了研究方法对本论题的适用情况
- 【规则4.4】是否对已有成果存在的不足和研究空间做出分析判断
- 【规则4.5】技术路线是否完整、合理、具有实现路径
- 【规则4.6】实验方案是否具体可行
- 【规则4.7】是否明确阐述了本研究的主要观点
- 【规则4.8】是否说明可能涉及的相关领域问题
- 【规则4.9】是否对可能达到的学术目标做出预测

### 五、进度安排（加分项，额外10分）
- 【规则5.1】是否制订了比较详细的研究计划和进度安排
- 【规则5.2】是否说明了如何准备毕业论文的写作
- 【规则5.3】时间安排是否合理

## 输出 JSON 格式：
```json
{
  "score": 82,
  "rule_checks": [
    {"rule_id": "1.1", "rule": "分析研究领域的历史/现状/趋势", "pass": true, "detail": "..."},
    {"rule_id": "1.2", "rule": "说明国内外研究动态", "pass": false, "detail": "国外研究动态不够深入"}
  ],
  "dimensions": {
    "research_status": {"score": 78, "comment": "..."},
    "significance": {"score": 85, "comment": "..."},
    "goals_and_content": {"score": 80, "comment": "..."},
    "technical_approach": {"score": 82, "comment": "..."}
  },
  "strengths": [],
  "weaknesses": [],
  "suggestions": [],
  "summary": "内容质量总体评价..."
}
```"""

    def run(self, proposal_data, **kwargs) -> dict:
        context = self.retrieve_context("content")

        user_prompt = f"""请严格按《本科毕业论文（设计）开题报告总体要求》逐条审核以下开题报告的内容质量。

## RAG 检索到的规范条文：
{context}

## 开题报告内容：

### 论文题目：
{(proposal_data.title or '')}

### 一、研究现状及其意义：
研究现状: {(proposal_data.research_status or '')[:2000]}
研究意义: {(proposal_data.research_significance or '')[:1500]}

### 二、研究目标、研究内容和拟解决的关键问题：
研究目标: {(proposal_data.research_goal or '')[:1000]}
研究内容: {(proposal_data.research_content or '')[:2500]}
关键问题: {(proposal_data.key_problems or '')[:1000]}

### 三、研究的基本思路和方法、技术路线、实验方案及可行性分析：
基本思路和方法: {(proposal_data.basic_methods or '')[:1000]}
技术路线: {(proposal_data.technical_route or '')[:2000]}
可行性分析: {(proposal_data.feasibility_analysis or '')[:1500]}

### 四、进度安排：
{(proposal_data.schedule or '')[:1000] or '（缺失！）'}

请逐条检查上述所有规则（1.1到5.3），输出包含 rule_checks 的完整 JSON 结果。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "rule_checks": result.get("rule_checks", []),
            "dimensions": result.get("dimensions", {}),
            "strengths": result.get("strengths", []),
            "weaknesses": result.get("weaknesses", []),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "raw_response": response if result.get("parse_error") else "",
        }
