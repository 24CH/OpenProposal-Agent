import json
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

from proposal_review_agent.agents.reference_check import (
    ReferenceCheckAgent,
    _crossref_request,
    build_reference_candidate_pool,
    classify_reference_authenticity,
)
from proposal_review_agent.document.schema import ProposalData, Reference


def test_classify_reference_as_verified_when_title_and_year_match():
    ref = Reference(
        raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
        index=1,
        ref_type="J",
        authors="Smith J",
        title="Graph neural retrieval",
        year="2024",
        is_foreign=True,
    )
    crossref = {
        "title": "Graph neural retrieval",
        "year": "2024",
        "doi": "10.1000/test",
        "authors": ["Smith"],
        "container": "Nature",
    }

    result = classify_reference_authenticity(ref, crossref)

    assert result["status"] == "verified"
    assert "标题和年份一致" in result["detail"]


def test_classify_reference_as_mismatch_when_year_conflicts():
    ref = Reference(
        raw_text="[2] Smith J. Graph neural retrieval[J]. Nature, 2022.",
        index=2,
        ref_type="J",
        authors="Smith J",
        title="Graph neural retrieval",
        year="2022",
        is_foreign=True,
    )
    crossref = {
        "title": "Graph neural retrieval",
        "year": "2024",
        "doi": "10.1000/test",
        "authors": ["Smith"],
        "container": "Nature",
    }

    result = classify_reference_authenticity(ref, crossref)

    assert result["status"] == "mismatch"
    assert "年份" in result["detail"]


def test_classify_reference_as_not_found_without_crossref_hit():
    ref = Reference(
        raw_text="[3] 某中文学位论文[D]. 2023.",
        index=3,
        ref_type="D",
        authors="张三",
        title="图数据库检索研究",
        year="2023",
        is_foreign=False,
    )

    result = classify_reference_authenticity(ref, None)

    assert result["status"] == "not_found"
    assert "人工复核" in result["detail"]


def test_reference_agent_returns_authenticity_fields(monkeypatch):
    refs = [
        Reference(
            raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
            index=1,
            ref_type="J",
            authors="Smith J",
            title="Graph neural retrieval",
            year="2024",
            is_foreign=True,
        ),
        Reference(
            raw_text="[2] Zhang S. 图数据库检索研究[D]. 2023.",
            index=2,
            ref_type="D",
            authors="张三",
            title="图数据库检索研究",
            year="2023",
            is_foreign=False,
        ),
    ]
    proposal = ProposalData(title="测试题目", references=refs)

    def fake_verify(references, max_workers):
        return [
            {
                "index": 1,
                "raw": references[0].raw_text,
                "crossref": {
                    "title": "Graph neural retrieval",
                    "year": "2024",
                    "doi": "10.1000/test",
                    "authors": ["Smith"],
                    "container": "Nature",
                },
            }
        ]

    def fake_call_llm(self, system_prompt, user_prompt):
        return '{"score": 88, "rule_checks": [], "format_issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr("proposal_review_agent.agents.reference_check.verify_references_concurrent", fake_verify)
    monkeypatch.setattr(ReferenceCheckAgent, "call_llm", fake_call_llm)

    agent = ReferenceCheckAgent()
    result = agent.run(proposal)

    assert result["score"] == 88
    assert result["authenticity_summary"]["verified"] == 1
    assert result["authenticity_summary"]["not_found"] == 1
    assert result["authenticity_checks"][0]["status"] == "verified"
    assert result["authenticity_checks"][1]["status"] == "not_found"


def test_reference_agent_prompt_includes_authenticity_summary(monkeypatch):
    refs = [
        Reference(
            raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
            index=1,
            ref_type="J",
            authors="Smith J",
            title="Graph neural retrieval",
            year="2024",
            is_foreign=True,
        )
    ]
    proposal = ProposalData(title="测试题目", references=refs)
    captured = {}

    def fake_verify(references, max_workers):
        return [
            {
                "index": 1,
                "raw": references[0].raw_text,
                "crossref": {
                    "title": "Graph neural retrieval",
                    "year": "2024",
                    "doi": "10.1000/test",
                    "authors": ["Smith"],
                    "container": "Nature",
                },
            }
        ]

    def fake_call_llm(self, system_prompt, user_prompt):
        captured["user_prompt"] = user_prompt
        return '{"score": 90, "rule_checks": [], "format_issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr("proposal_review_agent.agents.reference_check.verify_references_concurrent", fake_verify)
    monkeypatch.setattr(ReferenceCheckAgent, "call_llm", fake_call_llm)

    agent = ReferenceCheckAgent()
    agent.run(proposal)

    user_prompt = captured["user_prompt"]
    assert "真实性核验结果" in user_prompt
    assert "已验证真实存在" in user_prompt or "verified" in user_prompt
    assert "存在真实性风险" in user_prompt


