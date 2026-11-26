"""Fact-to-text associations, never a substitute for a pattern's成立条件.

Uses the existing fixed-edition FTS5 index and no annual dataset/cache.
"""
from functools import lru_cache

from . import ziwei_knowledge as kb

FIELDS = ("document_id", "book_title", "edition", "chapter_id", "paragraph_id", "original_text",
          "star_tags", "palace_tags", "sihua_tags", "pattern_tags", "source", "license", "verification_status")


@lru_cache(maxsize=1)
def _canonical():
    return {p["source_id"]: p for p in kb.source_rows()}


def _sources(query, limit):
    found = kb.search_knowledge(query, limit=limit)
    verified = []
    for item in found["results"]:
        original = _canonical().get(item.get("source_id"))
        if (original is None or item.get("original_text") != original["original_text"]
                or not all(original.get(field) is not None for field in FIELDS)):
            continue
        verified.append({**{field: original[field] for field in FIELDS},
                         "source_id": original["source_id"], "version": original["version"],
                         "relationship": "literal_topic_match"})
    return verified


def palace_knowledge(chart, branch, *, limit=2):
    if type(branch) is not int or not 0 <= branch <= 11:
        raise ValueError("宫位地支序号须为0至11")
    by_branch = {p["branch"]: p for p in chart["palaces"]}
    if set(by_branch) != set(range(12)):
        raise ValueError("十二宫位置不完整")
    palace = by_branch[branch]
    stars = list(dict.fromkeys(s["name"] for s in palace["stars"] if s["name"] in kb.STARS))
    marks = [{"star": s["name"], "sihua": "化" + s["siHua"], "kind": "natal"}
             for s in palace["stars"] if s.get("siHua") in ("禄", "权", "科", "忌")]
    patterns = [p for p in chart.get("detectedPatterns", []) if palace["name"] in p.get("palaces", [])]
    label = palace["name"] if palace["name"].endswith("宫") else palace["name"] + "宫"
    queries = list(dict.fromkeys([label, *stars, *(s["sihua"] for s in marks), *(p["name"] for p in patterns)]))
    links = []
    for query in queries:
        sources = _sources(query, max(1, min(limit, 5)))
        links.append({"query": query, "relationship": "literal_topic_match", "sources": sources,
                      "status": "found" if sources else "no_results",
                      "message": "" if sources else "未检索到对应依据"})
    return {"branch": branch, "palace": palace["name"], "stars": palace["stars"], "natal_sihua": marks,
            "san_fang_si_zheng": [{"relationship": role, "branch": b, "palace": by_branch[b]["name"],
                                    "stars": by_branch[b]["stars"]}
                                   for role, b in zip(("本宫", "三合宫", "三合宫", "对宫"),
                                                      [(branch + o) % 12 for o in (0, 4, 8, 6)])],
            "patterns": patterns, "links": links,
            "notice": "词项关联仅提供可核对原文，不证明格局成立或替代原生判定条件。"}
