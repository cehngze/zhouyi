"""Independent read-only validation of all sidecar links and immutable old IDs."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_kb_v21 import engine,native
from zhouyi.features.ziwei_kb_v2 import store as bs
from verify_ziwei_kb_v2 import verify as verify_base


def verify(path,base_path):
    before=hashlib.sha256(base_path.read_bytes()).hexdigest()
    base_result=verify_base(base_path)
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    old=sqlite3.connect(base_path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        assert db.execute('PRAGMA application_id').fetchone()[0]==engine.APP_ID
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute("SELECT value FROM meta WHERE key='signature'").fetchone()[0]==native.signature()
        passages={p['passage_id']:p for (raw,) in old.execute('SELECT payload FROM passage') for p in [json.loads(raw)]}
        baseline={r['relation_id']:r for (raw,) in old.execute('SELECT payload FROM relation') for r in [json.loads(raw)]}
        references=0;projected=set();types=Counter();statuses=Counter();profiles=Counter()
        def check(ref):
            nonlocal references
            p=passages[ref['source_passage_id']]
            for key,target in [('source_edition_id','edition_id'),('original_sha256','original_sha256'),('source','source'),('license','license')]:assert ref[key]==p[target]
            assert not ref.get('evidence_text') or ref['evidence_text'] in p['original_text']
            assert ref['extraction_status']=='candidate' and ref['human_verification']=='unverified'
            references+=1
        for (raw,) in db.execute('SELECT payload FROM knowledge_relation'):
            row=json.loads(raw);types[row['relation_type']]+=1;statuses[row['status']]+=1
            assert row['relation_type'] in ('text_candidate','source_reference','alias_mapping')
            assert row['status'] in ('candidate','source_linked') and row['human_verification']=='unverified'
            if row.get('source_reference'):check(row['source_reference'])
            if row.get('legacy_relation_id'):
                prior=baseline[row['legacy_relation_id']];projected.add(prior['relation_id'])
                assert row['legacy_verification_status']==prior['verification_status']
                assert row['source_reference']['evidence_text']==prior['evidence_text']
            if row.get('native_mapping'):assert row['native_mapping'] in native.snapshot()['transformations']
        assert projected==set(baseline)
        for (raw,) in db.execute('SELECT payload FROM profile'):
            p=json.loads(raw);profiles[p['profile_kind']]+=1
            assert p['extraction_status']=='candidate' and p['human_verification']=='unverified'
            for r in p['references']:check(r)
            for f in p.get('fields',{}).values():
                for r in f['candidates']:check(r)
                values={r['value'] for r in f['candidates']}
                assert f['value']==(next(iter(values)) if len(values)==1 else None)
        assert dict(profiles)==dict(star=14,palace=12,sihua=4,pattern=44)
        after=hashlib.sha256(base_path.read_bytes()).hexdigest();assert before==after
        return dict(status='PASS',scope='source_locator_and_candidate_integrity_not_fate_or_commercial_authorization',
            static_relations=sum(types.values()),relation_types=dict(types),relation_statuses=dict(statuses),
            profiles=dict(profiles),source_references_checked=references,legacy_relations_preserved=len(projected),
            human_verified_relations=0,base_readback=base_result,base_file_unchanged=True,
            index_signature=native.signature(),index_file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    finally:db.close();old.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True,type=Path)
    p.add_argument('--base-db',required=True,type=Path);p.add_argument('--report',required=True,type=Path);args=p.parse_args()
    os.environ['ZIWEI_KB_V2_DB']=str(args.base_db.resolve());result=verify(args.db,args.base_db)
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result,ensure_ascii=False))