def test_crossref_request_selects_best_candidate_from_top_three(monkeypatch):
    payload = {
        "message": {
            "items": [
                {
                    "title": ["Graph retrieval overview"],
                    "DOI": "10.1000/first",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Journal A"],
                    "author": [{"family": "Brown"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "10.1000/second",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Nature"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph neural retrieval for search"],
                    "DOI": "10.1000/third",
                    "created": {"date-parts": [[2023]]},
                    "container-title": ["Journal C"],
                    "author": [{"family": "Taylor"}],
                    "type": "journal-article",
                },
            ]
        }
    }

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    result = _crossref_request("Graph neural retrieval", "Smith J", "2024")

    assert result["title"] == "Graph neural retrieval"
    assert result["doi"] == "10.1000/second"
    assert result["container"] == "Nature"



def test_crossref_request_selects_third_candidate_when_it_is_best_match(monkeypatch):
    payload = {
        "message": {
            "items": [
                {
                    "title": ["Graph retrieval overview"],
                    "DOI": "10.1000/first",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Journal A"],
                    "author": [{"family": "Brown"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph retrieval for indexing"],
                    "DOI": "10.1000/second",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Journal B"],
                    "author": [{"family": "Taylor"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "10.1000/third",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Nature"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                },
            ]
        }
    }

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    result = _crossref_request("Graph neural retrieval", "Smith J", "2024")

    assert result["title"] == "Graph neural retrieval"
    assert result["doi"] == "10.1000/third"



def test_crossref_request_uses_year_and_author_to_break_title_ties(monkeypatch):
    payload = {
        "message": {
            "items": [
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "10.1000/first",
                    "created": {"date-parts": [[2022]]},
                    "container-title": ["Journal A"],
                    "author": [{"family": "Brown"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "10.1000/second",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Nature"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                },
            ]
        }
    }

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    result = _crossref_request("Graph neural retrieval", "Smith J", "2024")

    assert result["doi"] == "10.1000/second"
    assert result["year"] == "2024"



def test_crossref_request_does_not_choose_unrelated_doi_only_candidate(monkeypatch):
    payload = {
        "message": {
            "items": [
                {
                    "title": ["Completely unrelated paper"],
                    "DOI": "10.1000/first",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Journal A"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                },
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "",
                    "created": {"date-parts": [[2024]]},
                    "container-title": ["Nature"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                },
            ]
        }
    }

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    result = _crossref_request("Graph neural retrieval", "Smith J", "2024")

    assert result["title"] == "Graph neural retrieval"
    assert result["doi"] == ""



def test_crossref_request_returns_none_when_items_empty(monkeypatch):
    payload = {"message": {"items": []}}

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    assert _crossref_request("Graph neural retrieval", "Smith J", "2024") is None



def test_crossref_request_preserves_existing_result_shape(monkeypatch):
    payload = {
        "message": {
            "items": [
                {
                    "title": ["Graph neural retrieval"],
                    "DOI": "10.1000/test",
                    "created": {"date-parts": [[2024]]},
                    "publisher": "Nature Publishing Group",
                    "container-title": ["Nature"],
                    "author": [{"family": "Smith"}],
                    "type": "journal-article",
                }
            ]
        }
    }

    class DummyResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr(
        "proposal_review_agent.agents.reference_check.urllib.request.urlopen",
        lambda req, timeout=10: DummyResponse(),
    )

    result = _crossref_request("Graph neural retrieval", "Smith J", "2024")

    assert set(result.keys()) == {"found", "title", "doi", "year", "publisher", "container", "authors", "type", "url"}
    assert result["url"] == "https://doi.org/10.1000/test"


def test_build_reference_candidate_pool_merges_crossref_and_web_candidates():
    crossref_candidates = [
        {
            "source_type": "crossref",
            "title": "Graph neural retrieval",
            "url": "https://doi.org/10.1000/test",
            "snippet": "Nature 2024",
            "authors": ["Smith"],
            "year": "2024",
            "doi": "10.1000/test",
        }
    ]
    web_candidates = [
        {
            "source_type": "web",
            "title": "Graph neural retrieval - official page",
            "url": "https://publisher.example/paper",
            "snippet": "Official article page",
            "authors": ["Smith"],
            "year": "2024",
            "doi": "",
        }
    ]

    pool = build_reference_candidate_pool(crossref_candidates, web_candidates)

    assert [item["source_type"] for item in pool] == ["crossref", "web"]


def test_reference_agent_prompt_includes_web_candidates_for_ai_judgment(monkeypatch):
    refs = [
        Reference(
            raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
            index=1,
            ref_type="J",
            authors="Smith J",
            title="Graph neural retrieval",
            year="2024",
            is_foreign=True,
        )
    ]
    proposal = ProposalData(title="测试题目", references=refs)
    captured = {}

    def fake_verify(references, max_workers):
        return [
            {
                "index": 1,
                "raw": references[0].raw_text,
                "crossref": {
                    "title": "Graph neural retrieval",
                    "year": "2024",
                    "doi": "10.1000/test",
                    "authors": ["Smith"],
                    "container": "Nature",
                    "url": "https://doi.org/10.1000/test",
                },
            }
        ]

    def fake_web_search(ref):
        return [
            {
                "source_type": "web",
                "title": "Graph neural retrieval - official page",
                "url": "https://publisher.example/paper",
                "snippet": "Official article page",
                "authors": ["Smith"],
                "year": "2024",
                "doi": "",
            }
        ]

    def fake_call_llm(self, system_prompt, user_prompt):
        captured["user_prompt"] = user_prompt
        return '{"score": 90, "rule_checks": [], "format_issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr("proposal_review_agent.agents.reference_check.verify_references_concurrent", fake_verify)
    monkeypatch.setattr("proposal_review_agent.agents.reference_check.search_reference_candidates_on_web", fake_web_search, raising=False)
    monkeypatch.setattr(ReferenceCheckAgent, "call_llm", fake_call_llm)

    agent = ReferenceCheckAgent()
    agent.run(proposal)

    user_prompt = captured["user_prompt"]
    assert "联网检索候选" in user_prompt
    assert "网页候选" in user_prompt
    assert "official page" in user_prompt


def test_reference_agent_falls_back_to_crossref_when_web_search_fails(monkeypatch):
    refs = [
        Reference(
            raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
            index=1,
            ref_type="J",
            authors="Smith J",
            title="Graph neural retrieval",
            year="2024",
            is_foreign=True,
        )
    ]
    proposal = ProposalData(title="测试题目", references=refs)

    def fake_verify(references, max_workers):
        return [
            {
                "index": 1,
                "raw": references[0].raw_text,
                "crossref": {
                    "title": "Graph neural retrieval",
                    "year": "2024",
                    "doi": "10.1000/test",
                    "authors": ["Smith"],
                    "container": "Nature",
                    "url": "https://doi.org/10.1000/test",
                },
            }
        ]

    def fake_web_search(ref):
        raise RuntimeError("web search unavailable")

    def fake_call_llm(self, system_prompt, user_prompt):
        return '{"score": 88, "rule_checks": [], "format_issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr("proposal_review_agent.agents.reference_check.verify_references_concurrent", fake_verify)
    monkeypatch.setattr("proposal_review_agent.agents.reference_check.search_reference_candidates_on_web", fake_web_search, raising=False)
    monkeypatch.setattr(ReferenceCheckAgent, "call_llm", fake_call_llm)

    agent = ReferenceCheckAgent()
    result = agent.run(proposal)

    assert result["authenticity_summary"]["verified"] == 1
    assert result["authenticity_summary"]["checked"] == 1


def test_reference_agent_keeps_authenticity_contract_with_web_candidates(monkeypatch):
    refs = [
        Reference(
            raw_text="[1] Smith J. Graph neural retrieval[J]. Nature, 2024.",
            index=1,
            ref_type="J",
            authors="Smith J",
            title="Graph neural retrieval",
            year="2024",
            is_foreign=True,
        )
    ]
    proposal = ProposalData(title="测试题目", references=refs)

    def fake_verify(references, max_workers):
        return [
            {
                "index": 1,
                "raw": references[0].raw_text,
                "crossref": {
                    "title": "Graph neural retrieval",
                    "year": "2024",
                    "doi": "10.1000/test",
                    "authors": ["Smith"],
                    "container": "Nature",
                    "url": "https://doi.org/10.1000/test",
                },
            }
        ]

    def fake_web_search(ref):
        return [
            {
                "source_type": "web",
                "title": "Graph neural retrieval - official page",
                "url": "https://publisher.example/paper",
                "snippet": "Official article page",
                "authors": ["Smith"],
                "year": "2024",
                "doi": "",
            }
        ]

    def fake_call_llm(self, system_prompt, user_prompt):
        return '{"score": 91, "rule_checks": [], "format_issues": [], "suggestions": [], "summary": "ok"}'

    monkeypatch.setattr("proposal_review_agent.agents.reference_check.verify_references_concurrent", fake_verify)
    monkeypatch.setattr("proposal_review_agent.agents.reference_check.search_reference_candidates_on_web", fake_web_search, raising=False)
    monkeypatch.setattr(ReferenceCheckAgent, "call_llm", fake_call_llm)

    agent = ReferenceCheckAgent()
    result = agent.run(proposal)

    assert result["authenticity_checks"][0]["status"] == "verified"
    assert result["authenticity_summary"]["verified"] == 1
    assert result["authenticity_summary"]["checked"] == 1
