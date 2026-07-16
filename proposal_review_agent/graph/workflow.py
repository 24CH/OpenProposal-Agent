"""LangGraph 工作流编排 — 两阶段并行：6 Agent → Risk+Summary → Finalize

优化要点：
- 阶段1: 6 Agent 通过 ThreadPoolExecutor 真正并行执行
- Batch RAG 检索：一次性 embedding 查询所有维度，减少 API 调用
- SummaryAgent 可开关：按需生成导师意见
- 错误传播：解析失败时通过条件边直接跳转到 END，避免下游崩溃
"""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from langgraph.graph import StateGraph, END
from .state import ProposalReviewState
from ..document.parser import DocumentParser
from ..agents.structure_check import StructureCheckAgent
from ..agents.content_quality import ContentQualityAgent
from ..agents.format_check import FormatCheckAgent
from ..agents.reference_check import ReferenceCheckAgent
from ..agents.innovation import InnovationAgent
from ..agents.feasibility import FeasibilityAgent
from ..agents.risk_assessment import RiskAssessmentAgent
from ..agents.summary import SummaryAgent
from ..rag.retriever import get_shared_retriever
from ..output.report import generate_report, generate_json_output
from ..config import ENABLE_SUMMARY_AGENT


ALL_DIMENSIONS = ["structure", "content", "format", "reference", "innovation", "feasibility"]

# Agent 配置：(class, dim_key, label, info_fn)
_AGENT_SPECS = [
    (StructureCheckAgent, "structure", "结构", None),
    (ContentQualityAgent, "content", "内容", None),
    (FormatCheckAgent, "format", "格式", None),
    (ReferenceCheckAgent, "reference", "文献", None),
    (InnovationAgent, "innovation", "创新", lambda r: f" | {r.get('innovation_level', '')}"),
    (FeasibilityAgent, "feasibility", "可行", lambda r: f" | {r.get('risk_level', '')}"),
]

# 模块级缓存
_compiled_graph = None


def _guard_proposal_data(state: ProposalReviewState, caller: str = "") -> dict | None:
    """安全获取 proposal_data"""
    data = state.get("proposal_data")
    if data is None:
        print(f"  [{caller}] 跳过: proposal_data 不可用")
    return data


def _safe_agent_results(state: ProposalReviewState) -> dict:
    """过滤掉 None 值"""
    raw = {
        "structure_check": state.get("structure_result"),
        "content_quality": state.get("content_result"),
        "format_check": state.get("format_result"),
        "reference_check": state.get("reference_result"),
        "innovation": state.get("innovation_result"),
        "feasibility": state.get("feasibility_result"),
    }
    return {k: v for k, v in raw.items() if isinstance(v, dict)}


