"""The existing rights rules plus auditable locators. No model, cache or database access."""
from functools import lru_cache
import hashlib

from . import ziwei_dataset_policy as policy

VERSION = "copyright-locators/2"


def make_features(fingerprints):
    @lru_cache(maxsize=65536)
    def features(raw):
        normalized = policy._simplified(raw)
        heading = policy.MARKDOWN_HEADING.match(normalized)
        return (len(heading[1]) if heading else None,
                bool(heading and policy.COURSE_SECTION.search(normalized)),
                policy._rights(normalized, fingerprints) or "internal_preview_unreviewed",
                hashlib.sha256(raw.encode("utf8")).hexdigest())
    return features


def paragraphs(row, features, *, evidence_source, script_version=VERSION):
    for dimension in policy.DIMENSIONS:
        section = None
        parts = [p.strip() for p in policy.BLANK.split(row["c"][dimension].replace("\r\n", "\n")) if p.strip()]
        for number, raw in enumerate(parts, 1):
            depth, starts_course, status, digest = features(raw)
            if depth:
                if section and depth <= section:
                    section = None
                if starts_course:
                    section = depth
            if section:
                status = "course_section"
            yield {"k": row["k"], "dimension": dimension, "number": number, "text_sha256": digest,
                   "copyright_status": status,
                   "reasons": [] if status == "internal_preview_unreviewed" else [status],
                   "evidence_sources": [evidence_source], "audit_version": script_version,
                   "commercial_approved": False}


def brightness_batch_complete(root):
    """Refuse a stale RUNNING state or a summary that merely lists 77 years."""
    import json
    from pathlib import Path
    root = Path(root)
    proof = json.loads((root / "final-protection.json").read_text(encoding="utf8"))
    summary_path = root / "brightness-impact-77-summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf8"))
    if (proof.get("status") != "PASS" or proof.get("execution_complete") is not True
            or proof.get("completed_years") != list(range(1950, 2027))
            or summary.get("execution_status") != "COMPLETE"
            or summary.get("completed_year_count") != 77
            or summary.get("rows") != 674976 or summary.get("articles") != 8774688
            or hashlib.sha256(summary_path.read_bytes()).hexdigest() != proof.get("summary_sha256")):
        raise ValueError("P0-07尚未完整核验，禁止启动P0-08")
    return proof
