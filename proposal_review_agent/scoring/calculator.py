"""加权评分计算器"""

import math
from ..config import SCORING_WEIGHTS, PASS_THRESHOLD, REVISE_THRESHOLD


def calculate_total_score(agent_results: dict) -> int:
    """根据各 Agent 结果计算加权总分

    权重配置:
    - structure (结构完整性): 20%
    - content (内容质量): 30%
    - reference (参考文献): 15%
    - innovation (创新性): 15%
    - feasibility (可行性): 10%
    - format (格式规范): 10%
    """
    # Agent结果到权重key的映射
    agent_to_weight = {
        "structure_check": "structure",
        "content_quality": "content",
        "reference_check": "reference",
        "innovation": "innovation",
        "feasibility": "feasibility",
        "format_check": "format",
    }

    total_score = 0.0
    weight_used = 0.0

    for agent_name, weight_key in agent_to_weight.items():
        result = agent_results.get(agent_name, {})
        if isinstance(result, dict) and "score" in result:
            score = result["score"]
            weight = SCORING_WEIGHTS.get(weight_key, 0)
            if weight == 0:
                continue  # 跳过未配置权重的维度
            total_score += score * weight
            weight_used += weight

    # 如果有缺项，按比例调整以保持100分制
    if weight_used > 0 and weight_used < 1.0:
        total_score = total_score / weight_used

    # 标准四舍五入（避免 Python round() 的银行家舍入）
    return math.floor(total_score + 0.5)


def get_review_conclusion(total_score: int) -> str:
    """根据总分判定审核结论"""
    if total_score >= PASS_THRESHOLD:
        return "同意开题"
    elif total_score >= REVISE_THRESHOLD:
        return "修改后开题"
    else:
        return "重新开题"


def get_score_level(total_score: int) -> str:
    """获取评分等级"""
    if total_score >= 90:
        return "优秀"
    elif total_score >= 80:
        return "良好"
    elif total_score >= 70:
        return "中等"
    elif total_score >= 60:
        return "及格"
    else:
        return "不及格"
