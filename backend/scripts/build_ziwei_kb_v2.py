"""Build an independent KB-V2 index; preserve the legacy index and fixed sources."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_kb_v2 import service


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    os.environ['ZIWEI_KB_V2_DB']=str(args.db.resolve())
    report=service.catalogue()
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report['stats'],ensure_ascii=False))


if __name__=='__main__':main()
