"""从同一条已验证记录制作可保存的 Markdown 快照。"""
from html import escape
from datetime import datetime, timezone
import json

from zhouyi.features.ziwei_ai.context import PROMPT_VERSION
from zhouyi.features.ziwei_annual_access import NOTICE

LABELS = dict(zip("overview personality love career wealth health family children move friends home spirit parents".split(),
                  "命格总览 性格特质 感情婚姻 事业职业 财富运势 健康象征 兄弟合伙 子女缘分 迁移外出 人际贵人 田宅不动产 精神福德 父母长辈".split()))


def render_report(chart, school, data, rules, sources, messages):
    versions = {"dataset": data.get("dataset_version"), "source_engine_commit": data.get("source_engine_commit"),
                "rules": rules["version"], "prompt": PROMPT_VERSION,
                "models": sorted({m.model for m in messages if m.model and m.status == "complete"}),
                "knowledge": sorted({str(s.get("version")) for s in sources if s.get("version")})}
    versions["school_config"] = school
    generated_at = datetime.now(timezone.utc).isoformat()
    versions["generated_at"] = generated_at
    birth = chart["birthInfo"]
    lines = ["# 紫微斗数解读报告", "", "传统文化 · 本地内部预览", "", "## 命盘资料", "",
             NOTICE,
             f"排盘公历 {birth['year']}-{birth['month']:02}-{birth['day']:02} · 时辰序号 {birth['hour']} · {birth['gender']}",
             f"五行局 {chart.get('wuxingJuName')} · 命宫地支序号 {chart['mingGongBranch']} · 身宫地支序号 {chart['shenGongBranch']}"]
    lines.extend(["生成时间 " + generated_at, "", "## 十二宫结构", ""])
    for p in rules.get("palace_analysis", []):
        lines.extend(["### " + p["name"], f"{p['stem_name']}{p['branch_name']} · 命宫 {p['is_ming']} · 身宫 {p['is_shen']}",
                      "星曜 " + "、".join(s["name"] + (s.get("brightnessRaw") or "") +
                          ("化"+s["siHua"] if s.get("siHua") else "") for s in p["stars"]),
                      "三方四正 " + "、".join(f"{x['relationship']} {x['palace']}" for x in p["san_fang"]),
                      "大限 " + json.dumps(p["da_xians"], ensure_ascii=False)])
    lines.extend(["", "## 生年四化", "", json.dumps(rules.get("si_hua", []), ensure_ascii=False)])
    if chart.get("unknown_time"):
        lines.append("出生时间未知，本盘采用子时假设。")
    lines.extend(["", "## 十三维基础解读", "", f"出生键 {data.get('chart_key')} · {data.get('match_status')} · {data.get('brightness_status')}",
                  f"数据来源 {data.get('attribution')} {data.get('source_url')} · {data.get('license_url')}",
                  f"许可状态 {data.get('license_status')}", *data.get("warnings", [])])
    for key, label in LABELS.items():
        section = data["dimensions"].get(key, {})
        lines.extend(["", "### " + label, ""])
        lines.extend(escape(p["text"], quote=False) for p in section.get("paragraphs", []))
        if not section.get("paragraphs"):
            lines.append("此维度暂无可显示的段落。")
        if section.get("withheld"):
            lines.append("已隔离段数 " + json.dumps(section["withheld"], ensure_ascii=False))
    lines.extend(["", "## 格局与依据", ""])
    for rule in rules["rules"]:
        lines += ["### " + rule["rule_name"], "", str(rule.get("conclusion", "")),
                  json.dumps({k: rule.get(k) for k in ("rule_id", "conditions", "matched_facts", "source")},
                             ensure_ascii=False), ""]
    if not rules["rules"]:
        lines.append("当前规则未识别到格局。")
    lines.extend(["", "## 古籍检索来源", ""])
    for src in sources:
        lines.append(f"- {src['source_id']} · {src['book_title']} · {src['chapter_title']} · {src['source']} · {src.get('license', '')}")
        if src.get("original_text"):
            lines.append(escape(src["original_text"], quote=False))
    if not sources:
        lines.append("本次未检索到可引用的古籍。")
    lines.extend(["", "## AI 深度解读", ""])
    completed = [m for m in messages if m.status == "complete"]
    for m in completed:
        lines.extend(["### " + ("用户提问" if m.role == "user" else f"AI 综合解释 · {m.model}"), "",
                      escape(m.content, quote=False), ""])
    if not completed:
        lines.append("本报告没有已完成的 AI 回答。")
    lines.extend(["", "## 版本", "", json.dumps(versions, ensure_ascii=False), ""])
    return "\n\n".join(lines), versions
