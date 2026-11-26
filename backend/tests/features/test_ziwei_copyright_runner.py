"""A complete synthetic 365-day year through the real Zstd/LRU/receipt pipeline."""
from datetime import date, timedelta
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[2] / "scripts" / "audit_ziwei_copyright77.py"
spec = importlib.util.spec_from_file_location("copyright_runner_full", path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class CopyrightRunnerTests(unittest.TestCase):
    def test_complete_fixture_year_readback_resume_and_tamper_rejection(self):
        zstd = Path(os.getenv("ZIWEI_ZSTD_PATH") or r"E:\software\Anaconda\Library\bin\zstd.exe")
        if not zstd.is_file():
            self.skipTest("需要既有Zstd；不安装依赖")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            parts = []
            for offset in range(365):
                solar = date(1950, 1, 1) + timedelta(days=offset)
                for hour in range(12):
                    for gender in ("male", "female"):
                        parts.append(json.dumps({"k": f"{solar.isoformat()}-{hour}-{gender}",
                            "y": 1950, "m": solar.month, "d": solar.day, "h": hour, "g": gender,
                            "ms": "测试星", "t": "fixture", "c": {d: "普通合成测试段落\n\n课程引用测试" for d in runner.policy.DIMENSIONS}},
                            ensure_ascii=False) + "\n")
            raw = "".join(parts).encode("utf8")
            archive = root / "year-1950.jsonl.zst"
            archive.write_bytes(subprocess.run([str(zstd), "-q", "-c"], input=raw, stdout=subprocess.PIPE, check=True).stdout)
            annual = root / "annual-audit"
            annual.mkdir()
            (annual / "structure-1950.json").write_text(json.dumps({"raw_sha256": hashlib.sha256(raw).hexdigest()}))
            output = root / "copyright-audit-annual"
            output.mkdir()
            manifest = {1950: {"year": 1950, "charts": 8760, "rawBytes": len(raw), "sha256": runner.digest(archive)}}
            with patch.object(runner.data, "manifest", return_value=manifest):
                result = runner.run_year(root, output, 1950, set())
                self.assertEqual((result["rows"], result["articles"], result["paragraphs"]), (8760, 113880, 227760))
                self.assertTrue(all(v == {"internal_preview_unreviewed": 8760, "course_quarantine": 8760}
                                    for v in result["dimensions"].values()))
                complete = output / "1950/complete.json"
                before = complete.read_bytes(), complete.stat().st_mtime_ns
                self.assertEqual(runner.run_year(root, output, 1950, set()), result)
                self.assertEqual((complete.read_bytes(), complete.stat().st_mtime_ns), before)
                locators = output / "1950/paragraphs.jsonl.gz"
                locators.write_bytes(b"tampered")
                with self.assertRaises(AssertionError):
                    runner.run_year(root, output, 1950, set())
                self.assertEqual(complete.read_bytes(), before[0])
                self.assertEqual(locators.read_bytes(), b"tampered")


if __name__ == "__main__":
    unittest.main()
