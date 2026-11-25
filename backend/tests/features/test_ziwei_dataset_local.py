"""只读遍历真实的 1990 年偏移索引与对应 JSONL；缺少外部构建产物时跳过。"""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import unittest

from zhouyi.features import ziwei_dataset as dataset


class TestIndexed1990(unittest.TestCase):
    def test_every_verified_key_and_dimension(self):
        root = dataset.dataset_dir()
        index = root / ".zhouyi-v4-cache" / "offsets-v1.sqlite3"
        if not index.is_file() or not (root / "year-1990.jsonl").is_file():
            self.skipTest("需要已建索引的外部 1990 年验证数据")
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            spans = db.execute("SELECT k,start,length,checksum FROM offsets WHERE year=1990 ORDER BY start")
            count = offset = 0
            with (root / "year-1990.jsonl").open("rb") as raw:
                for key, start, length, expected in spans:
                    self.assertEqual(start, offset)
                    raw.seek(start)
                    buf = raw.read(length)
                    self.assertEqual(sha256(buf).digest(), expected)
                    row = json.loads(buf)
                    self.assertEqual(key, row["k"])
                    b = dict(zip(("year", "month", "day", "hour", "gender"), [row[s] for s in "ymdhg"]))
                    self.assertEqual(dataset.birth_key(b), key)
                    self.assertEqual(set(row["c"]), set(dataset.DIMENSIONS))
                    self.assertTrue(all(isinstance(value,str) and value.strip() for value in row["c"].values()))
                    count += 1
                    offset += length
                self.assertEqual(raw.read(1), b"")
            self.assertEqual(count, 8760)
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT k) FROM offsets WHERE year=1990").fetchone()[0], count)
            self.assertEqual(dataset.digest(root / "year-1990.jsonl"), dataset.RAW_1990)

