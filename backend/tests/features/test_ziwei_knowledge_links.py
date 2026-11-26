"""Actual fixed-edition text and FTS, isolated SQLite; no annual data reads."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zhouyi.features import ziwei_knowledge as kb
from zhouyi.features import ziwei_knowledge_links as links


class KnowledgeLinksTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {"ZIWEI_KNOWLEDGE_DB": str(Path(tmp.name) / "kb.sqlite")})
        env.start()
        self.addCleanup(env.stop)

    def test_thirteen_topics_have_true_source_and_required_metadata(self):
        for query in "紫微星 天机星 天府星 夫妻宫 官禄宫 财帛宫 化禄 化权 化科 化忌 杀破狼 机月同梁 府相朝垣".split():
            with self.subTest(query=query):
                result = links._sources(query, 3)
                self.assertTrue(result)
                for row in result:
                    original = links._canonical()[row["source_id"]]
                    self.assertEqual(row["original_text"], original["original_text"])
                    self.assertTrue(all(k in row for k in links.FIELDS))
                    self.assertEqual(row["verification_status"], "fixed_revision_verified")
                    self.assertIn("oldid=", row["source"])

    def test_palace_auxiliary_natal_sihua_and_san_fang_match_snapshot(self):
        chart = {"palaces": [{"branch": i, "name": kb.PALACES[i], "stars": []} for i in range(12)]}
        chart["palaces"][0]["stars"] = [{"name": "紫微", "type": "major", "siHua": "权"},
                                            {"name": "左辅", "type": "lucky"}]
        chart["detectedPatterns"] = [{"name": "府相朝垣", "palaces": ["命宫"],
                                        "conditions": {"required": ["保持原条件"]}}]
        result = links.palace_knowledge(chart, 0)
        self.assertEqual(result["stars"], chart["palaces"][0]["stars"])
        self.assertEqual([p["branch"] for p in result["san_fang_si_zheng"]], [0, 4, 8, 6])
        self.assertEqual(result["natal_sihua"], [{"star": "紫微", "sihua": "化权", "kind": "natal"}])
        self.assertIn("左辅", [r["query"] for r in result["links"]])
        self.assertEqual(result["patterns"], chart["detectedPatterns"])

    def test_missing_evidence_is_not_invented_and_spoofed_source_rejected(self):
        self.assertEqual(links._sources("不存在的原文", 2), [])
        with patch.object(kb, "search_knowledge", return_value={"results": [{"source_id": "fabricated", "original_text": "假文"}]}):
            self.assertEqual(links._sources("紫微", 2), [])
        chart = {"palaces": [{"branch": i, "name": "不存在的宫", "stars": []} for i in range(12)]}
        result = links.palace_knowledge(chart, 0)
        self.assertEqual(result["links"][0]["message"], "未检索到对应依据")

    def test_incomplete_chart_rejected(self):
        with self.assertRaises(ValueError):
            links.palace_knowledge({"palaces": []}, 0)


if __name__ == "__main__":
    unittest.main()
