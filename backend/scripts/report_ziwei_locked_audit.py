"""核验77年完整抽样及单年度基准产物后，生成P0-05报告。不会覆盖已有最终报告。"""
from collections import Counter
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import json
from pathlib import Path

DATA = Path(r"E:\project\zhouyi\reference\ziwei-interp-v4")
ROOT = Path(r"E:\project\zhouyi\reference\ziwei-v4-audit-runtime\results-p005")
REPORT = DATA / "compatibility-annual-77-report.md"
SUMMARY = DATA / "compatibility-annual-77-summary.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def aggregate_groups(rows, name):
    groups = {g: Counter() for g in ("male", "female")} if name == "genders" else [Counter() for _ in range(12)]
    for row in rows:
        source = row[name].items() if name == "genders" else enumerate(row[name])
        for group, values in source:
            groups[group].update(values)
    return {k: dict(v) for k, v in groups.items()} if name == "genders" else [dict(v) for v in groups]


def main():
    if REPORT.exists() or SUMMARY.exists():
        raise RuntimeError("Final report already exists; preserve it and use an explicitly separate revision")
    manifest = read(ROOT / "manifest.json")
    rows = []
    categories = Counter()
    star_stats = {}
    all_inputs = []
    detail_digests = {}
    observed_windows = []
    for year in range(1950, 2027):
        row = read(ROOT / f"sample-{year}.json")
        finished = (ROOT / f"sample-{year}.json").stat().st_mtime
        observed_windows.append((finished - row["wall_seconds"], finished))
        inp = read(ROOT / f"input-{year}.json")
        assert row["year"] == year and row["signature"] == manifest["signature"]
        for name, version in (("iztro","2.6.1"),("lunar-javascript","1.7.7"),("lunar-typescript","1.8.6")):
            assert row["dependencies"]["historical"][name] == version
        assert row["dependencies"]["current"]["lunar-typescript"] == "1.8.7"
        if year <= 1961:
            assert row["dependencies"]["baseline187"]["lunar-typescript"] == "1.8.7"
        assert inp["status"] == "PASS" and inp["key_sha256"] == manifest["keyHashes"][str(year)]
        assert row["sample_count"] == 600 and row["main_stars_checked"] == 600
        assert row["sample_months"] == list(range(1, 13))
        assert len(set(row["selected_dates"])) == 25
        assert all(g["count"] == 300 for g in row["genders"].values())
        assert all(h["count"] == 50 for h in row["hours"])
        detail = ROOT / f"differences-{year}.json.gz"
        detail_digests[year] = hashlib.sha256(detail.read_bytes()).hexdigest()
        with gzip.open(detail, "rt", encoding="utf8") as stream:
            actual = json.load(stream)
        assert len(actual["differences"]) == len(actual["chartDigests"]) == 600
        assert len(set(r["k"] for r in actual["differences"])) == 600
        counted = Counter(d["category"] for chart in actual["differences"] for d in chart["fields"])
        assert all(counted[k] == row["categories"][k] for k in "ABCDE")
        if year <= 1961:
            assert len(actual["dependencyChanges"]) == row["dependency_changed_charts"]
        categories.update(row["categories"])
        for name, stat in row["starStats"].items():
            merged = star_stats.setdefault(name, dict(occurrences=0, historical_occurrences=0,
                                                     different_charts=0, fields=0, transitions=Counter()))
            for key in ("occurrences", "historical_occurrences", "different_charts", "fields"):
                merged[key] += stat[key]
            merged["transitions"].update(stat["transitions"])
        rows.append(row)
        all_inputs.append(inp)
    benchmark = read(ROOT / "legacy-benchmark-1990/performance.json")
    resumed = read(ROOT / "resume-verification.json")
    assert resumed["resumed_years"] == 77 and resumed["all_154_artifact_hashes_unchanged"]
    assert benchmark["main_stars_checked"] == 8760 and benchmark["resumed_result_unchanged"]
    legacy_result = read(ROOT / "legacy-benchmark-1990/compatibility-1990-all.json")
    sample_1990 = next(row for row in rows if row["year"] == 1990)
    assert legacy_result["full_samples"] == 600
    assert legacy_result["categories"] == sample_1990["categories"]
    benchmark["full_chart_samples"] = legacy_result["full_samples"]
    benchmark["full_chart_categories"] = legacy_result["categories"]
    previous = [r for r in rows if r["year"] <= 1961]
    dependency_changes = sum(r["dependency_changed_charts"] for r in previous)
    revised_categories = sum(r["prior_187_category_match"] is not True for r in previous)
    graph_differences = sorted({
        (name, row["dependencies"]["historical"].get(name), row["dependencies"]["baseline187"].get(name))
        for row in previous for name in set(row["dependencies"]["historical"]) | set(row["dependencies"]["baseline187"])
        if row["dependencies"]["historical"].get(name) != row["dependencies"]["baseline187"].get(name)
    })
    main_mismatches = sum(len(r["mainMismatches"]) for r in rows)
    unexpected = sum(r["unexpectedBrightness"] for r in rows)
    anomalous_fields = sum(categories[k] for k in "ACDE") + unexpected
    benchmark_mismatches = benchmark["historical_ms_mismatch"] + benchmark["current_ms_mismatch"]
    status = "PARTIAL PASS" if dependency_changes or revised_categories or main_mismatches or anomalous_fields or benchmark_mismatches else "PASS"
    summary = dict(
        status=status, generated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        public_source_commit=manifest["public_commit"], site_engine="c25dd495 (not executed)",
        current_source_baseline=manifest["current_baseline"], environment=manifest,
        years=77, samples=46200, first12_samples=7200, remaining65_samples=39000,
        full_equal=sum(r["full_equal"] for r in rows), main_mismatch_charts=main_mismatches,
        categories=dict(categories), unexpected_brightness=unexpected, star_stats=star_stats,
        dependency_changes_first12=dependency_changes, prior_187_category_mismatched_years=revised_categories,
        loaded_graph_version_differences_first12=graph_differences,
        genders=aggregate_groups(rows,"genders"), hours=aggregate_groups(rows,"hours"),
        samples_by_year=rows, raw_input_verifications=all_inputs, detail_sha256=detail_digests,
        single_year_benchmark=benchmark,
        sample_resume_verification=resumed,
        not_executed="All 674976 charts main-star recalculation remains unstarted; user approval is required",
        observed_sample_window={
            "start": datetime.fromtimestamp(min(w[0] for w in observed_windows), timezone(timedelta(hours=8))).isoformat(),
            "end": datetime.fromtimestamp(max(w[1] for w in observed_windows), timezone(timedelta(hours=8))).isoformat(),
            "basis": "年度结果落盘时间及该年度实测墙钟区间",
        },
    )
    lines = [
        "# P0-05 · v4.0公开历史环境与77年算法兼容性抽样", "",
        f"**{status}** · {summary['generated_at']}", "",
        "历史锁定依赖、77年600盘抽样和单年度全键性能测试均已完成。完整命盘差异与明细按原样保存于独立外部目录。",
        "", "## 1. 版本与环境", "",
        f"- 公开源码 {manifest['public_commit']}，恢复至独立历史目录。全部{manifest['verifiedBlobs']}个Git blob核对一致。",
        "- 发布方标记的生产引擎为 c25dd495，本次没有执行该生产源码。",
        f"- 当前zhouyi计算源码逐文件与 {manifest['current_baseline']} 核对，生产依赖目录使用前后受哈希保护。",
        f"- Windows {manifest['arch']}，Node {manifest['node']}，逻辑处理器 {manifest['cpus']}。历史和当前算法分子进程执行。",
        f"- 本次抽样实测区间 {summary['observed_sample_window']['start']} 至 {summary['observed_sample_window']['end']}。当前年龄和当前大限标记沿用原生运行时日期；跨日期精确复现盘摘要时需对齐该日期，输入出生事实和静态大限均保留。",
        "- 历史package.json、package-lock.json和.npmrc使用原提交原件，按原legacy-peer-deps配置执行npm ci。安装包版本逐项与锁文件核对，缺少必需包即停止。平台不适用的可选包见机器统计。",
        "", "| 依赖 | 历史实际 | 当前实际 |", "|---|---|---|",
    ]
    for name in ("iztro", "lunar-javascript", "lunar-typescript", "lunar-lite"):
        lines.append(f"| {name} | {rows[0]['dependencies']['historical'].get(name)} | {rows[0]['dependencies']['current'].get(name)} |")
    lines += [
        "", "npm ci提示esbuild安装脚本未自动批准，实际tsx加载与全部历史计算均成功。此处确认Windows下的锁文件包版本与算法运行环境，原发布站点的Node版本、操作系统及商业生成器未复现。",
        "", "## 2. 来源输入与样本覆盖", "",
        "77份压缩原件重新核验SHA-256并只读流式解压，全部674,976条派生出生键和ms逐行与原件相等。解压字节数、原始JSONL摘要与已有结构审计一致。本步没有重算全部命盘。",
        "每年均匀抽取25个日期，每个日期覆盖12个时辰和两种性别。每年覆盖12个月、男女各300盘、各时辰50盘。合计46,200个完整命盘，日期、出生键和逐字段差异全部可回查。",
        "配置固定XD2 + split。完整返回结构逐字段比较，仅接口适配字段detectedPatterns排除。出生信息、宫位、宫干支、主辅星、四化、亮度、五行局和大限均进入比较。",
        "", "## 3. 前12年依赖复核", "",
        f"1950—1961共7,200盘另以公开历史源码加部署依赖1.8.7运行。相对锁定1.8.6，完整命盘变化{dependency_changes}盘。与原12份报告对照的差异分类不一致年度为{revised_categories}。",
        f"前12年实际加载依赖图的版本差异为 {json.dumps(graph_differences, ensure_ascii=False)}。",
        "两种依赖环境的结果均保留，旧报告文件没有覆盖。依赖改变引起的差异若存在，完整双方盘与逐字段值保存在对应年度dependencyChanges中；当前结果见本段计数。",
        "", "## 4. 每年完整抽样结果", "",
        "| 年度 | 盘数 | 历史/当前主星不符 | 整盘完全相同 | A星位 | B亮度 | C四化 | D命身 | E其他 | 状态 |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        hm = sum(g["historical_ms_mismatch"] for g in row["genders"].values())
        cm = sum(g["current_ms_mismatch"] for g in row["genders"].values())
        c = row["categories"]
        lines.append(f"| {row['year']} | 600 | {hm}/{cm} | {row['full_equal']} | {c['A']} | {c['B']} | {c['C']} | {c['D']} | {c['E']} | {row['status']} |")
    lines += ["", "差异数按字段计，命盘数按出生键去重。星曜数组按原返回顺序比较，因此星位或顺序改变都会保守记录，任何A/C/D/E或非名单亮度变化均阻止相关年度获得“仅九星亮度差异”的结论。",
              "", "## 5. 男女与时辰分组", "",
              "| 性别 | 盘数 | 历史ms不符 | 当前ms不符 |", "|---|---:|---:|---:|"]
    for name, group in summary["genders"].items():
        lines.append(f"| {name} | {group['count']} | {group['historical_ms_mismatch']} | {group['current_ms_mismatch']} |")
    lines += ["", "| 时辰索引 | 盘数 | 历史ms不符 | 当前ms不符 |", "|---|---:|---:|---:|"]
    for hour, group in enumerate(summary["hours"]):
        lines.append(f"| {hour} | {group['count']} | {group['historical_ms_mismatch']} | {group['current_ms_mismatch']} |")
    lines += ["", "## 6. 九星亮度与异常", "",
              f"合计差异 {json.dumps(dict(categories),ensure_ascii=False)}，非名单或无法定位的亮度差异{unexpected}。",
              "", "| 星曜 | 历史/当前出现 | 亮度不同命盘 | 亮度字段数 | 原始亮度变化 |",
              "|---|---|---:|---:|---|"]
    for name, stat in star_stats.items():
        transitions = "、".join(f"{key}（{value}）" for key,value in stat["transitions"].items())
        lines.append(f"| {name} | {stat['historical_occurrences']}/{stat['occurrences']} | {stat['different_charts']} | {stat['fields']} | {transitions} |")
    lines += ["", "JSON中的null用于记录原始未赋值状态；粗档与原始亮度分别计字段。典型案例见下表，完整定位在differences-YYYY.json.gz中。", "",
              "| 出生键 | 字段 | 星曜 | 历史 | 当前 |", "|---|---|---|---|---|"]
    for sample in rows[0]["examples"]["B"]:
        lines.append(f"| {sample['k']} | {sample['field']} | {sample.get('star')} | {sample['historical']} | {sample['current']} |")
    lines += ["", "## 7. 单年度全键主星性能与恢复", "",
              "实际执行已有audit-year-compatibility.cjs的--all-main-stars。独立输入目录只含1990年的keys文件，因此原年度循环只计算该年。模块解析追踪确认历史算法加载独立目录中的1.8.6，当前算法加载生产目录中的1.8.7；原工具自身仅打印当前依赖版本的旧字段以追踪文件补证。",
              f"1990年实际重算{benchmark['main_stars_checked']}键，历史/当前ms不符{benchmark['historical_ms_mismatch']}/{benchmark['current_ms_mismatch']}。",
              f"实际墙钟{benchmark['elapsed_seconds']:.3f}秒，Node进程CPU {benchmark['node_cpu_seconds']:.3f}秒，单核等效平均CPU占用{benchmark['average_cpu_percent_one_core']:.2f}%。",
              f"Node实际峰值RSS {benchmark['peak_rss_bytes']/1024**2:.2f}MiB，0.5秒轮询观察峰值{benchmark['sampled_peak_rss_bytes']/1024**2:.2f}MiB。CPU统计为算法Node进程，系统调度与辅助进程不计入该CPU值。",
              f"重新运行耗时{benchmark['resume_seconds']:.3f}秒，返回年度恢复标记，结果SHA-256保持相同。恢复边界为已完成年度，年度中断则重跑该年。",
              f"77年抽样协调器复跑耗时{resumed['seconds']:.3f}秒，77年全部恢复，154个年度JSON及差异清单的SHA-256保持不变。",
              f"按实测线性外推674,976键约{benchmark['estimated_674976_wall_seconds']/3600:.2f}小时（单进程）。这是成本估算，实际年份与共享机器负载会改变耗时。",
              "全部674,976键的算法重算没有启动，仍需用户确认。",
              "", "## 8. 结论、局限与产物", "",
              f"最终状态{status}。抽样完整命盘精确相同{summary['full_equal']}/46,200；已确认差异以本报告分类统计为准。",
              "该证据覆盖公开历史源码和指定配置下的命盘抽样。商业断语生成器和生产引擎c25dd495没有执行，其他年份13维正文没有因本次审计开放。",
              "年度JSON包含男女、12时辰、样本覆盖、九星、依赖解析和资源数据。gzip文件保留每个样本的全部字段差异及双方盘摘要。输入重新验证、历史包核验和单年性能文件同目录保存。",
              "独立运行目录 E:/project/zhouyi/reference/ziwei-v4-audit-runtime，审计目录为其results-p005。旧annual-audit中的12年结果保持原样。",
              "机器汇总 compatibility-annual-77-summary.json 与本Markdown同时生成，包含77个年度及其明细文件SHA-256，可供独立复核。"]
    # 只有全部核验成功才生成最终文件。
    with SUMMARY.open("x", encoding="utf8") as stream:
        stream.write(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    with REPORT.open("x", encoding="utf8") as stream:
        stream.write("\n".join(lines)+"\n")
    print(json.dumps({key: summary[key] for key in ("status","years","samples","full_equal","categories","dependency_changes_first12")},ensure_ascii=False))


if __name__ == "__main__":
    main()
