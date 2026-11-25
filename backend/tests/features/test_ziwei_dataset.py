"""v4 数据查询回归。小型本地压缩包验证真实解压、LRU 和权限隔离。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from zhouyi.features import ziwei_dataset as ds
from zhouyi.features import ziwei_dataset_policy as policy


def chart(year, **kw):
    birth = dict(year=year, month=1, day=1, hour=0, gender="male")
    birth.update(kw)
    return {"birthInfo": birth}


class TestDataset(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        self.years = {}
        stack.enter_context(patch.object(ds, "dataset_dir", return_value=self.root))
        stack.enter_context(patch.object(ds, "manifest", return_value=self.years))

    def fixture(self, y):
        record = dict(k=f"{y}-01-01-0-male", y=y, m=1, d=1, h=0, g="male",
                      c={d: "内部预览正文" for d in policy.DIMENSIONS})
        raw = (json.dumps(record, ensure_ascii=False) + "\n").encode()
        archive = self.root / f"year-{y}.jsonl.zst"
        program = Path(os.getenv("ZIWEI_ZSTD_PATH") or r"E:\software\Anaconda\Library\bin\zstd.exe")
        if not program.is_file():
            self.skipTest("需要本机 zstd 命令")
        compressed = subprocess.run([str(program), "-q", "-c"], input=raw, stdout=subprocess.PIPE, check=True)
        archive.write_bytes(compressed.stdout)
        self.years[y] = dict(year=y, charts=1, rawBytes=len(raw), sha256=ds.digest(archive))
        return raw

    def test_lru_and_pinned_user_files(self):
        raw = self.fixture(1991)
        self.fixture(1992)
        pinned = self.fixture(1990)
        (self.root / "year-1990.jsonl").write_bytes(pinned)
        cache = self.root / ".zhouyi-v4-cache"
        cache.mkdir()
        personal = cache / "owned-this-is-mine.jsonl"
        personal.write_bytes(b"user file")
        with patch.object(ds, "LIMIT", len(raw)), patch.object(ds, "RAW_1990", ds.sha256(pinned).hexdigest()):
            for y in [1991, 1990, 1992, 1991]:
                self.assertEqual(ds.lookup_chart(chart(y))["status"], "found")
        with closing(sqlite3.connect(cache / "offsets-v1.sqlite3")) as db:
            self.assertEqual(set(db.execute("SELECT year FROM annual")), {(1990,), (1991,)})
        self.assertEqual((self.root / "year-1990.jsonl").read_bytes(), pinned)
        self.assertEqual(personal.read_bytes(), b"user file")
        self.assertEqual(len(list(cache.glob("owned-*.jsonl"))), 2)
        self.assertEqual(len(list(self.root.glob("*.zst"))), 3)

    def test_exact_key_and_concurrency(self):
        self.fixture(1991)
        with ThreadPoolExecutor(max_workers=3) as pool:
            values = list(pool.map(ds.lookup_chart, [chart(1991)] * 3))
        self.assertTrue(all(v["status"] == "found" for v in values))
        out = values[0]
        self.assertEqual(out["match_status"], "reference_school_mismatch")
        self.assertEqual(len(out["dimensions"]), 13)
        for dim in out["dimensions"].values():
            self.assertEqual(dim["paragraphs"], [])
            self.assertEqual(sum(dim["withheld"].values()), 1)
        unknown = chart(1991)
        unknown.update(unknown_time=True, time_assumption="zi-hour")
        self.assertTrue(ds.lookup_chart(unknown, {"brightnessSchool":"XD2"})["unknown_time"])
        self.assertEqual(ds.lookup_chart(chart(1991, hour=1))["status"], "not_found")
        self.assertEqual(ds.lookup_chart(chart(1949))["status"], "out_of_range")
        self.assertEqual(ds.lookup_chart({"hour":0, "year":1991})["status"], "invalid_chart")

    def test_missing_corrupt_and_unpack_failure(self):
        self.fixture(1992)
        archive = self.root / "year-1992.jsonl.zst"
        archive.write_bytes(b"damaged")
        self.assertEqual(ds.lookup_chart(chart(1992))["status"], "integrity_error")
        self.years[1992]["sha256"] = ds.digest(archive)
        self.assertEqual(ds.lookup_chart(chart(1992))["status"], "decompression_failed")
        self.assertEqual(list((self.root / ".zhouyi-v4-cache").glob("owned-*.jsonl")), [])
        archive.unlink()
        self.assertEqual(ds.lookup_chart(chart(1992))["status"], "dataset_missing")

    def test_rights_and_brightness_independent(self):
        fp = {"这是仅用于回归验证的某个连续十六个汉字样本"[:16]}
        self.assertEqual(policy._rights("文字" + next(iter(fp)), fp), "course_fingerprint")
        self.assertEqual(policy._rights("研究资料待核", fp), "rights_review")
        self.assertEqual(policy._rights("原文「一个短句」", fp), "quotation_review")
        self.assertEqual(policy._rights("普通说明", None), "license_audit_unavailable")
        self.assertIsNone(policy._rights("普通说明", set()))
        paragraphs = ["课程", "甲", "乙", "丙", "丁", "戊"]
        profile = {"profiles":[{"affected":x, "route":route} for x,route in
                               [("D","candidate"),("A","block"),("B","review"),("C","research")]],
                   "variants":[[0,0],[1,1],[2,2],[3,3],[4,0],[5,0]],
                   "textSha256":[ds.sha256(text.encode()).hexdigest() for text in paragraphs]}
        profile["textSha256"][-1] = "mismatch"
        ids = [list(range(6)) for _ in policy.DIMENSIONS]
        row = {"y":1990,"k":"1990-01-01-0-male", "c":{k:"\n\n".join(paragraphs) for k in policy.DIMENSIONS}}
        with patch.object(policy,"_audit",return_value=(profile,{row["k"]:ids})), \
             patch.object(policy,"_signature",return_value=()), patch.object(policy,"_fingerprints",return_value=set()), \
             patch.object(policy,"_simplified",side_effect=lambda text:text):
            dims, _, _ = policy.filter_dimensions(self.root, row)
        first = dims["overview"]
        self.assertEqual([p["number"] for p in first["paragraphs"]], [5])
        self.assertEqual(set(first["withheld"]), {"brightness_A","brightness_B","brightness_C","brightness_unknown","course_quarantine"})
        self.assertNotIn("课程", json.dumps(dims, ensure_ascii=False))

