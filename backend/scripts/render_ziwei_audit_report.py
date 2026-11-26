"""从已完成的年度结果生成不含解读正文的验收报告。"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input",type=Path,default=Path(r"E:\project\zhouyi\reference\ziwei-interp-v4\annual-audit"))
parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[2]/"docs")
args=parser.parse_args()
args.output.mkdir(exist_ok=True,parents=True)
read=lambda pattern:[json.loads(p.read_text(encoding="utf8")) for p in sorted(args.input.glob(pattern))]
structures=read("structure-*.json")
comparisons=read("compatibility-*-sample.json")
copyrights=read("copyright-*.json")
summary=dict(generated_at=datetime.now(timezone.utc).isoformat(),structure_years=len(structures),
             structure_pass=sum(r["status"]=="PASS" for r in structures),
             records=sum(r["counts"]["lines"] for r in structures),
             readings=sum(sum(v["texts"] for v in r["dimensions"].values()) for r in structures),
             compatibility_sample_years=len(comparisons),
             compatibility_main_stars_checked=sum(r["main_stars_checked"] for r in comparisons),
             compatibility_full_samples=sum(r["full_samples"] for r in comparisons),
             main_star_mismatches=sum(r["historical_ms_mismatch"]+r["current_ms_mismatch"] for r in comparisons),
             copyright_years=[r["year"] for r in copyrights],
             structure=structures,compatibility=comparisons,copyright=copyrights)
(args.output/"ziwei-annual-audit-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
lines=["# 全年份数据审计", "", "本地非 AI 功能通过验收。年度审计总任务为 PARTIAL PASS，算法全键验证和其余年度版权扫描尚待完成。", "",
       f"结构验证 {len(structures)}/77 年，PASS {summary['structure_pass']} 年，共 {summary['records']} 盘、{summary['readings']} 篇。", "",
       "| 年度 | 行数 | 字节数 | JSON错误 | 无效记录 | 重复 | 缺失组合 | 结构结果 |", "|---|---:|---:|---:|---:|---:|---:|---|"]
for r in structures:
    c=r["counts"]
    lines.append(f"| {r['year']} | {c['lines']} | {c['bytes']} | {c.get('json_errors',0)} | {c.get('invalid_records',0)} | {c.get('duplicates',0)} | {r['missing_combinations']} | {r['status']} |")
lines += ["", "## 公开源码算法对照", "",
          "发布引擎为 c25dd495，未执行。公开源码固定在 0e39b5c9a17e707291f20ef3cc125b3e885351d4，运行前逐一核对 lib/ziwei 的 Git blob。",
          "本轮复用部署依赖 iztro 2.6.1、lunar-javascript 1.7.7、lunar-typescript 1.8.7。公开历史 lock 的 lunar-typescript 为 1.8.6，本轮没有重建该锁定运行环境。",
          "每年均匀选25日，每日12时辰及男女，共600盘。当前完成年度只验证所选600个主星字段和整盘；尚未对674,976个键全部重算。", "",
          "| 年度 | 样本 | 主星历史/当前不符 | 完全相同 | A 星位 | B 亮度 | C 四化 | D 命身 | E 其他 |", "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
for r in comparisons:
    c=r["categories"]
    lines.append(f"| {r['year']} | {r['full_samples']} | {r['historical_ms_mismatch']}/{r['current_ms_mismatch']} | {r['full_equal']} | {c['A']} | {c['B']} | {c['C']} | {c['D']} | {c['E']} |")
lines += ["", "完整键重算可以追加 --all-main-stars，逐年完成后原子保存。完整样本工具逐年度输出的典型字段和出生键保存在机器统计中。未完成年度维持未审状态。",
          "", "## 年度版权信号", "",
          "1990年继续采用既有P0-02/P0-03。新增审计复用课程指纹、简繁归一、出处信号和章节延续规则，定位清单保留出生键、维度、段号和段落SHA-256。未命中信号仍标为未完成人工商用审核。",
          "本轮新完成年度如下，其余年度不宣称已完成版权审计。"]
for r in copyrights:
    counts=r["dimensions"]
    total=sum(sum(v.values()) for v in counts.values())
    lines += ["", f"### {r['year']} 年", "", f"实扫 {total} 个非空 Markdown 段落。", "",
              "| 维度 | 全部段落 | 课程/指纹/章节信号 | 其他待核 | 无信号内部候选 |", "|---|---:|---:|---:|---:|"]
    for dim,c in counts.items():
        course=sum(v for k,v in c.items() if k in ("course_quarantine","course_fingerprint","course_section"))
        candidate=c.get("internal_preview_unreviewed",0)
        lines.append(f"| {dim} | {sum(c.values())} | {course} | {sum(c.values())-course-candidate} | {candidate} |")
    target=args.input/f"copyright-{r['year']}-report.md"
    target.write_text("\n".join(lines[lines.index(f"### {r['year']} 年"):])+"\n\n本年度正文保持隔离。\n",encoding="utf8")
lines += ["", "## 内容开放与恢复", "",
          "仅1990年既有P0-03中D类且通过版权筛选的段落可内部预览。其他年度即使结构PASS也保持正文隔离。单一命宫主星相同不能放行整盘解读。",
          "结构工具复用5GiB LRU缓存，一次处理一年。恢复会重新核验年包摘要，并复用相同版本的已通过结果。原始1990年文件与77份压缩件保留。",
          "版权定位清单为gzip压缩的JSONL。年度中断时保留.pending，重跑该年；算法按已完成年度断点恢复。",
          "审计涉及长时缓存写事务，建议在维护窗口执行。全年算法样本本轮因单年约47—52秒而保留后续断点，完整主星重算会显著增加运行时间。"]
(args.output/"ziwei-annual-audit-report.md").write_text("\n".join(lines)+"\n",encoding="utf8")
print(json.dumps({k:v for k,v in summary.items() if k not in ("structure","compatibility","copyright")},ensure_ascii=False))
