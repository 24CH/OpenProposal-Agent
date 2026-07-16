import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.modules.setdefault("openai", types.SimpleNamespace(OpenAI=object))

retriever_module = types.ModuleType("proposal_review_agent.rag.retriever")


class DummyRetriever:
    def __init__(self, *args, **kwargs):
        self.is_ready = False

    def retrieve_by_dimension(self, dimension):
        return ""


retriever_module.Retriever = DummyRetriever
sys.modules.setdefault("proposal_review_agent.rag.retriever", retriever_module)

from proposal_review_agent.agents.format_check import FormatCheckAgent


class DummyProposal:
    title = "基于知识图谱的开题报告审核系统"
    title_length = 16
    raw_text = "1. 研究目标\n本研究拟构建一个开题报告智能审核系统。LLM用于生成审核意见。"


def test_format_prompt_excludes_thesis_heading_and_indent_rules(monkeypatch):
    captured = {}

    def fake_call_llm(self, system_prompt, user_prompt):
        captured["system_prompt"] = system_prompt
        captured["user_prompt"] = user_prompt
        return '{"score": 90, "rule_checks": [], "issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr(FormatCheckAgent, "call_llm", fake_call_llm)

    agent = FormatCheckAgent(context="stub context")
    result = agent.run(DummyProposal())

    assert result["score"] == 90
    system_prompt = captured["system_prompt"]
    user_prompt = captured["user_prompt"]

    assert '一级标题使用"一、"格式' not in system_prompt
    assert '二级标题使用"（一）"格式' not in system_prompt
    assert '三级标题使用"1."格式' not in system_prompt
    assert '每段第一行空两格' not in system_prompt
    assert '请逐条检查上述所有规则（1.1到6.4）' not in user_prompt

    assert '题目规范' in system_prompt
    assert '名词术语与缩写规范' in system_prompt
    assert '数字规范' in system_prompt


def test_format_agent_returns_expected_result_shape(monkeypatch):
    def fake_call_llm(self, system_prompt, user_prompt):
        return '{"score": 82, "rule_checks": [{"rule_id": "1.1", "rule": "中文题目不超过24字", "pass": true, "detail": "当前16字"}], "issues": ["术语未解释"], "suggestions": ["补充术语全称"], "summary": "格式基本规范"}'

    monkeypatch.setattr(FormatCheckAgent, "call_llm", fake_call_llm)

    agent = FormatCheckAgent(context="stub context")
    result = agent.run(DummyProposal())

    assert result["agent"] == "format_check"
    assert result["score"] == 82
    assert result["rule_checks"][0]["rule_id"] == "1.1"
    assert result["issues"] == ["术语未解释"]
    assert result["suggestions"] == ["补充术语全称"]
    assert result["summary"] == "格式基本规范"
