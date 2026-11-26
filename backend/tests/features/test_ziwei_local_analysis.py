"""无 AI 的宫位事实、来源筛选和检索回归。"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from zhouyi.features import ziwei_knowledge as kb
from zhouyi.features.ziwei_rules import analyze_rules


class LocalAnalysisTests(unittest.TestCase):
    def test_thirty_eight_queries_and_edition_filter(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"ZIWEI_KNOWLEDGE_DB":str(Path(folder)/"kb.sqlite")}):
            queries = "紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军 左辅 右弼 文昌 文曲 禄存 天马 命宫 兄弟宫 夫妻宫 子女宫 财帛宫 疾厄宫 迁移宫 官禄宫 田宅宫 福德宫 父母宫 化禄 化权 化科 化忌 杀破狼 机月同梁 府相朝垣".split()
            for q in queries:
                found = kb.search_knowledge(q)
                self.assertEqual(found["status"], "found", q)
                for p in found["results"]:
                    raw = (kb.DATA / f"quanshu-{p['source_revision']}.wiki").read_text(encoding="utf8")
                    self.assertIn(p["original_text"], raw.replace("{{YL|嘉靖庚戌}}", "嘉靖庚戌"))
                    self.assertEqual(p["verification_status"], "fixed_revision_verified")
                    self.assertIn(p["source_revision"], p["edition"])
                hit = found["results"][0]
                context = kb.knowledge_context(hit["source_id"])
                self.assertIn(hit["source_id"], [r["source_id"] for r in context["paragraphs"]])
            both = kb.search_knowledge("紫微 天府", star="天府", edition="7913704")["results"]
            self.assertTrue(both)
            self.assertTrue(all(p["source_revision"] == "7913704" and "天府" in p["star_tags"] for p in both))
            self.assertTrue(kb.search_knowledge("紫微", star="紫微星")["results"])
            self.assertTrue(kb.search_knowledge("夫妻", palace="妻宫")["results"])
            hua = kb.search_knowledge("化禄", sihua="化禄")["results"]
            self.assertTrue(hua)
            self.assertTrue(all("化禄" in p["sihua_tags"] for p in hua))
            self.assertEqual(kb.search_knowledge("紫微", edition="不存在")["results"], [])
            self.assertEqual(kb.search_knowledge("量子隧穿")["results"], [])

    def test_twelve_palaces_projection_keeps_native_facts(self):
        root = Path(__file__).resolve().parents[3]
        code = "import {calculate} from './server.ts';console.log(JSON.stringify(calculate({year:1990,month:5,day:15,hour:10,gender:'male'})));"
        chart = json.loads(subprocess.check_output(["node","--import","tsx","--input-type=module","-e",code],
                                                  cwd=root/"services"/"ziwei",encoding="utf8"))
        result = analyze_rules(chart)
        self.assertEqual(len(result["palace_analysis"]), 12)
        self.assertEqual(len(result["star_facts"]), sum(len(p["stars"]) for p in chart["palaces"]))
        for p in result["palace_analysis"]:
            original = next(x for x in chart["palaces"] if x["branch"] == p["branch"])
            self.assertEqual(p["stars"], original["stars"])
            self.assertEqual([x["branch"] for x in p["san_fang"]], [(p["branch"]+o)%12 for o in (0,4,8,6)])
            self.assertEqual(p["is_ming"], p["branch"] == chart["mingGongBranch"])
            self.assertEqual(p["is_shen"], p["branch"] == chart["shenGongBranch"])
        for hua in result["si_hua"]:
            native = next(p for p in chart["palaces"] if p["branch"]==hua["branch"])
            self.assertTrue(any(s["name"]==hua["star"] and s.get("siHua")==hua["si_hua"] for s in native["stars"]))
            self.assertEqual(hua["source_stem"], "甲乙丙丁戊己庚辛壬癸"[chart["lunarInfo"]["yearStem"]])
