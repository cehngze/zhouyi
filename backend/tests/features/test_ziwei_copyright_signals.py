"""Small fixtures exercise original normalization, fingerprints and section continuity."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zhouyi.features import ziwei_copyright_audit as audit


class CopyrightSignalsTests(unittest.TestCase):
    def test_statuses_and_section_end_preserve_original_text_hash(self):
        fingerprint = "一二三四五六七八九十甲乙丙丁戊己"
        texts = ["倪老师课程", fingerprint, "出处待核", "紫微斗数全书", "「引文」", "普通叙述",
                 "## 课程", "续段", "### 子节", "继续", "## 普通章节", "另一段"]
        row = {"k": "1950-01-01-0-male", "c": {d: "\n\n".join(texts) for d in audit.policy.DIMENSIONS}}
        features = audit.make_features({fingerprint})
        records = list(audit.paragraphs(row, features, evidence_source="fixture-corpus"))
        first = records[:len(texts)]
        self.assertEqual([r["copyright_status"] for r in first[:6]],
                         ["course_quarantine", "course_fingerprint", "rights_review", "classic_edition_review",
                          "quotation_review", "internal_preview_unreviewed"])
        self.assertEqual([r["copyright_status"] for r in first[6:10]], ["course_section"] * 4)
        self.assertEqual(first[-1]["copyright_status"], "internal_preview_unreviewed")
        for raw, record in zip(texts, first):
            self.assertEqual(record["text_sha256"], hashlib.sha256(raw.encode()).hexdigest())
            self.assertEqual(record["evidence_sources"], ["fixture-corpus"])
            self.assertFalse(record["commercial_approved"])

    def test_same_text_can_have_different_section_status(self):
        row = {"k": "1950-01-01-0-male", "c": {d: "## 课程\n\n甲乙\n\n## 正文\n\n甲乙" for d in audit.policy.DIMENSIONS}}
        records = list(audit.paragraphs(row, audit.make_features(set()), evidence_source="test"))[:4]
        self.assertEqual(records[1]["text_sha256"], records[3]["text_sha256"])
        self.assertEqual(records[1]["copyright_status"], "course_section")
        self.assertEqual(records[3]["copyright_status"], "internal_preview_unreviewed")

    def test_incomplete_brightness_cannot_launch_copyright(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "final-protection.json").write_text(json.dumps({"status": "PASS", "execution_complete": False}))
            (p / "brightness-impact-77-summary.json").write_text(json.dumps({"completed_year_count": 77}))
            with self.assertRaisesRegex(ValueError, "禁止启动"):
                audit.brightness_batch_complete(p)

    def test_traditional_normalization_and_exact_sixteen_character_fingerprint(self):
        sample = "一二三四五六七八九十甲乙丙丁戊己"
        features = audit.make_features({sample})
        self.assertEqual(features("此处有" + sample)[2], "course_fingerprint")
        self.assertEqual(features(sample[:-1])[2], "internal_preview_unreviewed")
        self.assertEqual(features("天紀")[2], "course_quarantine")

    def test_retry_preserves_failed_artifacts(self):
        path = Path(__file__).resolve().parents[2] / "scripts" / "audit_ziwei_copyright77.py"
        spec = importlib.util.spec_from_file_location("copyright_runner", path)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "1950"
            destination.mkdir()
            (destination / "paragraphs.pending").write_bytes(b"failed-evidence")
            runner.preserve_incomplete(destination)
            kept = list(Path(folder).glob("1950-incomplete-*"))
            self.assertEqual(len(kept), 1)
            self.assertEqual((kept[0] / "paragraphs.pending").read_bytes(), b"failed-evidence")
            self.assertEqual(list(destination.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
