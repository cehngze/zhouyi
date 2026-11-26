"""年度审计恢复与完整集合检查，输入使用测试目录小文件。"""
from datetime import date
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[2] / "scripts" / "audit_ziwei_years.py"
spec = importlib.util.spec_from_file_location("annual", MODULE)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AnnualAuditTests(unittest.TestCase):
    def test_complete_year_and_resume_then_missing_combination(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            out=root/"results"
            out.mkdir()
            cache=root/".zhouyi-v4-cache"
            cache.mkdir()
            raw=root/"year-1990.jsonl"
            with raw.open("wb") as stream:
                for n in range(365):
                    day=date.fromordinal(date(1990,1,1).toordinal()+n)
                    for h in range(12):
                        for g in ("male","female"):
                            row=dict(y=1990,m=day.month,d=day.day,h=h,g=g,k=f"{day}-{h}-{g}",ms="",t="test",c={d:"x" for d in audit.policy.DIMENSIONS})
                            stream.write((json.dumps(row)+"\n").encode())
            db=sqlite3.connect(cache/"offsets-v1.sqlite3")
            db.execute("CREATE TABLE annual(year INTEGER,name TEXT,owned INTEGER)")
            db.execute("INSERT INTO annual VALUES (1990,'year-1990.jsonl',0)")
            db.commit()
            db.close()
            item=dict(year=1990,charts=8760,rawBytes=raw.stat().st_size,sha256="test")
            with patch.object(audit.data,"manifest",return_value={1990:item}), patch.object(audit.data,"digest",return_value="test"), patch.object(audit.data,"_read"), patch.object(audit.subprocess,"run") as zstd:
                zstd.return_value.returncode=0
                result=audit.audit_year(root,out,1990)
                self.assertEqual(result["status"],"PASS")
                zstd.reset_mock()
                self.assertEqual(audit.audit_year(root,out,1990)["status"],"PASS")
                zstd.assert_not_called()
                (out/"structure-1990.json").unlink()
                rows=raw.read_bytes().splitlines(keepends=True)
                raw.write_bytes(b"".join(rows[1:]))
                result=audit.audit_year(root,out,1990)
                self.assertEqual(result["status"],"FAIL")
                self.assertEqual(result["missing_combinations"],1)
