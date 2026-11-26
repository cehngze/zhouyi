"""Build a separate candidate graph using the unchanged KB-V2 source index."""
import argparse
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_kb_v21 import service

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',required=True,type=Path);parser.add_argument('--base-db',required=True,type=Path)
    parser.add_argument('--report',required=True,type=Path);args=parser.parse_args()
    os.environ['ZIWEI_KB_V21_DB']=str(args.db.resolve());os.environ['ZIWEI_KB_V2_DB']=str(args.base_db.resolve())
    result=service.catalogue();args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result['stats'],ensure_ascii=False))
