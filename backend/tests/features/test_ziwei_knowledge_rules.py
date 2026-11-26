"""覆盖固定底本检索、原文回溯、隔离边界及规则到命盘事实的投影。"""
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from zhouyi.features import ziwei_knowledge as kb
from zhouyi.features.ziwei_rules import analyze_rules


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = str(Path(folder.name) / "knowledge.sqlite")
        setting = patch.dict(os.environ, {"ZIWEI_KNOWLEDGE_DB": self.db_path})
        setting.start()
        self.addCleanup(setting.stop)

    def test_ten_queries_cite_real_source_and_roundtrip_to_chapter(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(kb.search_knowledge, "紫微星 天机星 夫妻宫 官禄宫 财帛宫 化禄 化权 杀破狼 机月同梁 府相朝垣".split()))
        canonical = {p["source_id"]: p for p in kb.source_rows()}
        for found in result:
            self.assertEqual(found["status"], "found")
            for item in found["results"]:
                self.assertIn("oldid=" + kb.VOLUMES[item["volume"]][0] + "#", item["source"])
                self.assertEqual(item["original_text"], canonical[item["source_id"]]["original_text"])
                self.assertEqual(item["book_title"], "紫微斗数全书")
            hit = found["results"][0]
            chapter = kb.knowledge_context(hit["source_id"])
            self.assertEqual(chapter["chapter_title"], hit["chapter_title"])
            self.assertEqual([p["source_id"] for p in chapter["paragraphs"]],
                             [key for key, p in canonical.items() if p["chapter_id"] == hit["chapter_id"]])
        with closing(sqlite3.connect(self.db_path)) as db:
            self.assertEqual(db.execute("select count(*) from zw_passage").fetchone()[0], len(canonical))
            books = [json.loads(a[0]) for a in db.execute("select audit from zw_classics_editions")]
            self.assertEqual(sorted(len(b["paragraphs"]) for b in books), [17, 29, 29])
            self.assertTrue(all("original_text" not in r for book in books for r in book["paragraphs"]))

    def test_combined_queries_filters_alias_and_no_results(self):
        rows = kb.search_knowledge("紫微 天府", star="天府", limit=2)["results"]
        self.assertTrue(rows)
        self.assertLessEqual(len(rows), 2)
        self.assertTrue(all("天府" in r["star_tags"] for r in rows))
        self.assertEqual(kb.search_knowledge("府相朝垣", pattern="不存在")["results"], [])
        self.assertEqual(kb.search_knowledge("量子隧穿")["status"], "no_results")
        self.assertEqual(kb.search_knowledge('""')["results"], [])
        self.assertIsNone(kb.knowledge_context("qj-3-1"))
        self.assertEqual(kb.search_knowledge("倪师")["results"], [])

    def test_report_unavailable_and_substring_fallback(self):
        class WithoutFTS(sqlite3.Connection):
            def execute(self, sql, *args):
                if sql.startswith("CREATE VIRTUAL TABLE"):
                    raise sqlite3.OperationalError("no such module: fts5")
                return super().execute(sql, *args)
        connect = sqlite3.connect
        with patch.object(kb.sqlite3, "connect", side_effect=lambda *a, **kw: connect(*a, factory=WithoutFTS, **kw)):
            found = kb.search_knowledge("府相朝垣")
            self.assertEqual(found["engine"], "sqlite-substring")
            self.assertTrue(found["results"])
        with patch.dict(os.environ, {"ZIWEI_KNOWLEDGE_DB": str(Path(self.db_path).parent)}):
            with self.assertRaises(kb.KnowledgeUnavailable):
                kb.search_knowledge("天机")


class RulesTests(unittest.TestCase):
    def test_rule_is_linked_to_birth_facts_and_engine_snapshot(self):
        palaces = [dict(branch=i, stem=i % 10, name=f"宫{i}", stars=[]) for i in range(12)]
        palaces[6]["stars"] = [{"type": "major", "name": "天机", "siHua": "权"}]
        pattern = dict(name="示例", level="good", palaces=["宫6"], source="测试规则",
                       conditions=dict(required=["三方四正会天机"], bonus=["天机化权"]))
        chart = dict(palaces=palaces, mingGongBranch=0, shenGongBranch=9,
                     detectedPatterns=[pattern], currentAge=27, lunarInfo={"lunarYear": 2000},
                     currentDaXianIndex=-1, daXians=[])
        result = analyze_rules(chart)
        rule = result["rules"][0]
        self.assertEqual(rule["conditions"]["bonus"], ["天机化权"])
        self.assertEqual(rule["conditions"]["breaking"], [])
        palace = next(p for p in rule["matched_facts"] if p["branch"] == 6)
        self.assertEqual(palace["stars"][0]["siHua"], "权")
        self.assertEqual(result["san_fang_branches"], [0, 4, 8, 6])
        self.assertIsNone(result["current_da_xian"])
        self.assertEqual(result["current_liu_nian"]["year"], 2026)
        self.assertEqual(result["current_liu_nian"]["gan_zhi"], "丙午")


if __name__ == "__main__":
    unittest.main()
