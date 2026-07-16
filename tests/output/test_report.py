import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from proposal_review_agent.document.schema import ProposalData
from proposal_review_agent.output.report import generate_json_output, generate_report


def make_agent_results():
    return {
        "summary": {
            "total_score": 82,
            "score_level": "良好",
            "review_conclusion": "修改后开题",
            "overall_risk": "medium",
            "advisor_opinion": "测试意见",
            "key_suggestions": [],
        },
        "reference_check": {
            "score": 78,
            "summary": "参考文献总体较规范。",
            "suggestions": ["补充人工复核未检索到的文献"],
            "authenticity_summary": {
                "verified": 1,
                "mismatch": 1,
                "not_found": 1,
                "checked": 3,
            },
            "authenticity_checks": [
                {
                    "ref_index": 1,
                    "status": "verified",
                    "detail": "CrossRef 检索到对应文献，年份一致。",
                    "doi": "10.1000/test1",
                },
                {
                    "ref_index": 2,
                    "status": "mismatch",
                    "detail": "检索到相近标题，但年份和作者信息不一致。",
                    "doi": "10.1000/test2",
                },
                {
                    "ref_index": 3,
                    "status": "not_found",
                    "detail": "未检索到可靠结果，存在真实性风险，建议人工复核。",
                    "doi": "",
                },
            ],
        },
    }


def test_generate_report_includes_reference_authenticity_sections():
    proposal = ProposalData(title="测试题目")

    report = generate_report(proposal, make_agent_results())

    assert "真实性核验汇总" in report
    assert "已验证：1条" in report
    assert "疑似不一致：1条" in report
    assert "未检索到：1条" in report
    assert "[1] 已验证：CrossRef 检索到对应文献，年份一致。" in report
    assert "[3] 未检索到：未检索到可靠结果，存在真实性风险，建议人工复核。" in report


def test_generate_json_output_exposes_reference_authenticity_fields():
    proposal = ProposalData(title="测试题目")

    result = generate_json_output(proposal, make_agent_results())

    assert result["reference_authenticity_summary"]["verified"] == 1
    assert result["reference_authenticity_summary"]["checked"] == 3
    assert result["reference_authenticity_checks"][1]["status"] == "mismatch"


def test_generate_report_skips_authenticity_section_when_absent():
    proposal = ProposalData(title="测试题目")
    agent_results = {
        "summary": {"total_score": 75},
        "reference_check": {
            "score": 75,
            "summary": "仅基础参考文献检查。",
            "suggestions": [],
        },
    }

    report = generate_report(proposal, agent_results)

    assert "真实性核验汇总" not in report
    assert "真实性核验明细" not in report
