"""LangGraph State 定义"""

from typing import TypedDict, Optional
from ..document.schema import ProposalData


class ProposalReviewState(TypedDict, total=False):
    """开题报告审核工作流状态"""
    # 输入
    file_path: str
    proposal_data: Optional[ProposalData]

    # 各 Agent 结果
    structure_result: Optional[dict]
    content_result: Optional[dict]
    format_result: Optional[dict]
    reference_result: Optional[dict]
    innovation_result: Optional[dict]
    feasibility_result: Optional[dict]
    risk_result: Optional[dict]
    summary_result: Optional[dict]

    # 最终输出
    final_report: Optional[str]
    final_json: Optional[dict]

    # 错误信息
    error: Optional[str]
