"""End-to-end metadata join, using a one-chart test corpus, not a real annual scan."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zhouyi.features.ziwei_annual_access import AnnualAccess, DIMENSIONS, SCHEMA

path = Path(__file__).resolve().parents[2] / "scripts" / "build_ziwei_admission_registry.py"
spec = importlib.util.spec_from_file_location("admission_builder", path)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class BuilderTests(unittest.TestCase):
    def fixture(self, root, corrupt=False):
        key = "1956-01-01-0-male"
        raw = ["测试候选", "测试亮度隔离"]
        hashes = [hashlib.sha256(t.encode()).hexdigest() for t in raw]
        payload = {"profiles": [{"affected": "D", "route": "candidate"}, {"affected": "C", "route": "research"}],
                   "variants": [[0, 0], [1, 1]], "textSha256": hashes,
                   "charts": [{"k": key, "paragraphs": [[0, 1] for _ in DIMENSIONS]}]}
        bdir = root / "brightness-impact-annual/1956"
        cdir = root / "copyright-audit-annual/1956"
        bdir.mkdir(parents=True)
        cdir.mkdir(parents=True)
        def write(path, value):
            path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf8")
            return builder.data.digest(path)
        bpath = bdir / "audit-1956-00000.json.gz"
        bpath.write_bytes(gzip.compress(json.dumps(payload).encode()))
        bsha = write(bdir / "summary.json", {"verification_status": "PASS", "rows": 1, "paragraphs": 26,
            "rules_sha256": "b" * 64, "source": {"raw_sha256": "a" * 64, "archive_sha256": "c" * 64}})
        write(bdir / "complete.json", {"summary_sha256": bsha,
            "artifact_proof": {str(bpath): {"sha256": builder.data.digest(bpath)}}})
        loc = cdir / "paragraphs.jsonl.gz"
        with gzip.open(loc, "wt", encoding="utf8") as f:
            for dim in DIMENSIONS:
                for i in range(2):
                    f.write(json.dumps({"k": key, "dimension": dim, "number": i + (2 if corrupt else 1),
                        "text_sha256": hashes[i], "audit_version": "copyright-locators/2",
                        "copyright_status": "internal_preview_unreviewed", "reasons": [],
                        "evidence_sources": ["test_only_corpus"], "commercial_approved": False}) + "\n")
        csha = write(cdir / "summary.json", {"status": "PASS", "rows": 1, "paragraphs": 26,
            "source_raw_sha256": "a" * 64, "signature": {"version": "copyright-locators/2", "archive_sha256": "c" * 64}})
        write(cdir / "complete.json", {"artifacts": {"summary.json": csha, "paragraphs.jsonl.gz": builder.data.digest(loc)}})
        return {"k": key, "y": 1956, "m": 1, "d": 1, "h": 0, "g": "male",
                "c": {d: "\n\n".join(raw) for d in DIMENSIONS}}

    def test_compiled_shards_roundtrip_and_pending_acceptance_is_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = self.fixture(root)
            with patch.object(builder.data, "manifest", return_value={1956: {"charts": 1, "sha256": "c" * 64}}):
                entry = builder.build_year(root, root / "release", 1956, approve=True)
            ref = builder.save(root, root / "registry.json", {"schema": SCHEMA, "years": {"1956": entry}})
            result = AnnualAccess(root, ref["path"], ref["sha256"]).filter_row(row)
            self.assertEqual(entry["candidate_paragraphs"], 13)
            self.assertEqual(entry["held_paragraphs"], 13)
            for value in result["dimensions"].values():
                self.assertEqual([p["text"] for p in value["paragraphs"]], ["测试候选"])
                self.assertEqual(value["withheld"]["brightness_C"], 1)
            entry["internal_preview_status"] = "pending_independent_acceptance"
            ref = builder.save(root, root / "pending.json", {"schema": SCHEMA, "years": {"1956": entry}})
            result = AnnualAccess(root, ref["path"], ref["sha256"]).filter_row(row)
            self.assertTrue(all(not d["paragraphs"] for d in result["dimensions"].values()))

    def test_mismatched_copyright_locator_cannot_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root, corrupt=True)
            with patch.object(builder.data, "manifest", return_value={1956: {"charts": 1, "sha256": "c" * 64}}):
                with self.assertRaisesRegex(ValueError, "不匹配"):
                    builder.build_year(root, root / "failed-release", 1956)
            self.assertFalse((root / "failed-release/registry.json").exists())


if __name__ == "__main__":
    unittest.main()
