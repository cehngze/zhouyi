"""Test process only: synthetic review data, real loader/API/engine/browser.

Never reads the production cache, .env, provider credentials or annual interpretation files.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess

import dotenv
dotenv.load_dotenv = lambda *a, **kw: False

from zhouyi.features import ziwei_dataset as data
from zhouyi.features.ziwei_annual_access import DIMENSIONS, META, SCHEMA, NOTICE

root = Path(os.environ["ZIWEI_TEST_FIXTURE_DIR"])
root.mkdir(parents=True, exist_ok=True)
births, charts = [], {}
texts = {d: [f"内部准入合成验证段落：{d}，仅用于本地测试。", "亮度A隔离样本", "亮度B隔离样本",
             "亮度C隔离样本", "课程风险隔离样本", "原文哈希不匹配隔离样本"] for d in DIMENSIONS}
for hour in range(12):
    for gender in ("male", "female"):
        key = f"1990-05-15-{hour}-{gender}"
        row = dict(k=key, y=1990, m=5, d=15, h=hour, g=gender, ms=None, t="test-fixture",
                   c={d: "\n\n".join(texts[d]) for d in DIMENSIONS})
        births.append(row)
        charts[key] = {}
        for dim in DIMENSIONS:
            items = []
            for number, text in enumerate(texts[dim], 1):
                locator = dict(k=key, dimension=dim, number=number, text_sha256=hashlib.sha256(text.encode()).hexdigest())
                copyright_locator = {**locator}
                if number == 6:
                    copyright_locator["text_sha256"] = "0" * 64
                status = "course_quarantine" if number == 5 else "internal_preview_unreviewed"
                items.append({"brightness": {**locator, "class": {2: "A", 3: "B", 4: "C"}.get(number, "D"),
                                             "route": "candidate", "audit_version": "fixture-brightness/1"},
                              "copyright": {**copyright_locator, "status": status,
                                            "reasons": [status] if number == 5 else [],
                                            "evidence_sources": ["synthetic_fixture_not_real_year_approval"],
                                            "audit_version": "fixture-rights/1"}})
            charts[key][dim] = items
raw = ("\n".join(json.dumps(row, ensure_ascii=False) for row in births) + "\n").encode()
archive = root / "year-1990.jsonl.zst"
zstd = os.getenv("ZIWEI_ZSTD_PATH", r"E:\software\Anaconda\Library\bin\zstd.exe")
archive.write_bytes(subprocess.run([zstd, "-q", "-c"], input=raw, stdout=subprocess.PIPE, check=True).stdout)
entries = {1990: dict(year=1990, charts=24, rawBytes=len(raw), sha256=data.digest(archive))}
original_manifest = data.manifest
data.manifest = lambda folder: entries if Path(folder).resolve() == root.resolve() else original_manifest(folder)
data.RAW_1990 = hashlib.sha256(raw).hexdigest()
data.RELEASE = "https://example.invalid/local-e2e-fixture"
original_lookup = data.lookup_chart


def fixture_lookup(chart, school=None):
    result = original_lookup(chart, school)
    result["attribution"] = "本机E2E合成审核夹具；非真实年度审计通过"
    return result


data.lookup_chart = fixture_lookup
entry = dict(year=1990, source_dataset_version="v4.0-13d", source_engine_commit="c25dd495",
             source_sha256=hashlib.sha256(raw).hexdigest(), brightness_audit_version="fixture-brightness/1",
             copyright_audit_version="fixture-rights/1", completed=True,
             internal_preview_status="approved_internal_preview", commercial_approved=False,
             source="https://example.invalid/local-e2e-fixture", license="Synthetic test-only content")


def save(name, value):
    content = json.dumps(value, ensure_ascii=False).encode()
    (root / name).write_bytes(content)
    return dict(path=name, sha256=hashlib.sha256(content).hexdigest())


for kind in ("brightness", "copyright"):
    ref = save(kind + ".json", {**{k: entry[k] for k in META}, "kind": kind, "completed": True})
    entry[kind + "_audit"] = ref
    entry[kind + "_audit_sha256"] = ref["sha256"]
entry["shards"] = {"fixture": save("shard.json", {"schema": SCHEMA, **{k: entry[k] for k in META}, "charts": charts})}
entry["index"] = {key: "fixture" for key in charts}
ref = save("registry.json", {"schema": SCHEMA, "years": {"1990": entry}})
os.environ["ZIWEI_DATASET_DIR"] = str(root)
os.environ["ZIWEI_REVIEW_REGISTRY_FILE"] = ref["path"]
os.environ["ZIWEI_REVIEW_REGISTRY_SHA256"] = ref["sha256"]