def create_review_workflow() -> StateGraph:
    retriever = get_shared_retriever()
    risk_agent = RiskAssessmentAgent(retriever=retriever)
    summary_agent = SummaryAgent(retriever=retriever)

    def parse_document(state: ProposalReviewState) -> dict:
        parser = DocumentParser()
        try:
            data = parser.parse(state["file_path"])
            title_preview = (data.title or "")[:40]
            print(f"  [文档解析] {title_preview} | 文献{data.reference_count}篇")
            return {"proposal_data": data}
        except Exception as e:
            print(f"  [文档解析] 失败: {e}")
            return {"error": str(e)}

    def batch_retrieve(state: ProposalReviewState) -> dict:
        proposal_data = state.get("proposal_data")
        if not proposal_data:
            return {"rag_context": {dim: "" for dim in ALL_DIMENSIONS}}
        results = retriever.retrieve_batch(ALL_DIMENSIONS)
        print(f"  [RAG 检索] {len(results)} 个维度，一次 embedding 查询完成")
        return {"rag_context": results}

    # ===== 阶段1: 6 Agent 真正并行 (ThreadPoolExecutor) =====
    def _run_one_agent(agent_class, proposal_data, context, dim_key, label, info_fn):
        """单个 Agent 的执行函数（在线程池中运行）"""
        agent = agent_class(retriever=None, context=context)
        r = agent.run(proposal_data)
        msg = f"  [{label}] {r.get('score', 0)}分"
        if info_fn:
            msg += info_fn(r)
        print(msg)
        return dim_key, r

    def run_all_agents(state: ProposalReviewState) -> dict:
        proposal_data = _guard_proposal_data(state, "阶段1")
        if proposal_data is None:
            empty = {"score": 0, "error": "proposal_data 不可用"}
            return {
                "structure_result": empty,
                "content_result": empty,
                "format_result": empty,
                "reference_result": empty,
                "innovation_result": empty,
                "feasibility_result": empty,
            }

        rag = state.get("rag_context", {})
        start = time.time()
        results = {}

        with ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                executor.submit(
                    _run_one_agent, cls, proposal_data,
                    rag.get(dim, ""), dim, label, info_fn
                ): f"{dim}_result"
                for cls, dim, label, info_fn in _AGENT_SPECS
            }
            for future in as_completed(futures):
                dim_key, r = future.result()
                results[f"{dim_key}_result"] = r

        elapsed = time.time() - start
        scores = ', '.join(f"{dim}={results[f'{dim}_result'].get('score','?')}"
                          for _, dim, _, _ in _AGENT_SPECS)
        print(f"  [阶段1] 6 Agent 并行完成 ({elapsed:.0f}s) — {scores}")
        return results

    # ===== 阶段2: Risk + Summary =====
    def run_risk_with_context(state: ProposalReviewState) -> dict:
        proposal_data = _guard_proposal_data(state, "风险")
        if proposal_data is None:
            return {"risk_result": {"overall_risk": "unknown"}}
        agent_results = _safe_agent_results(state)
        r = risk_agent.run(proposal_data, agent_results=agent_results)
        print(f"  [风险] {r.get('overall_risk', '?')}")
        return {"risk_result": r}

    def run_summary_with_context(state: ProposalReviewState) -> dict:
        proposal_data = _guard_proposal_data(state, "导师意见")
        if proposal_data is None:
            return {"summary_result": {}}
        agent_results = _safe_agent_results(state)
        r = summary_agent.run(proposal_data, agent_results=agent_results)
        print(f"  [导师意见] 已生成")
        return {"summary_result": r}

    # ===== 阶段3: Finalize =====
    def finalize(state: ProposalReviewState) -> dict:
        proposal_data = _guard_proposal_data(state, "最终汇总")
        if proposal_data is None:
            return {"final_report": "", "final_json": {"error": "proposal_data 不可用"}}

        all_results = {
            "structure_check": state.get("structure_result"),
            "content_quality": state.get("content_result"),
            "format_check": state.get("format_result"),
            "reference_check": state.get("reference_result"),
            "innovation": state.get("innovation_result"),
            "feasibility": state.get("feasibility_result"),
            "risk_assessment": state.get("risk_result"),
        }
        summary_result = state.get("summary_result", {}) or {}

        from ..scoring.calculator import calculate_total_score, get_review_conclusion, get_score_level
        total = calculate_total_score(all_results)
        conclusion = get_review_conclusion(total)
        level = get_score_level(total)

        risk = all_results.get("risk_assessment", {}) or {}
        all_results["summary"] = {
            "total_score": total,
            "review_conclusion": conclusion,
            "score_level": level,
            "overall_risk": risk.get("overall_risk", "unknown"),
            "advisor_opinion": summary_result.get("advisor_opinion", ""),
            "key_suggestions": summary_result.get("key_suggestions", []),
        }

        final_report = generate_report(proposal_data, all_results)
        final_json = generate_json_output(proposal_data, all_results)

        print(f"\n  总分: {total} | {level} | {conclusion} | 风险: {risk.get('overall_risk', '?')}")
        return {"final_report": final_report, "final_json": final_json}

    def check_parse_error(state: ProposalReviewState) -> str:
        if state.get("error"):
            print(f"  [工作流] 解析失败，跳过审核: {state['error']}")
            return "finalize"
        return "retrieve"

    # ===== 构建 Graph =====
    workflow = StateGraph(ProposalReviewState)

    workflow.add_node("parse", parse_document)
    workflow.add_node("retrieve", batch_retrieve)
    workflow.add_node("agents", run_all_agents)   # 6 Agent 合并为一个节点
    workflow.add_node("risk", run_risk_with_context)
    if ENABLE_SUMMARY_AGENT:
        workflow.add_node("summary", run_summary_with_context)
    workflow.add_node("finalize", finalize)

    workflow.set_entry_point("parse")

    workflow.add_conditional_edges("parse", check_parse_error, {
        "retrieve": "retrieve",
        "finalize": "finalize",
    })

    workflow.add_edge("retrieve", "agents")
    workflow.add_edge("agents", "risk")
    if ENABLE_SUMMARY_AGENT:
        workflow.add_edge("agents", "summary")

    workflow.add_edge("risk", "finalize")
    if ENABLE_SUMMARY_AGENT:
        workflow.add_edge("summary", "finalize")
    workflow.add_edge("finalize", END)

    return workflow.compile()


def _get_compiled_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = create_review_workflow()
    return _compiled_graph


def run_review(file_path: str) -> dict:
    print("=" * 50)
    print(" OpenProposal-Agent 智能审核")
    print("=" * 50)

    app = _get_compiled_graph()
    initial_state: ProposalReviewState = {"file_path": file_path}

    print()
    final_state = app.invoke(initial_state)

    if final_state.get("error"):
        print(f"\n 审核失败: {final_state['error']}")
        return {"error": final_state["error"]}

    print("\n审核完成!")
    return {
        "report": final_state.get("final_report", ""),
        "json_output": final_state.get("final_json", {}),
    }
