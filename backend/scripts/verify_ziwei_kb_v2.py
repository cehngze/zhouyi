"""Independent, read-only verification of every KB passage and evidence locator."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zhouyi.features import ziwei_knowledge as legacy
from zhouyi.features.ziwei_kb_v2 import sources,store


def digest(text):return hashlib.sha256(text.encode('utf8')).hexdigest()


def verify(path):
    raw={}
    for revision,wanted in legacy.VOLUMES.values():
        value=(legacy.DATA/f'quanshu-{revision}.wiki').read_bytes()
        assert hashlib.sha256(value).hexdigest()==wanted
        raw[revision]=value.decode('utf8')
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        assert db.execute('PRAGMA application_id').fetchone()[0]==store.APP_ID
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        assert db.execute("SELECT value FROM meta WHERE key='signature'").fetchone()[0]==store.signature()
        passages={p['passage_id']:p for (encoded,) in db.execute('SELECT payload FROM passage') for p in [json.loads(encoded)]}
        for p in passages.values():
            loc=p['source_locator'];text=raw[p['source_revision']][loc['char_start']:loc['char_end']]
            assert p['original_text']==text and digest(text)==p['original_sha256']
            assert p['edition_id']==sources.EDITION
        old={p['paragraph_id']:p for p in legacy.source_rows()}
        mapped=0
        for ident,pid,payload in db.execute('SELECT id,passage_id,payload FROM legacy_passage'):
            assert json.loads(payload)==old[ident]
            p=passages[pid]
            match=next(x for x in p['legacy_locators'] if x['paragraph_id']==ident)
            assert p['display_text'][match['display_char_start']:match['display_char_end']].strip()==old[ident]['original_text']
            assert match['original_line_sha256']==digest(old[ident]['original_text'])
            mapped+=1
        assert mapped==len(old)==2034
        statuses=Counter();relations=0
        for (payload,) in db.execute('SELECT payload FROM relation'):
            r=json.loads(payload);p=passages[r['source_passage_id']]
            assert r['source_edition_id']==p['edition_id'] and r['evidence_text'] in p['original_text']
            assert p['block_type'] in ('prose','poem')
            if r['extraction_method'].startswith('automatic'):assert r['verification_status']=='candidate'
            if r['verification_status']=='verified':assert r['verification_scope']=='literal_historical_statement_only'
            statuses[r['verification_status']]+=1;relations+=1
        claims=0
        for (payload,) in db.execute('SELECT payload FROM claim'):
            c=json.loads(payload);p=passages[c['source_passage_id']]
            assert c['edition_id']==p['edition_id'] and c['claim_text']==p['display_text']
            assert c['verification_status']=='candidate' and c['school']=='unconfirmed'
            claims+=1
        rules=0
        for (payload,) in db.execute('SELECT payload FROM rule_evidence'):
            r=json.loads(payload);p=passages[r['source_passage_id']]
            assert r['source_edition_id']==p['edition_id'] and r['evidence_role'] in store.ROLES
            assert r['verification_status']=='candidate' and r['rule_conditions_unchanged'] is True
            assert r['rule_id']=='zw-'+digest(r['rule_name'])[:16]
            rules+=1
        return dict(status='PASS',source_files_verified=3,source_passage_slices_verified=len(passages),
            original_legacy_units_verified=mapped,relation_evidence_verified=relations,relation_statuses=dict(statuses),
            historical_claims_verified=claims,rule_locators_verified=rules,foreign_key_errors=0,
            human_verified_relations=0,verification_scope='source_and_locator_integrity_not_modern_efficacy_or_authorization',
            index_signature=store.signature(),index_file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    finally:db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--db',required=True,type=Path);parser.add_argument('--report',type=Path)
    args=parser.parse_args();result=verify(args.db)
    if args.report:args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
