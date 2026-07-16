"""参考文献检查 Agent — 按国家标准格式逐条检查 + CrossRef 在线验证（并发）"""

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher

from .base import BaseAgent
from ..config import CROSSREF_MAX_WORKERS


def build_reference_candidate_pool(crossref_candidates: list[dict] | None, web_candidates: list[dict] | None) -> list[dict]:
    """合并 CrossRef 与网页候选，保持来源顺序。"""
    pool = []
    for item in crossref_candidates or []:
        pool.append(item)
    for item in web_candidates or []:
        pool.append(item)
    return pool



def _safe_crossref_year(date_obj) -> int | None:
    """安全提取 CrossRef 年份。"""
    if not isinstance(date_obj, dict):
        return None
    parts = date_obj.get("date-parts")
    if isinstance(parts, list) and len(parts) > 0 and isinstance(parts[0], list) and len(parts[0]) > 0:
        return parts[0][0]
    return None



def _extract_crossref_candidate(item: dict) -> dict:
    """提取并标准化单个 CrossRef 候选结果。"""
    pub_year = _safe_crossref_year(item.get("published-print", {}))
    created_year = _safe_crossref_year(item.get("created", {}))
    year = str(pub_year or created_year or "")

    return {
        "found": True,
        "title": item.get("title", [""])[0] if item.get("title") else "",
        "doi": item.get("DOI", ""),
        "year": year,
        "publisher": item.get("publisher", ""),
        "container": item.get("container-title", [""])[0] if item.get("container-title") else "",
        "authors": [a.get("family", "") for a in item.get("author", [])[:5]],
        "type": item.get("type", ""),
        "url": f"https://doi.org/{item.get('DOI', '')}" if item.get("DOI") else "",
    }



def _score_crossref_candidate(ref_title: str, ref_authors: str, ref_year: str, candidate: dict) -> tuple[float, int, int, int]:
    """标题优先评分，年份和作者用于纠偏，DOI 仅作末位 tie-breaker。"""
    similarity = round(_title_similarity(ref_title, candidate.get("title", "")), 6)
    candidate_year = str(candidate.get("year", "") or "")
    year_matches = int(bool((ref_year or "") and candidate_year and str(ref_year) == candidate_year))
    author_matches = int(_author_matches(ref_authors, candidate.get("authors", [])))
    has_doi = int(bool(candidate.get("doi")))
    return (similarity, year_matches, author_matches, has_doi)




def _crossref_request(title: str, authors: str = "", year: str = "") -> dict | None:
    """单次 CrossRef API 请求（内部函数，供并发调用）"""
    try:
        query = title[:200]
        url = f"https://api.crossref.org/works?rows=3&query={urllib.parse.quote(query)}"
        req = urllib.request.Request(url, headers={"User-Agent": "OpenProposal-Agent/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        items = data.get("message", {}).get("items", [])
        if not items:
            return None

        candidates = [_extract_crossref_candidate(item) for item in items[:3]]
        best = max(
            candidates,
            key=lambda candidate: _score_crossref_candidate(title, authors, year, candidate),
        )
        return best
    except Exception:
        return None



def verify_reference_crossref(title: str, authors: str = "", year: str = "") -> dict | None:
    """通过 CrossRef API 验证文献是否存在（单线程兼容接口）"""
    return _crossref_request(title, authors, year)


def verify_references_concurrent(refs: list, max_workers: int = CROSSREF_MAX_WORKERS) -> list:
    """并发验证多条参考文献，返回验证结果列表"""
    verified_refs = []
    pending = []
    for idx, r in enumerate(refs):
        if r.is_foreign or r.ref_type == 'J':
            pending.append((idx, r))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_crossref_request, r.title or r.raw_text[:100], r.authors, r.year): (idx, r)
            for idx, r in pending
        }
        for future in as_completed(futures):
            orig_idx, ref = futures[future]
            v = future.result()
            if v:
                verified_refs.append({
                    "index": ref.index,
                    "raw": ref.raw_text[:120],
                    "crossref": v,
                })
                print(f"    [CrossRef] [{ref.index}] 找到: {v.get('title','')[:50]} ({v.get('year','')})")

    # 保持原始顺序
    verified_refs.sort(key=lambda x: x["index"])
    return verified_refs


