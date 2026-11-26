"""仅对单年执行既有 --all-main-stars，记录CPU/内存、来源依赖和恢复用时。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import psutil

REPO = Path(__file__).resolve().parents[2]
DATA = Path(r"E:\project\zhouyi\reference\ziwei-interp-v4\annual-audit")
RUNTIME = Path(r"E:\project\zhouyi\reference\ziwei-v4-audit-runtime")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=1990)
    args = parser.parse_args()
    if not 1950 <= args.year <= 2026:
        parser.error("only one year within 1950–2026")
    output = RUNTIME / "results-p005" / f"legacy-benchmark-{args.year}"
    output.mkdir(parents=True, exist_ok=True)
    # 此独立输入目录只含一个年文件，原工具的年度循环只能计算本年。
    for name in ("public-tree.json", f"keys-{args.year}.json"):
        src, dest = DATA / name, output / name
        if dest.exists():
            if src.read_bytes() != dest.read_bytes():
                raise ValueError("Benchmark inputs changed")
        else:
            shutil.copyfile(src, dest)
    if len(list(output.glob("keys-*.json"))) != 1:
        raise ValueError("Benchmark scope must contain exactly one year")
    final = output / "performance.json"
    if final.exists():
        raise RuntimeError("Performance record already exists; preserve prior evaluation")
    if (output / f"compatibility-{args.year}-all.json").exists():
        raise RuntimeError("A prior result exists without performance data; preserve it before a fresh measurement")
    env = {k: v for k, v in os.environ.items() if k not in ("DEEPSEEK_API_KEY", "NODE_OPTIONS")}
    env["NODE_PATH"] = str(REPO / "services" / "ziwei" / "node_modules")
    env["ZIWEI_AUDIT_TRACE_FILE"] = str(output / "dependency-trace.json")
    command = ["node", "--require", str(REPO / "services/ziwei/audit-dependency-trace.cjs"),
               str(REPO / "services/ziwei/audit-year-compatibility.cjs"), str(output), str(RUNTIME), "--all-main-stars"]
    started = time.perf_counter()
    sampled_peak = 0
    with (output / "run.log").open("w", encoding="utf8") as log:
        process = subprocess.Popen(command, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
        monitor = psutil.Process(process.pid)
        while process.poll() is None:
            try:
                sampled_peak = max(sampled_peak, monitor.memory_info().rss)
            except psutil.NoSuchProcess:
                pass
            time.sleep(0.5)
        code = process.wait()
    elapsed = time.perf_counter() - started
    if code:
        raise RuntimeError(f"Single-year benchmark failed with exit code {code}; retain run.log")
    result = json.loads((output / f"compatibility-{args.year}-all.json").read_text(encoding="utf8"))
    trace = json.loads((output / "dependency-trace.json").read_text(encoding="utf8"))
    historical_lunar = [p for p in trace["packages"] if p["name"] == "lunar-typescript" and
                        Path(p["file"]).is_relative_to(RUNTIME)]
    current_lunar = [p for p in trace["packages"] if p["name"] == "lunar-typescript" and
                    Path(p["file"]).is_relative_to(REPO)]
    assert historical_lunar and all(p["version"] == "1.8.6" for p in historical_lunar)
    assert current_lunar and all(p["version"] == "1.8.7" for p in current_lunar)
    assert result["main_stars_checked"] == len(json.loads((output / f"keys-{args.year}.json").read_text(encoding="utf8")))
    before = hashlib.sha256((output / f"compatibility-{args.year}-all.json").read_bytes()).hexdigest()
    env["ZIWEI_AUDIT_TRACE_FILE"] = str(output / "dependency-trace-resume.json")
    resume_start = time.perf_counter()
    with (output / "resume.log").open("w", encoding="utf8") as log:
        resumed = subprocess.run(command, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    resume_seconds = time.perf_counter() - resume_start
    after = hashlib.sha256((output / f"compatibility-{args.year}-all.json").read_bytes()).hexdigest()
    assert before == after
    report = dict(year=args.year, command=command, elapsed_seconds=elapsed,
                  node_cpu_seconds=trace["node_cpu_seconds"],
                  average_cpu_percent_one_core=100 * trace["node_cpu_seconds"] / elapsed,
                  peak_rss_bytes=trace["node_peak_rss_bytes"], sampled_peak_rss_bytes=sampled_peak,
                  resume_seconds=resume_seconds, resumed_result_unchanged=before == after,
                  main_stars_checked=result["main_stars_checked"],
                  historical_ms_mismatch=result["historical_ms_mismatch"],
                  current_ms_mismatch=result["current_ms_mismatch"],
                  estimated_674976_wall_seconds=elapsed / result["main_stars_checked"] * 674976,
                  estimate_note="按单年度单进程实测线性外推，不是已执行全量结果；共享机器负载和年份可能改变实际耗时",
                  trace=trace)
    final.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("trace", "command")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
