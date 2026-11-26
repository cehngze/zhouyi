"""Sequential P0-08. Gate on final P0-07 proof; never write interpretation text."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import date
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features import ziwei_dataset as data
from zhouyi.features import ziwei_dataset_policy as policy
from zhouyi.features.ziwei_copyright_audit import VERSION, brightness_batch_complete, make_features, paragraphs


def digest(path):
    return data.digest(path)


def atomic(path, value):
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("w", encoding="utf8") as out:
        json.dump(value, out, ensure_ascii=False, indent=2)
        out.flush()
        os.fsync(out.fileno())
    os.replace(temporary, path)


def policy_digest():
    return hashlib.sha256(Path(policy.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def preserve_incomplete(destination):
    """A failed attempt is evidence. Start in a fresh directory without deleting it."""
    if destination.exists() and not (destination / "complete.json").exists():
        destination.rename(destination.with_name(destination.name + "-incomplete-" + str(time.time_ns())))
    destination.mkdir(exist_ok=True)


def run_year(root, out, year, fingerprints, *, reuse=None):
    started = time.monotonic()
    entry = data.manifest(root)[year]
    archive = root / f"year-{year}.jsonl.zst"
    assert digest(archive) == entry["sha256"]
    destination = out / str(year)
    final = destination / "complete.json"
    signature = {"version": VERSION, "policy_sha256": policy_digest(),
                 "script_sha256": hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                 "fingerprint_sha256": policy.QUOTES_HASH, "archive_sha256": entry["sha256"]}
    if final.exists():
        prior = json.loads(final.read_text(encoding="utf8"))
        assert prior["signature"] == signature
        for file, expected in prior["artifacts"].items():
            assert digest(destination / file) == expected
        return json.loads((destination / "summary.json").read_text(encoding="utf8"))
    preserve_incomplete(destination)
    # Preparing exactly one year uses the existing LRU; no other yearly scanner may run.
    data._read(root, year, f"{year}-01-01-0-male", data.LIMIT)
    cache = root / ".zhouyi-v4-cache"
    statuses = {d: Counter() for d in policy.DIMENSIONS}
    features = make_features(fingerprints)
    years_days = (date(year + 1, 1, 1) - date(year, 1, 1)).days
    expected_keys = {f"{date.fromordinal(date(year, 1, 1).toordinal()+i).isoformat()}-{h}-{g}"
                     for i in range(years_days) for h in range(12) for g in ("male", "female")}
    keys, raw_hash, article_count, locator_count = set(), hashlib.sha256(), 0, 0
    temporary = destination / "paragraphs.jsonl.gz.pending"
    original = gzip.open(reuse, "rt", encoding="utf8") if reuse else None
    try:
        with closing(sqlite3.connect(cache / "offsets-v1.sqlite3", timeout=300)) as db:
            db.execute("BEGIN IMMEDIATE")
            name, owned = db.execute("SELECT name,owned FROM annual WHERE year=?", (year,)).fetchone()
            raw = data._owned_path(cache, name) if owned else root / "year-1990.jsonl"
            with raw.open("rb") as source, gzip.open(temporary, "wt", encoding="utf8", compresslevel=1) as sink:
                for line in source:
                    raw_hash.update(line)
                    row = json.loads(line)
                    b = dict(zip(("year", "month", "day", "hour", "gender"), (row[k] for k in ("y", "m", "d", "h", "g"))))
                    key = data.birth_key(b)
                    assert row["k"] == key and key in expected_keys and key not in keys
                    assert set(row["c"]) == set(policy.DIMENSIONS)
                    keys.add(key)
                    article_count += 13
                    if original:
                        # Reuse statuses only after exact source locator/hash verification.
                        records = []
                        for dim in policy.DIMENSIONS:
                            text_parts = [p.strip() for p in policy.BLANK.split(row["c"][dim].replace("\r\n", "\n")) if p.strip()]
                            assert text_parts
                            for number, text in enumerate(text_parts, 1):
                                k, d, n, sha, status = json.loads(next(original))
                                assert (k, d, n, sha) == (key, dim, number, hashlib.sha256(text.encode()).hexdigest())
                                assert status in {"course_quarantine", "course_fingerprint", "course_section", "rights_review", "classic_edition_review", "quotation_review", "internal_preview_unreviewed"}
                                records.append(dict(k=k, dimension=d, number=n, text_sha256=sha, copyright_status=status,
                                    reasons=[] if status == "internal_preview_unreviewed" else [status],
                                    evidence_sources=["verified_legacy_locator", "course_corpus_sha256:" + policy.QUOTES_HASH],
                                    audit_version=VERSION, commercial_approved=False))
                    else:
                        records = paragraphs(row, features, evidence_source="course_corpus_sha256:" + policy.QUOTES_HASH)
                    for record in records:
                        statuses[record["dimension"]][record["copyright_status"]] += 1
                        locator_count += 1
                        sink.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            if original:
                assert original.read(1) == ""
                legacy_counts = json.loads((root / "annual-audit" / f"copyright-{year}.json").read_text(encoding="utf8"))["dimensions"]
                assert {d: dict(v) for d, v in statuses.items()} == legacy_counts
            assert keys == expected_keys and len(keys) == entry["charts"]
            assert raw.stat().st_size == entry["rawBytes"]
        expected_raw = json.loads((root / "annual-audit" / f"structure-{year}.json").read_text(encoding="utf8"))["raw_sha256"]
        assert raw_hash.hexdigest() == expected_raw
        # Independent output readback, including unique locators and all SHA value shapes.
        recount = {d: Counter() for d in policy.DIMENSIONS}
        previous, seen = None, set()
        with gzip.open(temporary, "rt", encoding="utf8") as source:
            for line in source:
                record = json.loads(line)
                locator = (record["k"], record["dimension"], record["number"])
                if previous != record["k"]:
                    seen = set()
                    previous = record["k"]
                assert locator not in seen and record["commercial_approved"] is False
                assert len(record["text_sha256"]) == 64 and record["audit_version"] == VERSION
                seen.add(locator)
                recount[record["dimension"]][record["copyright_status"]] += 1
        assert recount == statuses and sum(sum(v.values()) for v in recount.values()) == locator_count
        os.replace(temporary, destination / "paragraphs.jsonl.gz")
        result = dict(year=year, status="PASS", rows=len(keys), articles=article_count, paragraphs=locator_count,
                      source_raw_sha256=expected_raw, source_dataset_version=data.VERSION,
                      source_engine_commit="c25dd495", signature=signature,
                      dimensions={d: dict(v) for d, v in statuses.items()}, reused=bool(reuse),
                      source_legacy_sha256=digest(reuse) if reuse else None,
                      commercial_approved=False, elapsed_seconds=time.monotonic()-started)
        atomic(destination / "summary.json", result)
        atomic(final, dict(signature=signature, artifacts={p: digest(destination / p) for p in ("paragraphs.jsonl.gz", "summary.json")}))
        return result
    finally:
        if original:
            original.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=data.DEFAULT_DIR)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.plan:
        try:
            brightness_batch_complete(args.root / "brightness-impact-annual")
            ready = True
        except (OSError, ValueError, KeyError):
            ready = False
        print(json.dumps({"ready": ready, "scanning_started": False, "years": 77}))
        return
    brightness_batch_complete(args.root / "brightness-impact-annual")
    out = args.root / "copyright-audit-annual"
    out.mkdir(exist_ok=True)
    import msvcrt
    # One copyright scanner owns the cache after P0-07 has completely released it.
    lock = (out / "copyright.lock").open("a+b")
    lock.write(b"0")
    lock.flush()
    lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    fingerprints = policy._fingerprints(*policy._signature(policy._corpus()))
    results = []
    for year in range(1950, 2027):
        if shutil.disk_usage(args.root).free < 15_000_000_000:
            atomic(out / "state.json", {"status": "SPACE STOP", "next_year": year, "completed_years": [r["year"] for r in results]})
            break
        reuse = None
        if year == 1950:
            legacy = args.root / "annual-audit"
            summary = json.loads((legacy / "summary.json").read_text(encoding="utf8"))
            old = json.loads((legacy / "copyright-1950.json").read_text(encoding="utf8"))
            old_script = Path(__file__).with_name("audit_ziwei_years.py")
            old_sha = hashlib.sha256(old_script.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if (summary.get("script_sha256") == old_sha and old.get("version") == "annual-audit-1-7b6525e04b07"
                    and old.get("fingerprint_sha256") == policy.QUOTES_HASH):
                reuse = legacy / "copyright-1950.jsonl.gz"
        atomic(out / "state.json", {"status": "RUNNING", "year": year, "completed_years": [r["year"] for r in results]})
        try:
            result = run_year(args.root, out, year, fingerprints, reuse=reuse)
        except Exception:
            failure = {"year": year, "status": "FAIL", "traceback": traceback.format_exc()}
            atomic(out / f"failure-{year}-{time.time_ns()}.json", failure)
            atomic(out / "state.json", {**failure, "completed_years": [r["year"] for r in results]})
            raise
        results.append(result)
        atomic(args.root / "copyright-audit-77-summary.json", dict(
            status="PASS" if len(results) == 77 else "RUNNING", completed_years=[r["year"] for r in results],
            unscanned_years=[y for y in range(1950, 2027) if y not in {r["year"] for r in results}],
            rows=sum(r["rows"] for r in results), articles=sum(r["articles"] for r in results),
            commercial_approved=False, years=results))
        print(year, result["status"], result["paragraphs"], flush=True)
        write_report(args.root, results)
    if len(results) == 77:
        assert sum(r["rows"] for r in results) == 674976
        assert sum(r["articles"] for r in results) == 8774688
        atomic(out / "state.json", {"status": "COMPLETE", "completed_years": list(range(1950, 2027))})


def write_report(root, results):
    statuses = Counter()
    for result in results:
        for counts in result["dimensions"].values():
            statuses.update(counts)
    done = [r["year"] for r in results]
    lines = ["# P0-08 全年份版权信号审计", "",
             f"已扫描{len(done)}/77年；未完成年度保持隔离。",
             "本报告是自动风险信号筛查，不是法律授权结论。所有段落commercial_approved=false。", "",
             "| 年度 | 记录 | 篇数 | 段落 | 复用旧状态 | 秒 |", "| --- | --- | --- | --- | --- | --- |"]
    for r in results:
        lines.append(f"| {r['year']} | {r['rows']} | {r['articles']} | {r['paragraphs']} | {r['reused']} | {r['elapsed_seconds']:.2f} |")
    lines += ["", "| 信号分类 | 段落数 |", "| --- | --- |"]
    lines += [f"| {s} | {n} |" for s, n in sorted(statuses.items())]
    lines += ["", "无信号候选数量：" + str(statuses["internal_preview_unreviewed"]),
              "风险或授权待核：" + str(sum(n for k, n in statuses.items() if k != "internal_preview_unreviewed")),
              "未扫描年度：" + ", ".join(str(y) for y in range(1950, 2027) if y not in done),
              "每段定位、原文SHA、原因、证据来源和脚本版本见copyright-audit-annual下年度gzip。",
              "无信号仍需人工授权审核；课程、现代整理、引用、版本及来源待核内容不进入内部预览。"]
    target = root / "copyright-audit-77-report.md"
    temporary = target.with_suffix(".pending")
    temporary.write_text("\n\n".join(lines) + "\n", encoding="utf8")
    os.replace(temporary, target)


if __name__ == "__main__":
    main()
