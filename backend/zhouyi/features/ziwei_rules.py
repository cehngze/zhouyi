"""将原生格局识别结果关联到生成它的十二宫事实。"""
from hashlib import sha256

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
RULE_VERSION = "patterns-v2+sihua-7264e08b"


def analyze_rules(source_chart: dict) -> dict:
    palaces = source_chart["palaces"]
    ming = source_chart["mingGongBranch"]
    shen = source_chart["shenGongBranch"]
    by_branch = {p["branch"]: p for p in palaces}
    san_fang = [(ming + offset) % 12 for offset in (0, 4, 8, 6)]
    rules = []
    for pattern in source_chart["detectedPatterns"]:
        conditions = {key: pattern.get("conditions", {}).get(key, [])
                      for key in ("required", "bonus", "breaking")}
        named = {s.removesuffix("宫") for s in pattern["palaces"]}
        # 三方/对宫为许多加分和破格事实的判据；身宫另按实际地支取宫。
        facts = [{"palace": p["name"], "branch": p["branch"], "stem": p.get("stem"),
                  "gan_zhi": STEMS[p["stem"]] + BRANCHES[p["branch"]] if "stem" in p else None,
                  "stars": p["stars"]}
                 for p in palaces if p["branch"] in san_fang or
                 p["name"].removesuffix("宫") in named or ("身" in named and p["branch"] == shen)]
        name = pattern["name"]
        rules.append({
            "rule_id": "zw-" + sha256(name.encode()).hexdigest()[:16], "rule_name": name,
            "conditions": conditions, "matched_facts": facts, "palaces": pattern["palaces"],
            "level": pattern["level"], "conclusion": "传统规则命中：" + name,
            # 保留识别器所标的书名，但不给未经校勘的章节生成古籍引用 ID。
            "source": "上游格局规则标注：" + pattern.get("source", "未注明篇目"),
            "version": RULE_VERSION, "confidence_type": "deterministic_traditional_rule",
        })
    da_xians = source_chart.get("daXians", [])
    index = source_chart.get("currentDaXianIndex", -1)
    age = source_chart.get("currentAge")
    lunar_birth = source_chart.get("lunarInfo", {}).get("lunarYear")
    # 取引擎快照的虚岁和农历生年；历史报告重开时不会被今天的日期改写。
    year = lunar_birth + age - 1 if isinstance(lunar_birth, int) and isinstance(age, int) else None
    flow = None if year is None else {
        "year": year, "nominal_age": age, "palace": by_branch.get((year - 4) % 12, {}).get("name"),
        "gan_zhi": STEMS[(year - 4) % 10] + BRANCHES[(year - 4) % 12],
    }
    return {
        "version": RULE_VERSION, "palaces": palaces, "ming_gong": by_branch.get(ming),
        "shen_gong": by_branch.get(shen), "wuxing_ju": source_chart.get("wuxingJuName"),
        "lunar_info": source_chart.get("lunarInfo"), "san_fang_branches": san_fang,
        "san_fang": [by_branch[b]["name"] for b in san_fang if b in by_branch],
        "si_hua": [{"palace": p["name"], "star": s["name"], "si_hua": s["siHua"]}
                   for p in palaces for s in p["stars"] if s.get("siHua")],
        "rules": rules, "current_liu_nian": flow,
        "current_da_xian": da_xians[index] if 0 <= index < len(da_xians) else None,
    }
