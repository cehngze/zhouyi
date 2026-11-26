"""Verified annual review reader. No dataset cache, network, database or AI access.

This is a standalone adapter until the running P0-07 input snapshot is released.
The registry digest is supplied by a trusted deployment configuration, never by a request.
"""
from datetime import date
import gzip
import hashlib
import hmac
import json
from pathlib import Path
import re
import os

from .ziwei_dataset_policy import BLANK, DIMENSIONS

SCHEMA = "ziwei-annual-access/1"
NOTICE = "本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。"
SOURCE_VERSION = "v4.0-13d"
SOURCE_ENGINE = "c25dd495"
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
META = ("year", "source_dataset_version", "source_engine_commit", "source_sha256",
        "brightness_audit_version", "copyright_audit_version")


class AuditUnavailable(ValueError):
    """A missing or inconsistent review is a denial, never a fallback to raw text."""


def split_paragraphs(text):
    if not isinstance(text, str):
        raise AuditUnavailable("invalid_source_text")
    return [p.strip() for p in BLANK.split(text.replace("\r\n", "\n")) if p.strip()]


class AnnualAccess:
    def __init__(self, root, registry_path, registry_sha256):
        self.root = Path(root).resolve()
        self.registry = registry_path
        self.digest = registry_sha256

    def _read(self, relative, expected):
        if not isinstance(relative, str) or Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise AuditUnavailable("audit_path_invalid")
        path = (self.root / relative).resolve(strict=True)
        if not path.is_relative_to(self.root) or not isinstance(expected, str) or not DIGEST.fullmatch(expected):
            raise AuditUnavailable("audit_reference_invalid")
        raw = path.read_bytes()
        if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected):
            raise AuditUnavailable("audit_sha256_mismatch")
        if path.suffix == ".gz":
            raw = gzip.decompress(raw)
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise AuditUnavailable("audit_schema_invalid")
        return value

    def _reference(self, ref):
        return self._read(ref["path"], ref["sha256"])

    def _year(self, year, key):
        registry = self._read(self.registry, self.digest)
        if registry.get("schema") != SCHEMA:
            raise AuditUnavailable("registry_version_mismatch")
        entry = registry["years"][str(year)]
        if (entry["year"] != year or entry["completed"] is not True
                or entry["internal_preview_status"] != "approved_internal_preview"
                or entry["commercial_approved"] is not False):
            raise AuditUnavailable("year_not_approved_for_internal_preview")
        if (entry["source_dataset_version"] != SOURCE_VERSION
                or entry["source_engine_commit"] != SOURCE_ENGINE
                or not DIGEST.fullmatch(entry["source_sha256"])):
            raise AuditUnavailable("source_version_mismatch")
        if not all(entry.get(k) for k in ("source", "license", "brightness_audit_version", "copyright_audit_version")):
            raise AuditUnavailable("source_or_review_metadata_missing")
        for kind in ("brightness", "copyright"):
            ref = entry[kind + "_audit"]
            if entry[kind + "_audit_sha256"] != ref["sha256"]:
                raise AuditUnavailable("audit_digest_reference_mismatch")
            review = self._reference(ref)
            if review.get("completed") is not True or review.get("kind") != kind:
                raise AuditUnavailable("audit_incomplete")
            if any(review.get(k) != entry[k] for k in META):
                raise AuditUnavailable("audit_version_mismatch")
        shard = self._reference(entry["shards"][entry["index"][key]])
        if shard.get("schema") != SCHEMA or any(shard.get(k) != entry[k] for k in META):
            raise AuditUnavailable("shard_version_mismatch")
        records = shard["charts"][key]
        if shard.get("encoding") == "admission-table/1":
            expanded = {}
            for dim in DIMENSIONS:
                expanded[dim] = []
                for number, vid in enumerate(records[dim], 1):
                    if type(vid) is not int or vid < 0:
                        raise AuditUnavailable("invalid_variant_id")
                    tid, pid = shard["variants"][vid]
                    if type(tid) is not int or type(pid) is not int or min(tid, pid) < 0:
                        raise AuditUnavailable("invalid_evidence_id")
                    profile = shard["profiles"][pid]
                    locator = {"k": key, "dimension": dim, "number": number,
                               "text_sha256": shard["text_sha256"][tid]}
                    expanded[dim].append({
                        "brightness": {**locator, "class": profile["brightness_class"],
                                       "route": profile["route"], "audit_version": entry["brightness_audit_version"]},
                        "copyright": {**locator, "status": profile["copyright_status"],
                                      "reasons": profile["reasons"], "evidence_sources": profile["evidence_sources"],
                                      "audit_version": entry["copyright_audit_version"]}})
            records = expanded
        return entry, records

    @staticmethod
    def _decision(item, key, dim, number, text, entry):
        digest = hashlib.sha256(text.encode("utf8")).hexdigest()
        for kind in ("brightness", "copyright"):
            evidence = item[kind]
            if (evidence.get("k"), evidence.get("dimension"), evidence.get("number"), evidence.get("text_sha256")) != (key, dim, number, digest):
                return "locator_mismatch", "unknown", "unknown"
            if evidence.get("audit_version") != entry[kind + "_audit_version"]:
                return "paragraph_audit_version_mismatch", "unknown", "unknown"
        brightness, rights = item["brightness"], item["copyright"]
        level = brightness.get("class", "unknown")
        status = rights.get("status", "unknown")
        level = level if isinstance(level, str) else "unknown"
        status = status if isinstance(status, str) else "unknown"
        if level != "D":
            return "brightness_" + (level if level in ("A", "B", "C") else "unknown"), level, status
        if brightness.get("route") != "candidate":
            return "brightness_route_not_candidate", level, status
        if status != "internal_preview_unreviewed":
            return "copyright_" + status, level, status
        sources = rights.get("evidence_sources")
        if (rights.get("reasons") != [] or not isinstance(sources, list) or not sources
                or not all(isinstance(s, str) and s.strip() for s in sources)):
            return "copyright_evidence_incomplete", level, status
        return None, level, status

    def filter_row(self, row):
        entry = records = None
        failure = "review_unavailable"
        try:
            year = row["y"]
            solar = date(year, row["m"], row["d"])
            if (type(year) is not int or not 1950 <= year <= 2026
                    or type(row["h"]) is not int or not 0 <= row["h"] <= 11
                    or row["g"] not in ("male", "female")
                    or row["k"] != f"{solar.isoformat()}-{row['h']}-{row['g']}"):
                raise AuditUnavailable("birth_key_mismatch")
            entry, records = self._year(year, row["k"])
        except AuditUnavailable as exc:
            failure = str(exc)
        except (OSError, EOFError, ValueError, KeyError, IndexError, TypeError):
            failure = "review_unavailable"
        output = {}
        for dim in DIMENSIONS:
            shown, withheld, locators, counts = [], {}, [], {}
            try:
                paragraphs = split_paragraphs(row["c"][dim])
            except (AuditUnavailable, KeyError, TypeError):
                paragraphs = []
                withheld["invalid_source_text"] = 1
            items = records.get(dim, []) if isinstance(records, dict) else []
            for number, text in enumerate(paragraphs, 1):
                level = rights = "unknown"
                reason = failure
                if entry is not None and len(items) == len(paragraphs):
                    try:
                        reason, level, rights = self._decision(items[number - 1], row["k"], dim, number, text, entry)
                    except (ValueError, KeyError, IndexError, TypeError):
                        reason = "paragraph_evidence_invalid"
                elif entry is not None:
                    reason = "paragraph_count_mismatch"
                counts[level] = counts.get(level, 0) + 1
                if reason:
                    withheld[reason] = withheld.get(reason, 0) + 1
                    locators.append({"number": number, "brightness_class": level,
                                     "license_status": rights, "reason": reason})
                else:
                    shown.append({"number": number, "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                                  "brightness_class": "D", "license_status": rights,
                                  "internal_preview_eligible": True, "commercial_approved": False})
            output[dim] = {"paragraphs": shown, "withheld": withheld, "withheld_paragraphs": locators,
                           "brightness_counts": counts, "total_paragraphs": len(paragraphs)}
        return {"dimensions": output, "status": "audited_internal_preview" if entry else "year_unassessed",
                "year": row.get("y"), "commercial_approved": False, "notice": NOTICE,
                "warnings": [NOTICE] + ([failure] if entry is None else [])}


def filter_dimensions(root, row):
    """Production bridge. Missing trusted registry always quarantines all years."""
    registry = os.getenv("ZIWEI_REVIEW_REGISTRY_FILE", "annual-review-registry.json")
    expected = os.getenv("ZIWEI_REVIEW_REGISTRY_SHA256", "")
    result = AnnualAccess(root, registry, expected).filter_row(row)
    return result["dimensions"], result["status"], result["warnings"]
