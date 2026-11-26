"""Sidecar graph: source candidates and private computed chart facts are separate."""
from contextlib import contextmanager
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sqlite3

from ..ziwei_kb_v2 import ontology,service as base,store as bs
from ..ziwei_knowledge import KnowledgeUnavailable
from . import native

APP_ID=0x5A574B33
NOTICE='自动关联，尚未人工核验'
def ident(*values):return bs.identity(*values)[:24]
def encode(value):return bs.encoded(value)


def reference(p,evidence=None):
    return dict(source_passage_id=p['passage_id'],source_edition_id=p['edition_id'],original_sha256=p['original_sha256'],
        book_title=p['book_title'],edition=p['edition'],volume=p['volume'],chapter_id=p['chapter_id'],chapter_title=p['chapter_title'],
        source=p['source'],license=p['license'],license_url=p['license_url'],evidence_text=evidence,
        extraction_status='candidate',human_verification='unverified')


def build(db,token):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
      CREATE TABLE IF NOT EXISTS entity_ref(id TEXT PRIMARY KEY,kind TEXT,name TEXT,payload TEXT);
      CREATE TABLE IF NOT EXISTS profile(id TEXT PRIMARY KEY,kind TEXT,name TEXT,payload TEXT);
      CREATE TABLE IF NOT EXISTS knowledge_relation(id TEXT PRIMARY KEY,relation_type TEXT,status TEXT,subject_id TEXT,object_id TEXT,payload TEXT);
      CREATE INDEX IF NOT EXISTS relation_subject ON knowledge_relation(subject_id);
      CREATE TABLE IF NOT EXISTS chart_relation(owner_id INTEGER,record_id INTEGER,snapshot_sha256 TEXT,id TEXT,relation_type TEXT,status TEXT,payload TEXT,
        PRIMARY KEY(owner_id,record_id,snapshot_sha256,id));
    ''')
    db.execute('BEGIN IMMEDIATE')
    ready=db.execute("SELECT value FROM meta WHERE key='signature'").fetchone()
    if ready:
        if ready[0]!=token:raise ValueError('Sidecar version mismatch')
        db.commit();return
    source=native.snapshot()
    with bs.index() as old:
        entities={x['entity_id']:x for (raw,) in old.execute('SELECT payload FROM entity') for x in [json.loads(raw)]}
        byname={x['canonical_name']:x for x in entities.values()}
        passages={x['passage_id']:base.checked(raw) for (raw,) in old.execute('SELECT payload FROM passage') for x in [json.loads(raw)]}
        mentions=list(old.execute('SELECT passage_id,entity_id,scope FROM mention'))
        related={key:set() for key in entities};legacy_count=0
        for (raw,) in old.execute('SELECT payload FROM relation'):
            legacy=json.loads(raw);a,b=legacy['subject_entity_id'],legacy['object_entity_id'];p=passages[legacy['source_passage_id']]
            edge=dict(relation_id='v21-'+legacy['relation_id'],relation_type='text_candidate',status='candidate',
                subject_entity_id=a,object_entity_id=b,source_reference=reference(p,legacy['evidence_text']),
                extraction_status='candidate',human_verification='unverified',notice=NOTICE,
                legacy_relation_id=legacy['relation_id'],legacy_verification_status=legacy['verification_status'],
                semantic_type=legacy['relation_type'])
            db.execute('INSERT INTO knowledge_relation VALUES(?,?,?,?,?,?)',(edge['relation_id'],'text_candidate','candidate',a,b,encode(edge)))
            related[a].add(b);related[b].add(a)
            legacy_count+=1
        for e in entities.values():db.execute('INSERT INTO entity_ref VALUES(?,?,?,?)',(e['entity_id'],e['entity_type'],e['canonical_name'],encode(e)))
        def term(kind,value):
            key='v21-'+ident(kind,value)
            item=dict(entity_id=key,entity_type=kind,canonical_name=value,extraction_status='candidate',human_verification='unverified')
            db.execute('INSERT OR IGNORE INTO entity_ref VALUES(?,?,?,?)',(key,kind,value,encode(item)))
            return key
        def edge(kind,status,subject,obj,details):
            item=dict(relation_id='v21-'+ident(kind,status,subject,obj,details),relation_type=kind,status=status,
                subject_entity_id=subject,object_entity_id=obj,extraction_status='candidate',human_verification='unverified',notice=NOTICE,**details)
            db.execute('INSERT INTO knowledge_relation VALUES(?,?,?,?,?,?)',(item['relation_id'],kind,status,subject,obj,encode(item)))
        passage_entities={}
        for pid,eid,scope in mentions:
            p=passages[pid]
            passage_entities.setdefault(pid,[]).append((eid,scope))
            edge('source_reference','source_linked',eid,pid,dict(source_reference=reference(p),match_scope=scope,
                semantic_status='reference_link_not_a_verified_interpretation'))
        # These cross-kind links are explicitly only references to shared source blocks.
        # They never assert a favourable/adverse relationship or a fulfilled rule.
        permitted={frozenset(pair) for pair in [('star','palace'),('star','sihua'),('star','pattern'),
            ('palace','sihua'),('palace','pattern'),('sihua','pattern')]}
        for pid,terms in passage_entities.items():
            p=passages[pid]
            if p['block_type'] not in ('prose','poem'):continue
            for (a,sa),(b,sb) in combinations(sorted(terms),2):
                if frozenset((entities[a]['entity_type'],entities[b]['entity_type'])) not in permitted:continue
                edge('text_candidate','candidate',a,b,dict(semantic_type='same_passage_reference',
                    source_reference=reference(p),match_scopes={a:sa,b:sb},
                    semantic_status='co_mention_is_not_a_fate_statement_or_a_fulfilled_rule'))
                related[a].add(b);related[b].add(a)
        for alias,eid,norm in old.execute('SELECT text,entity_id,normalized FROM alias'):
            edge('alias_mapping','source_linked',alias,eid,dict(alias=alias,canonical_name=entities[eid]['canonical_name'],
                source_code=dict(path='backend/zhouyi/features/ziwei_kb_v2/ontology.py',normalized_lf_sha256=hashlib.sha256((Path(ontology.__file__).read_text(encoding='utf8').replace('\r\n','\n')).encode()).hexdigest()),
                semantic_status='search_alias_only'))
        attributes={name:{'elements':[],'historical_systems':[]} for name in source['major_stars']}
        for p in passages.values():
            if p['block_type'] not in ('prose','poem'):continue
            for clause in re.split(r'[。！？；\n]',p['original_text']):
                norm=ontology.normalize(clause)
                for name in source['major_stars']:
                    for field,pattern,kind in [('elements',re.escape(name)+r'[^，。！？；]{0,10}?属([金木水火土]{1,3})','element'),
                                               ('historical_systems',re.escape(name)+r'[^，。！？；]{0,12}?(北斗|南斗|中天)','historical_star_system')]:
                        for match in re.finditer(pattern,norm):
                            # A second star between the subject and attribute makes attribution ambiguous.
                            middle=norm[match.start()+len(name):match.end()-len(match[1])]
                            if any(s!=name and s in middle for s in source['major_stars']):continue
                            value=dict(value=match[1],**reference(p,clause))
                            if value not in attributes[name][field]:attributes[name][field].append(value)
                            edge('text_candidate','candidate',byname[name]['entity_id'],term(kind,match[1]),
                                 dict(semantic_type='explicit_attribute_candidate',attribute=field,value=match[1],source_reference=reference(p,clause)))
        for mapping in source['transformations']:
            edge('source_reference','source_linked',term('stem',mapping['stem']),byname[mapping['star']]['entity_id'],
                dict(native_mapping=mapping,semantic_status='code_lookup_not_a_birth_chart'))
        static_patterns={p['name']:p for p in source['patterns'] if not p['dynamic_name_template']}
        by_entity={key:[] for key in entities}
        for pid,eid,scope in mentions:by_entity[eid].append((pid,scope))
        for e in entities.values():
            kind=e['entity_type'];name=e['canonical_name'];eid=e['entity_id']
            if not ((kind=='star' and name in source['major_stars']) or kind in ('palace','sihua','pattern')):continue
            refs=[dict(**reference(passages[pid]),match_scope=scope) for pid,scope in by_entity[eid]]
            profile=dict(entity=e,profile_kind=kind,extraction_status='candidate',human_verification='unverified',notice=NOTICE,
                basic_terms=dict(entity_type=kind,group_labels=e.get('group_labels',[]),definition=None),
                references=refs,related_entities=[entities[k] for k in sorted(related[eid])],
                relation_scope='literal candidates and same-passage references; no deterministic fate or fulfilled rule assertion',condition_authority='existing_native_engine')
            if kind=='star':
                fields={}
                for key,values in attributes[name].items():
                    distinct=sorted({v['value'] for v in values})
                    fields[key]=dict(value=distinct[0] if len(distinct)==1 else None,candidates=values,extraction_status='candidate')
                group=next(g for g in source['placement_groups'] if name in g['stars'])
                group_id=term('placement_group',group['name'])
                edge('text_candidate','candidate',eid,group_id,dict(semantic_type='source_comment_placement_group',source_code=group['source_code']))
                profile.update(fields=fields,placement_system=group,transformations=[m for m in source['transformations'] if m['star']==name])
            if kind=='sihua':profile['native_mappings']=[m for m in source['transformations'] if m['transformation']==name]
            if kind=='pattern':profile['native_rule']=static_patterns.get(name)
            db.execute('INSERT INTO profile VALUES(?,?,?,?)',(eid,kind,name,encode(profile)))
    db.execute('INSERT INTO meta VALUES(?,?)',('baseline_counts',encode(dict(entities=len(entities),relations=legacy_count))))
    db.execute('INSERT INTO meta VALUES(?,?)',('signature',token));db.commit()


@contextmanager
def index():
    token=native.signature()
    default=Path(__file__).resolve().parents[5]/'ziwei-kb-v21-local'/f'index-{token[:16]}.sqlite'
    path=Path(os.getenv('ZIWEI_KB_V21_DB') or default)
    if '.zhouyi-v4-cache' in path.parts or path.name in ('zhouyi.db','test.db','offsets-v1.sqlite3'):raise KnowledgeUnavailable('Independent KB-V2.1 database required')
    path.parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(path,timeout=20)
    try:
        app=db.execute('PRAGMA application_id').fetchone()[0]
        tables=db.execute("SELECT count(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone()[0]
        if app not in (0,APP_ID) or (app==0 and tables):raise ValueError('Refuse foreign database')
        if app==0:db.execute(f'PRAGMA application_id={APP_ID}')
        ready=db.execute("SELECT name FROM sqlite_master WHERE name='meta'").fetchone()
        row=db.execute("SELECT value FROM meta WHERE key='signature'").fetchone() if ready else None
        if row:
            if row[0]!=token:raise ValueError('Stale sidecar; choose a new file')
        else:build(db,token)
        yield db
    except (ValueError,sqlite3.Error,OSError) as exc:
        db.rollback();raise KnowledgeUnavailable('KB-V2.1 index unavailable') from exc
    finally:db.close()


def metrics(db):
    baseline=json.loads(db.execute("SELECT value FROM meta WHERE key='baseline_counts'").fetchone()[0])
    return dict(base_entities=baseline['entities'],entities=db.execute('SELECT count(*) FROM entity_ref').fetchone()[0],
        profiles=dict(db.execute('SELECT kind,count(*) FROM profile GROUP BY kind')),
        automatic_relations=db.execute('SELECT count(*) FROM knowledge_relation').fetchone()[0],
        relation_types=dict(db.execute('SELECT relation_type,count(*) FROM knowledge_relation GROUP BY relation_type')),
        relation_statuses=dict(db.execute('SELECT status,count(*) FROM knowledge_relation GROUP BY status')),
        legacy_relations_preserved=baseline['relations'],human_verified_relations=0,index_signature=native.signature())


def store_chart(chart,owner_id,record_id):
    # Never persist names, birth data or credentials; private facts cannot enter global relation queries.
    snapshot=bs.identity(chart)
    analysis=base.analyze_rules(chart)
    rows=[]
    for p in analysis['palace_analysis']:
        for s in p['stars']:
            rows.append(dict(relation_type='chart_fact',status='computed',subject=s['name'],predicate='located_in',object=p['name'],branch=p['branch']))
            if s.get('siHua'):rows.append(dict(relation_type='chart_fact',status='computed',subject=s['name'],predicate='natal_transformation',object='化'+s['siHua'],palace=p['name']))
        for relation in p['san_fang']:
            rows.append(dict(relation_type='chart_fact',status='computed',subject=p['name'],predicate=relation['relationship'],object=relation['palace'],branch=relation['branch']))
    for r in analysis['rules']:rows.append(dict(relation_type='rule_result',status='computed',rule=r))
    with index() as db:
        for row in rows:
            value=dict(**row,origin='existing_native_engine',snapshot_sha256=snapshot,human_verification='not_applicable_to_computation')
            key=ident(value)
            db.execute('INSERT OR IGNORE INTO chart_relation VALUES(?,?,?,?,?,?,?)',(owner_id,record_id,snapshot,key,row['relation_type'],'computed',encode(value)))
        db.commit()
    return snapshot,rows
