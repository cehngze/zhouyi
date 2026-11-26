"""逐年结构与可选版权审计。只写外部审计产物，复用受管理缓存，完成年度可恢复。"""
import argparse
from collections import Counter
from contextlib import closing
from datetime import date
from functools import lru_cache
import hashlib
import gzip
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features import ziwei_dataset as data
from zhouyi.features import ziwei_dataset_policy as policy

VERSION = "annual-audit-1-7b6525e04b07"


def atomic_json(path, value):
    temp = path.with_suffix(".pending")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")
    os.replace(temp, path)


def audit_year(root, out, year, copyright=False):
    item = data.manifest(root)[year]
    archive = root / f"year-{year}.jsonl.zst"
    actual = data.digest(archive)
    if actual != item["sha256"]:
        raise ValueError("压缩件 SHA-256 不符")
    final = out / f"structure-{year}.json"
    prior = json.loads(final.read_text(encoding="utf8")) if final.exists() else {}
    if prior.get("status") == "PASS" and prior.get("archive_sha256") == actual and prior.get("version") == VERSION and not copyright:
        return prior
    zstd = os.getenv("ZIWEI_ZSTD_PATH", r"E:\software\Anaconda\Library\bin\zstd.exe")
    tested = subprocess.run([zstd, "-t", "--long=27", str(archive)], capture_output=True, timeout=180)
    if tested.returncode:
        raise ValueError("zstd 完整性失败")
    # 按既有管理器准备一个年度。扫描期间持有同一 SQLite 写锁，防止并发 LRU 删除它。
    data._read(root, year, f"{year}-01-01-0-male", data.LIMIT)
    cache = root / ".zhouyi-v4-cache"
    stats = Counter()
    dimensions = {d: Counter() for d in policy.DIMENSIONS}
    days = (date(year + 1, 1, 1) - date(year, 1, 1)).days
    expected = {f"{year}-{(date.fromordinal(date(year,1,1).toordinal()+i)).month:02}-{(date.fromordinal(date(year,1,1).toordinal()+i)).day:02}-{h}-{g}"
                for i in range(days) for h in range(12) for g in ("male", "female")}
    seen, keys = set(), []
    fingerprints = policy._fingerprints(*policy._signature(policy._corpus())) if copyright else None

    @lru_cache(maxsize=100000)
    def rights(text):
        return policy._rights(policy._simplified(text), fingerprints) or "internal_preview_unreviewed"

    rights_counts = {d: Counter() for d in policy.DIMENSIONS}
    locator_path = out / f"copyright-{year}.jsonl.gz"
    locator = gzip.open(locator_path.with_suffix(".pending"), "wt", encoding="utf8", compresslevel=1) if copyright else None
    try:
        with closing(sqlite3.connect(cache / "offsets-v1.sqlite3", timeout=300)) as db:
            db.execute("BEGIN IMMEDIATE")
            name, owned = db.execute("SELECT name,owned FROM annual WHERE year=?", (year,)).fetchone()
            raw = data._owned_path(cache, name) if owned else root / "year-1990.jsonl"
            raw_hash = hashlib.sha256()
            with raw.open("rb") as stream:
                for line_number, line in enumerate(stream, 1):
                    raw_hash.update(line)
                    stats["bytes"] += len(line)
                    stats["lines"] += 1
                    try:
                        row = json.loads(line)
                    except ValueError:
                        stats["json_errors"] += 1
                        continue
                    try:
                        assert {"k","y","m","d","h","g","ms","t","c"} <= row.keys()
                        b = dict(zip(("year","month","day","hour","gender"), (row[x] for x in ("y","m","d","h","g"))))
                        key = data.birth_key(b)
                        assert b["year"] == year and row["k"] == key and key in expected
                        if key in seen:
                            stats["duplicates"] += 1
                        seen.add(key)
                        keys.append({**b, "k":key, "ms":row["ms"]})
                        assert set(row["c"]) == set(policy.DIMENSIONS)
                        for dim in policy.DIMENSIONS:
                            text = row["c"][dim]
                            assert isinstance(text, str) and text.strip()
                            dimensions[dim]["texts"] += 1
                            dimensions[dim]["characters"] += len(text)
                            if locator:
                                section = None
                                for number, part in enumerate(filter(None, (t.strip() for t in policy.BLANK.split(text.replace("\r\n","\n")))), 1):
                                    normalized = policy._simplified(part)
                                    heading = policy.MARKDOWN_HEADING.match(normalized)
                                    if heading:
                                        depth = len(heading[1])
                                        if section and depth <= section:
                                            section = None
                                        if policy.COURSE_SECTION.search(normalized):
                                            section = depth
                                    status = "course_section" if section else rights(part)
                                    rights_counts[dim][status] += 1
                                    locator.write(json.dumps([key,dim,number,hashlib.sha256(part.encode()).hexdigest(),status], ensure_ascii=False)+"\n")
                    except (AssertionError, KeyError, ValueError, TypeError):
                        stats["invalid_records"] += 1
            db.commit()
        missing = len(expected - seen)
        ok = stats["lines"] == item["charts"] == days*24 and stats["bytes"] == item["rawBytes"] and not any(stats[k] for k in ("json_errors","duplicates","invalid_records")) and missing == 0
        result = dict(version=VERSION, year=year, archive_sha256=actual, raw_sha256=raw_hash.hexdigest(),
                      zstd_exit_code=tested.returncode, status="PASS" if ok else "FAIL", expected=days*24,
                      counts=dict(stats), missing_combinations=missing, dimensions={d:dict(v) for d,v in dimensions.items()},
                      source_engine="c25dd495", public_comparison="0e39b5c9a17e707291f20ef3cc125b3e885351d4")
        atomic_json(final, result)
        if ok:
            atomic_json(out / f"keys-{year}.json", keys)
        if locator:
            locator.close()
            os.replace(locator_path.with_suffix(".pending"), locator_path)
            atomic_json(out / f"copyright-{year}.json", dict(year=year, version=VERSION,
                dimensions={d:dict(v) for d,v in rights_counts.items()}, fingerprint_sha256=policy.QUOTES_HASH,
                commercial_approved=False, note="未命中信号仅供内部候选；正文开放仍由独立亮度审计控制"))
        return result
    finally:
        if locator and not locator.closed:
            locator.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=1950)
    parser.add_argument("--end", type=int, default=2026)
    parser.add_argument("--copyright", action="store_true")
    args = parser.parse_args()
    if not 1950 <= args.start <= args.end <= 2026:
        parser.error("年份必须在 1950—2026")
    root = data.dataset_dir()
    out = root / "annual-audit"
    out.mkdir(exist_ok=True)
    # 结构规则版本明确维护；脚本改动后的摘要另行留档。
    for year in range(args.start, args.end+1):
        start = time.monotonic()
        try:
            result = audit_year(root, out, year, args.copyright)
            print(year, result["status"], result["counts"]["lines"], round(time.monotonic()-start,1), flush=True)
        except Exception as exc:
            atomic_json(out / f"failure-{year}.json", dict(year=year,status="FAIL",error=type(exc).__name__,detail=str(exc)))
            raise
    results = [json.loads(p.read_text(encoding="utf8")) for p in sorted(out.glob("structure-*.json"))]
    atomic_json(out / "summary.json", dict(version=VERSION, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                         completed=len(results), pass_years=sum(r["status"]=="PASS" for r in results),
                                         total_records=sum(r["counts"]["lines"] for r in results), years=results))


if __name__ == "__main__":
    main()