def _normalize_text(text: str) -> str:
    """归一化文本，便于标题和作者比对"""
    cleaned = re.sub(r"[^\w\s一-鿿]", " ", (text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_author_tokens(authors: str) -> set[str]:
    """提取作者中的有效 token，用于宽松匹配作者信息"""
    normalized = _normalize_text(authors)
    if not normalized:
        return set()

    raw_tokens = re.split(r"[\s,;，；]+", normalized)
    tokens = set()
    for token in raw_tokens:
        token = token.strip()
        if not token:
            continue
        if re.fullmatch(r"[a-z]", token):
            continue
        if len(token) == 1 and not re.search(r"[一-鿿]", token):
            continue
        tokens.add(token)
    return tokens


def _title_similarity(ref_title: str, candidate_title: str) -> float:
    """计算标题相似度"""
    ref_norm = _normalize_text(ref_title)
    candidate_norm = _normalize_text(candidate_title)
    if not ref_norm or not candidate_norm:
        return 0.0
    return SequenceMatcher(None, ref_norm, candidate_norm).ratio()


def _author_matches(ref_authors: str, candidate_authors: list[str]) -> bool:
    """判断作者信息是否存在可接受匹配"""
    ref_tokens = _extract_author_tokens(ref_authors)
    if not ref_tokens:
        return False

    candidate_tokens = set()
    for author in candidate_authors or []:
        candidate_tokens.update(_extract_author_tokens(author))

    if not candidate_tokens:
        return False

    return bool(ref_tokens & candidate_tokens)


def classify_reference_authenticity(ref, crossref: dict | None) -> dict:
    """根据 CrossRef 结果对参考文献真实性进行保守分级"""
    base = {
        "ref_index": ref.index,
        "raw": ref.raw_text[:120],
        "status": "not_found",
        "detail": "未检索到可靠结果，存在真实性风险，建议人工复核。",
        "doi": "",
    }
    if not crossref:
        return base

    candidate_title = crossref.get("title", "")
    candidate_year = str(crossref.get("year", "") or "")
    candidate_doi = crossref.get("doi", "")
    similarity = _title_similarity(ref.title or ref.raw_text, candidate_title)
    year_matches = bool((ref.year or "") and candidate_year and str(ref.year) == candidate_year)
    author_matches = _author_matches(ref.authors, crossref.get("authors", []))

    result = {
        **base,
        "doi": candidate_doi,
    }

    if similarity >= 0.88 and year_matches and (author_matches or bool(candidate_doi) or not ref.authors):
        detail = "CrossRef 检索到对应文献，标题和年份一致。"
        result.update({
            "status": "verified",
            "detail": detail,
        })
        return result

    if similarity >= 0.88 and author_matches and not (ref.year or "") and candidate_doi:
        result.update({
            "status": "verified",
            "detail": "CrossRef 检索到对应文献，标题匹配且作者信息一致。",
        })
        return result

    if similarity >= 0.75:
        mismatches = []
        if (ref.year or "") and candidate_year and not year_matches:
            mismatches.append("年份")
        if _extract_author_tokens(ref.authors) and crossref.get("authors") and not author_matches:
            mismatches.append("作者")
        mismatch_text = "、".join(mismatches) if mismatches else "关键信息"
        result.update({
            "status": "mismatch",
            "detail": f"检索到相近标题，但{mismatch_text}信息不一致。",
        })
        return result

    return result


class ReferenceCheckAgent(BaseAgent):
    name = "reference_check"
    description = "检查参考文献数量、外文比例和格式规范"

    SYSTEM_PROMPT = """你是一位学术文献审核专家，严格按《本科毕业论文（设计）撰写基本规范》检查参考文献。

## 强制检查规则

### 1. 数量与外文要求
- 【规则1.1】参考文献总数 ≥ 10篇
- 【规则1.2】外文文献 ≥ 2篇
- 【规则1.3】参考文献应包含专著和期刊，类型丰富

### 2. 通用格式要求
- 【规则2.1】参考文献序号左顶格，用数字加方括号表示，如"[1]"
- 【规则2.2】每一条参考文献著录均以"."结束
- 【规则2.3】目录按引用顺序排列

### 3. 具体文献类型格式（GB/T 7714）

期刊论文 [J]：
【规则3.1】格式：[序号] 作者.文章题目[J].期刊名,出版年份，卷号(期数):起止页码.
【规则3.2】作者之间用逗号分隔
【规则3.3】必须包含卷号和期号

图书专著 [M]：
【规则4.1】格式：[序号] 作者.书名[M].版次.出版地：出版单位，出版年份:起止页码.
【规则4.2】必须包含出版地和出版单位

学位论文 [D]：
【规则5.1】格式：[序号] 作者.论文题目[D].保存地：保存单位，年份.
【规则5.2】必须包含保存地和保存单位

会议论文集 [C]：
【规则6.1】格式：[序号] 作者.文章题目[A].主编.论文集名[C],出版地：出版单位，出版年份:起止页码.

报告 [R]：
【规则7.1】格式：[序号] 报告者.报告题目[R].报告地：报告会主办单位，报告年份.

专利 [P]：
【规则8.1】格式：[序号] 专利所有者.专利名称：专利国别，专利号[P].发布日期.

标准 [S]：
【规则9.1】格式：[序号] 标准代号.标准名称[S].出版地：出版单位，出版年份.

报纸 [N]：
【规则10.1】格式：[序号] 作者.文章题目[N].报纸名，出版日期（版次）.

电子文献：
【规则11.1】格式：[序号] 作者.文献题目[电子文献及载体类型标识].电子文献的可获取地址，发表或更新日期/引用日期.
【规则11.2】常用标识：[DB/OL]联机网上数据库、[M/CD]光盘图书、[J/OL]网上期刊、[EB/OL]电子公告

### 4. 外国人名规范
- 【规则12.1】参考文献中的英文人名按姓前名后的原则缩写
- 【规则12.2】不可将外国人姓名中的名部分漏写，如 Mary Ann Thomson 缩写为 Thomson M A

### 5. 时效性与相关性
- 【规则13.1】近5年发表的文献占比应合理
- 【规则13.2】文献应与论文选题直接相关

## 输出 JSON 格式：
```json
{
  "score": 80,
  "rule_checks": [
    {"rule_id": "1.1", "rule": "参考文献总数≥10篇", "pass": true, "detail": "当前10篇"},
    {"rule_id": "1.2", "rule": "外文文献≥2篇", "pass": true, "detail": "当前3篇外文"},
    {"rule_id": "3.1", "rule": "期刊[J]格式正确", "pass": false, "detail": "[9]缺少卷号和期号"}
  ],
  "format_issues": [
    {"ref_index": 9, "issue": "arXiv预印本未按电子文献格式著录，缺少[J/OL]或[EB/OL]标识"}
  ],
  "suggestions": ["统一所有参考文献的著录格式，严格按GB/T 7714执行"],
  "summary": "参考文献总体评价..."
}
```"""

    def run(self, proposal_data, **kwargs) -> dict:
        context = self.retrieve_context("reference")

        ref_list = "\n".join([
            f"[{r.index}] (类型:{r.ref_type or '未知'}, 外文:{'是' if r.is_foreign else '否'}) {r.raw_text}"
            for r in proposal_data.references
        ]) if proposal_data.references else "（未找到参考文献）"

        # CrossRef 在线验证（外文文献优先，并发请求）
        checked_refs = proposal_data.references[:15]
        verified_refs = verify_references_concurrent(
            checked_refs,
            max_workers=CROSSREF_MAX_WORKERS,
        )
        crossref_map = {item["index"]: item["crossref"] for item in verified_refs}

        authenticity_checks = [
            classify_reference_authenticity(ref, crossref_map.get(ref.index))
            for ref in checked_refs
        ]
        authenticity_summary = {
            "verified": sum(1 for item in authenticity_checks if item["status"] == "verified"),
            "mismatch": sum(1 for item in authenticity_checks if item["status"] == "mismatch"),
            "not_found": sum(1 for item in authenticity_checks if item["status"] == "not_found"),
            "checked": len(authenticity_checks),
        }

        # 构建 CrossRef 验证结果文本
        crossref_text = ""
        if verified_refs:
            crossref_text = "\n## CrossRef 在线验证结果：\n"
            for v in verified_refs:
                cr = v["crossref"]
                crossref_text += (
                    f"[{v['index']}] CrossRef找到: \"{cr.get('title','')[:80]}\"\n"
                    f"    年份: {cr.get('year','?')} | 期刊: {cr.get('container','?')}\n"
                    f"    DOI: {cr.get('doi','?')}\n\n"
                )

        authenticity_text = "\n## 参考文献真实性核验结果：\n"
        if authenticity_checks:
            status_labels = {
                "verified": "已验证真实存在",
                "mismatch": "疑似存在但信息不一致",
                "not_found": "未检索到，存在真实性风险",
            }
            for item in authenticity_checks:
                authenticity_text += (
                    f"[{item['ref_index']}] 状态: {status_labels.get(item['status'], item['status'])}"
                    f" | 说明: {item['detail']}"
                    f" | DOI: {item.get('doi') or '无'}\n"
                )
            authenticity_text += (
                f"汇总: 已验证{authenticity_summary['verified']}条，"
                f"疑似不一致{authenticity_summary['mismatch']}条，"
                f"未检索到{authenticity_summary['not_found']}条。\n"
            )
        else:
            authenticity_text += "本次未核验到可用于真实性分级的参考文献。\n"

        user_prompt = f"""请严格按《本科毕业论文（设计）撰写基本规范》逐条检查以下参考文献。

## RAG 检索到的规范条文：
{context}

## 参考文献统计：
- 总数: {proposal_data.reference_count}篇
- 外文文献: {proposal_data.foreign_reference_count}篇

## 参考文献列表：
{ref_list[:6000]}

{crossref_text}
{authenticity_text}

请逐条检查上述所有规则（1.1到13.2），输出包含 rule_checks 的完整 JSON 结果。
注意：
- CrossRef 验证到的文献说明是真实性判断的重要证据，年份以 CrossRef 返回的为准。
- 已验证真实存在的文献可作为正向证据。
- 对疑似不一致的文献，应指出具体不一致项。
- 对未检索到的文献，应表述为“存在真实性风险，建议人工复核”，不要直接下“伪造”结论。"""

        response = self.call_llm(self.SYSTEM_PROMPT, user_prompt)
        result = self.extract_json(response)

        return {
            "agent": self.name,
            "score": result.get("score", 0),
            "rule_checks": result.get("rule_checks", []),
            "checks": result.get("checks", {}),
            "format_issues": result.get("format_issues", []),
            "suggestions": result.get("suggestions", []),
            "summary": result.get("summary", ""),
            "authenticity_checks": authenticity_checks,
            "authenticity_summary": authenticity_summary,
            "raw_response": response if result.get("parse_error") else "",
        }
