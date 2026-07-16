"""审核报告生成器 — 生成 Markdown 和 JSON 格式的审核报告"""

from datetime import datetime
from ..document.schema import ProposalData
from ..scoring.calculator import get_score_level, get_review_conclusion


def _normalize_authenticity_checks(checks) -> list[dict]:
    """归一化参考文献真实性核验明细字段。"""
    normalized = []
    for item in checks or []:
        if not isinstance(item, dict):
            continue
        normalized.append({
            "ref_index": item.get("ref_index", item.get("index", "?")),
            "status": item.get("status", "unknown"),
            "detail": item.get("detail", ""),
            "doi": item.get("doi", ""),
        })
    return normalized


def generate_report(proposal_data: ProposalData, agent_results: dict) -> str:
    """生成 Markdown 格式的审核报告"""
    summary = agent_results.get("summary", {})
    total_score = summary.get("total_score", 0)
    score_level = get_score_level(total_score)
    review_conclusion = get_review_conclusion(total_score)
    risk = agent_results.get("risk_assessment", {})

    lines = []
    lines.append("# 本科毕业论文开题报告审核报告\n")
    lines.append(f"**生成时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append("---\n")

    # 基本信息（转义 Markdown 表格中的管道符）
    def _escape_md(val):
        return (val or '未识别').replace('|', '\\|')
    lines.append("## 一、基本信息\n")
    lines.append(f"| 项目 | 内容 |")
    lines.append(f"|------|------|")
    lines.append(f"| 论文题目 | {_escape_md(proposal_data.title)} |")
    lines.append(f"| 学生姓名 | {_escape_md(proposal_data.student_name)} |")
    lines.append(f"| 学号 | {_escape_md(proposal_data.student_id)} |")
    lines.append(f"| 专业 | {_escape_md(proposal_data.major)} |")
    lines.append(f"| 指导教师 | {_escape_md(proposal_data.advisor)} |")
    lines.append(f"| 参考文献 | {proposal_data.reference_count}篇（外文{proposal_data.foreign_reference_count}篇） |\n")

    # 综合评分
    lines.append("## 二、综合评分\n")
    lines.append(f"| 指标 | 评分 |")
    lines.append(f"|------|------|")

    score_map = {
        "structure_check": ("结构完整性", 0.20),
        "content_quality": ("内容质量", 0.30),
        "reference_check": ("参考文献规范", 0.15),
        "innovation": ("创新性评估", 0.15),
        "feasibility": ("可行性分析", 0.10),
        "format_check": ("格式规范", 0.10),
    }

    for agent_key, (label, weight) in score_map.items():
        result = agent_results.get(agent_key, {})
        score = result.get("score", "N/A") if isinstance(result, dict) else "N/A"
        lines.append(f"| {label} ({int(weight*100)}%) | {score} |")

    # 从 summary 取总分/等级/结论/风险
    summary_data = agent_results.get("summary", {}) or {}
    total_score = summary_data.get("total_score", total_score)
    score_level = summary_data.get("score_level", score_level)
    review_conclusion = summary_data.get("review_conclusion", review_conclusion)
    overall_risk = summary_data.get("overall_risk", risk.get('overall_risk', 'N/A') if isinstance(risk, dict) else 'N/A')

    lines.append(f"\n| **综合总分** | **{total_score}** |")
    lines.append(f"| **评分等级** | **{score_level}** |")
    lines.append(f"| **审核结论** | **{review_conclusion}** |")
    lines.append(f"| **风险等级** | **{overall_risk}** |\n")

    # 各维度详细结果
    lines.append("## 三、各维度审核详情\n")

    for agent_key, (label, _) in score_map.items():
        result = agent_results.get(agent_key, {})
        if not isinstance(result, dict):
            continue

        idx = list(score_map.keys()).index(agent_key) + 1
        lines.append(f"### 3.{idx} {label} — 评分: {result.get('score', 'N/A')}\n")

        # 摘要
        summary_text = result.get("summary", "")
        if summary_text:
            lines.append(f"{summary_text}\n")

        # 问题和建议
        issues = result.get("issues", []) or result.get("weaknesses", []) or []
        if issues:
            lines.append("**存在的问题：**")
            for issue in issues:
                lines.append(f"- ⚠️ {issue}")
            lines.append("")

        suggestions = result.get("suggestions", []) or []
        if suggestions:
            lines.append("**修改建议：**")
            for s in suggestions:
                lines.append(f"- 💡 {s}")
            lines.append("")

        if agent_key == "reference_check":
            authenticity_summary = result.get("authenticity_summary", {}) or {}
            authenticity_checks = _normalize_authenticity_checks(result.get("authenticity_checks", []) or [])
            if authenticity_summary and authenticity_checks:
                status_labels = {
                    "verified": "已验证",
                    "mismatch": "疑似不一致",
                    "not_found": "未检索到",
                }
                lines.append("**真实性核验汇总：**")
                lines.append(f"- 已验证：{authenticity_summary.get('verified', 0)}条")
                lines.append(f"- 疑似不一致：{authenticity_summary.get('mismatch', 0)}条")
                lines.append(f"- 未检索到：{authenticity_summary.get('not_found', 0)}条")
                lines.append(f"- 已核验总数：{authenticity_summary.get('checked', 0)}条")
                lines.append("")
                lines.append("**真实性核验明细：**")
                for item in authenticity_checks:
                    label = status_labels.get(item.get("status"), item.get("status", "未知状态"))
                    detail = item.get("detail", "")
                    lines.append(f"- [{item.get('ref_index', '?')}] {label}：{detail}")
                lines.append("")

    # 风险评估
    lines.append("## 四、风险评估\n")
    if isinstance(risk, dict):
        lines.append(f"**风险等级:** {risk.get('overall_risk', 'N/A')}\n")
        risk_factors = risk.get("risk_factors", [])
        if risk_factors:
            lines.append("**风险因素：**")
            for f in risk_factors:
                lines.append(f"- {f}")
            lines.append("")
        mitigation = risk.get("mitigation_suggestions", [])
        if mitigation:
            lines.append("**风险缓解建议：**")
            for m in mitigation:
                lines.append(f"- {m}")
            lines.append("")

    # 导师评审意见
    lines.append("## 五、导师评审意见\n")
    advisor_opinion = summary.get("advisor_opinion", "")
    lines.append(advisor_opinion or "（评审意见生成中...）")
    lines.append("")

    # 关键修改建议
    key_suggestions = summary.get("key_suggestions", [])
    if key_suggestions:
        lines.append("## 六、关键修改建议汇总\n")
        for i, s in enumerate(key_suggestions, 1):
            lines.append(f"{i}. {s}")
        lines.append("")

    lines.append("---\n")
    lines.append("*本报告由 OpenProposal-Agent 智能审核系统自动生成，仅供参考。请指导教师结合实际情况做出最终判断。*")

    return "\n".join(lines)


def generate_json_output(proposal_data: ProposalData, agent_results: dict) -> dict:
    """生成 JSON 格式的结构化输出"""
    summary = agent_results.get("summary", {})
    risk = agent_results.get("risk_assessment", {})
    reference_check = agent_results.get("reference_check", {}) if isinstance(agent_results.get("reference_check"), dict) else {}
    authenticity_summary = reference_check.get("authenticity_summary", {}) or {}
    authenticity_checks = _normalize_authenticity_checks(reference_check.get("authenticity_checks", []) or [])

    return {
        "meta": {
            "generated_at": datetime.now().isoformat(),
            "system": "OpenProposal-Agent",
            "version": "1.0",
        },
        "proposal_info": {
            "title": proposal_data.title,
            "student_name": proposal_data.student_name,
            "student_id": proposal_data.student_id,
            "major": proposal_data.major,
            "department": proposal_data.department,
            "advisor": proposal_data.advisor,
            "reference_count": proposal_data.reference_count,
            "foreign_reference_count": proposal_data.foreign_reference_count,
        },
        "total_score": summary.get("total_score", 0),
        "score_level": get_score_level(summary.get("total_score", 0)),
        "review_conclusion": get_review_conclusion(summary.get("total_score", 0)),
        "overall_risk": risk.get("overall_risk", "unknown") if isinstance(risk, dict) else "unknown",
        "dimension_scores": {
            "structure": agent_results.get("structure_check", {}).get("score", 0) if isinstance(agent_results.get("structure_check"), dict) else 0,
            "content": agent_results.get("content_quality", {}).get("score", 0) if isinstance(agent_results.get("content_quality"), dict) else 0,
            "format": agent_results.get("format_check", {}).get("score", 0) if isinstance(agent_results.get("format_check"), dict) else 0,
            "reference": agent_results.get("reference_check", {}).get("score", 0) if isinstance(agent_results.get("reference_check"), dict) else 0,
            "innovation": agent_results.get("innovation", {}).get("score", 0) if isinstance(agent_results.get("innovation"), dict) else 0,
            "feasibility": agent_results.get("feasibility", {}).get("score", 0) if isinstance(agent_results.get("feasibility"), dict) else 0,
        },
        "reference_authenticity_summary": authenticity_summary,
        "reference_authenticity_checks": authenticity_checks,
        "key_suggestions": summary.get("key_suggestions", []),
        "advisor_opinion": summary.get("advisor_opinion", ""),
        "agent_details": {
            k: v for k, v in agent_results.items()
            if isinstance(v, dict)
        },
    }
