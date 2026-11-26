"""Join independently completed audits, without reading interpretation text or the LRU.

Creates a new immutable release. Nothing is activated automatically; the printed
registry digest must be pinned in deployment configuration after acceptance.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features import ziwei_dataset as data
from zhouyi.features.ziwei_annual_access import DIMENSIONS, META, SCHEMA


def save(root, path, value):
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
    if path.suffix == ".gz":
        raw = gzip.compress(raw, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise ValueError("禁止覆盖已有准入发行文件")
    temp = path.with_name(path.name + ".pending")
    temp.write_bytes(raw)
    os.replace(temp, path)
    return {"path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(raw).hexdigest()}


def verified(root, path, digest):
    path = Path(path)
    path = (root / path).resolve() if not path.is_absolute() else path.resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("审计引用必须位于数据目录")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("审计摘要不符")
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def brightness_payloads(root, year, receipt):
    files = receipt["artifact_proof"]
    if year == 1990:
        legacy = root / "brightness-impact-1990.json"
        if str(legacy) in files:
            yield verified(root, legacy, files[str(legacy)]["sha256"])
            return
    for file, ref in files.items():
        if Path(file).name.startswith("audit-") and file.endswith(".json.gz"):
            yield verified(root, file, ref["sha256"])


def build_year(root, release, year, *, approve=False):
    bright_dir = root / "brightness-impact-annual" / str(year)
    rights_dir = root / "copyright-audit-annual" / str(year)
    b_receipt = json.loads((bright_dir / "complete.json").read_text(encoding="utf8"))
    c_receipt = json.loads((rights_dir / "complete.json").read_text(encoding="utf8"))
    b = verified(root, bright_dir / "summary.json", b_receipt["summary_sha256"])
    c = verified(root, rights_dir / "summary.json", c_receipt["artifacts"]["summary.json"])
    expected = data.manifest(root)[year]
    if (b.get("verification_status") != "PASS" or c.get("status") != "PASS"
            or b["rows"] != c["rows"] or b["rows"] != expected["charts"]
            or b["source"]["raw_sha256"] != c["source_raw_sha256"]
            or b["source"]["archive_sha256"] != expected["sha256"]
            or c["signature"]["archive_sha256"] != expected["sha256"]):
        raise ValueError("年度覆盖、来源或完成证明不一致")
    locator = rights_dir / "paragraphs.jsonl.gz"
    if data.digest(locator) != c_receipt["artifacts"][locator.name]:
        raise ValueError("版权定位文件摘要不符")
    entry = {"year": year, "brightness_audit_version": "P0-03/1",
             "copyright_audit_version": c["signature"]["version"], "source_dataset_version": data.VERSION,
             "source_engine_commit": "c25dd495", "source_sha256": c["source_raw_sha256"],
             "source": data.RELEASE, "license": "CC BY 4.0 dataset; third-party rights remain independent",
             "completed": True, "commercial_approved": False,
             "internal_preview_status": "approved_internal_preview" if approve else "pending_independent_acceptance",
             "index": {}, "shards": {}}
    meta = {k: entry[k] for k in META}
    for kind, proof in (("brightness", b_receipt), ("copyright", c_receipt)):
        ref = save(root, release / str(year) / f"{kind}.json", {
            **meta, "kind": kind, "completed": True, "input_receipt": proof,
            "brightness_rules_sha256": b["rules_sha256"], "copyright_signature": c["signature"]})
        entry[kind + "_audit"] = ref
        entry[kind + "_audit_sha256"] = ref["sha256"]
    counts = Counter()
    chart_count = 0
    with gzip.open(locator, "rt", encoding="utf8") as rights:
        for payload in brightness_payloads(root, year, b_receipt):
            # Legacy 1990 has one global bank; slices remain bounded on output.
            for begin in range(0, len(payload["charts"]), 240):
                text_ids, profile_ids, variant_ids = {}, {}, {}
                hashes, profiles, variants, charts = [], [], [], {}
                for chart in payload["charts"][begin:begin + 240]:
                    key = chart["k"]
                    if key in entry["index"]:
                        raise ValueError("重复出生键")
                    chart_count += 1
                    charts[key] = {}
                    for di, dim in enumerate(DIMENSIONS):
                        ids = []
                        for number, vid in enumerate(chart["paragraphs"][di], 1):
                            ti, pi = payload["variants"][vid]
                            digest = payload["textSha256"][ti]
                            profile = payload["profiles"][pi]
                            record = json.loads(next(rights))
                            if (record["k"], record["dimension"], record["number"], record["text_sha256"]) != (key, dim, number, digest):
                                raise ValueError("两类审核的四项段落定位不匹配，禁止发行")
                            if record["audit_version"] != entry["copyright_audit_version"] or record["commercial_approved"] is not False:
                                raise ValueError("版权版本或授权标志不符")
                            p = {"brightness_class": profile["affected"], "route": profile["route"],
                                 "copyright_status": record["copyright_status"], "reasons": record["reasons"],
                                 "evidence_sources": record["evidence_sources"]}
                            pk = json.dumps(p, ensure_ascii=False, sort_keys=True)
                            if digest not in text_ids:
                                text_ids[digest] = len(hashes)
                                hashes.append(digest)
                            if pk not in profile_ids:
                                profile_ids[pk] = len(profiles)
                                profiles.append(p)
                            pair = (text_ids[digest], profile_ids[pk])
                            if pair not in variant_ids:
                                variant_ids[pair] = len(variants)
                                variants.append(pair)
                            ids.append(variant_ids[pair])
                            eligible = (p["brightness_class"] == "D" and p["route"] == "candidate"
                                        and p["copyright_status"] == "internal_preview_unreviewed"
                                        and p["reasons"] == [] and bool(p["evidence_sources"]))
                            counts["eligible" if eligible else "held"] += 1
                        charts[key][dim] = ids
                name = str(len(entry["shards"]))
                shard = {"schema": SCHEMA, "encoding": "admission-table/1", **meta,
                         "text_sha256": hashes, "profiles": profiles, "variants": variants, "charts": charts}
                entry["shards"][name] = save(root, release / str(year) / f"shard-{name}.json.gz", shard)
                for key in charts:
                    entry["index"][key] = name
        if rights.read(1):
            raise ValueError("版权定位存在多余段落")
    if chart_count != expected["charts"] or sum(counts.values()) != b["paragraphs"] or b["paragraphs"] != c["paragraphs"]:
        raise ValueError("整年覆盖不完整")
    entry["candidate_paragraphs"] = counts["eligible"]
    entry["held_paragraphs"] = counts["held"]
    return entry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=data.DEFAULT_DIR)
    parser.add_argument("--approve-internal-preview", action="store_true", help="仅在独立验收后使用，不代表商业授权")
    args = parser.parse_args()
    root = args.root.resolve()
    release = root / "admission-releases" / str(time.time_ns())
    entries = {}
    for year in range(1950, 2027):
        if not (root / "brightness-impact-annual" / str(year) / "complete.json").exists() or not (
                root / "copyright-audit-annual" / str(year) / "complete.json").exists():
            entries[str(year)] = {"year": year, "completed": False, "internal_preview_status": "quarantined",
                                  "commercial_approved": False, "reason": "annual_audit_incomplete",
                                  "brightness_audit_version": None, "brightness_audit_sha256": None,
                                  "copyright_audit_version": None, "copyright_audit_sha256": None,
                                  "source_dataset_version": data.VERSION, "source_engine_commit": "c25dd495"}
            continue
        entries[str(year)] = build_year(root, release, year, approve=args.approve_internal_preview)
    ref = save(root, release / "registry.json", {"schema": SCHEMA, "years": entries})
    print(json.dumps({**ref, "completed_years": [int(k) for k, v in entries.items() if v["completed"]],
                      "commercial_approved": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
