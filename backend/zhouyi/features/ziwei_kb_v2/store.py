"""Owned FTS5 database. Does not connect to business or annual-cache databases."""
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

from .. import ziwei_knowledge as legacy
from . import ontology, parser, sources

APP_ID = 0x5A574B32
VERSION = 'ziwei-kb-v2/1'
ROLES = ['supporting_evidence','qualification','exception','contradiction','historical_reference']


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',',':'))


def identity(*values):
    return hashlib.sha256(encoded(values).encode()).hexdigest()


def signature():
    code = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')}
    return identity(VERSION, legacy.VOLUMES, sources.catalogue(), code, ontology.PATTERN_FILE.read_bytes().hex())


def _schema(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS book(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS edition(id TEXT PRIMARY KEY,book_id TEXT REFERENCES book(id),payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS volume(id TEXT PRIMARY KEY,edition_id TEXT REFERENCES edition(id),payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS chapter(id TEXT PRIMARY KEY,volume_id TEXT REFERENCES volume(id),payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS passage(id TEXT PRIMARY KEY,chapter_id TEXT REFERENCES chapter(id),edition_id TEXT REFERENCES edition(id),volume_id TEXT REFERENCES volume(id),ord INTEGER,kind TEXT,payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS legacy_passage(id TEXT PRIMARY KEY,passage_id TEXT REFERENCES passage(id),payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS entity(id TEXT PRIMARY KEY,kind TEXT,name TEXT,payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS alias(text TEXT,entity_id TEXT REFERENCES entity(id),normalized TEXT,PRIMARY KEY(text,entity_id));
      CREATE TABLE IF NOT EXISTS mention(passage_id TEXT REFERENCES passage(id),entity_id TEXT REFERENCES entity(id),scope TEXT,PRIMARY KEY(passage_id,entity_id));
      CREATE TABLE IF NOT EXISTS relation(id TEXT PRIMARY KEY,subject_id TEXT REFERENCES entity(id),object_id TEXT REFERENCES entity(id),passage_id TEXT REFERENCES passage(id),edition_id TEXT REFERENCES edition(id),kind TEXT,status TEXT,payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS claim(id TEXT PRIMARY KEY,subject_id TEXT REFERENCES entity(id),passage_id TEXT REFERENCES passage(id),edition_id TEXT REFERENCES edition(id),payload TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS rule_evidence(rule_id TEXT,passage_id TEXT REFERENCES passage(id),role TEXT,status TEXT,payload TEXT NOT NULL,PRIMARY KEY(rule_id,passage_id));
      CREATE INDEX IF NOT EXISTS mention_entity ON mention(entity_id,passage_id);
      CREATE INDEX IF NOT EXISTS chapter_order ON passage(chapter_id,ord);
      CREATE VIRTUAL TABLE IF NOT EXISTS passage_fts USING fts5(passage_id UNINDEXED,body,title,tags);
    ''')


def insert_relation(db, value):
    # A catalogue URL or fabricated text cannot stand in for a verified transcription.
    row = db.execute('SELECT edition_id,payload FROM passage WHERE id=?',(value['source_passage_id'],)).fetchone()
    if row is None or row[0] != value['source_edition_id']:
        raise ValueError('Unknown passage or edition')
    passage = json.loads(row[1])
    if not value['evidence_text'] or value['evidence_text'] not in passage['original_text']:
        raise ValueError('Evidence is not a literal source slice')
    if value['extraction_method'].startswith('automatic') and value['verification_status'] != 'candidate':
        raise ValueError('Automatic relations must remain candidate')
    db.execute('INSERT INTO relation VALUES(?,?,?,?,?,?,?,?)',(
        value['relation_id'],value['subject_entity_id'],value['object_entity_id'],value['source_passage_id'],
        value['source_edition_id'],value['relation_type'],value['verification_status'],encoded(value)))


def build(db, token):
    _schema(db)
    db.execute('BEGIN IMMEDIATE')
    prior = db.execute("SELECT value FROM meta WHERE key='signature'").fetchone()
    if prior:
        if prior[0] != token: raise ValueError('Index version mismatch; build a new independent index')
        db.commit(); return
    books, editions = sources.catalogue()
    editions[0]['sha256'] = identity(legacy.VOLUMES)
    editions[0]['sha256_scope'] = 'manifest_of_fixed_volume_hashes'
    for b in books: db.execute('INSERT INTO book VALUES(?,?)',(b['book_id'],encoded(b)))
    for e in editions: db.execute('INSERT INTO edition VALUES(?,?,?)',(e['edition_id'],e['book_id'],encoded(e)))
    terms = ontology.entities()
    by_name = {e['canonical_name']:e for e in terms}
    alias_terms = [(ontology.normalize(a), e) for e in terms for a in e['aliases']]
    normalized_aliases = {e['entity_id']: {a for a,x in alias_terms if x['entity_id']==e['entity_id']} for e in terms}
    for e in terms:
        db.execute('INSERT INTO entity VALUES(?,?,?,?)',(e['entity_id'],e['entity_type'],e['canonical_name'],encoded(e)))
        for a in e['aliases']:db.execute('INSERT INTO alias VALUES(?,?,?)',(a,e['entity_id'],ontology.normalize(a)))
    diffs, all_passages = [], []
    for v in sources.volumes():
        file = legacy.DATA / v['original_filename']
        raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != v['sha256']:raise ValueError('Fixed source SHA-256 mismatch')
        text = raw.decode('utf8')
        chapters, passages, old, unmatched = parser.parse(text,v['volume_number'],v['revision_id'])
        if unmatched:raise ValueError('Unmapped legacy paragraph IDs: '+str(unmatched))
        db.execute('INSERT INTO volume VALUES(?,?,?)',(v['volume_id'],v['edition_id'],encoded(v)))
        chapter_map = {c['chapter_id']:c for c in chapters}
        for c in chapters:db.execute('INSERT INTO chapter VALUES(?,?,?)',(c['chapter_id'],v['volume_id'],encoded(c)))
        old_by_id = {o['paragraph_id']:o for o in old}
        for p in passages:
            p['normalized_text'] = ontology.normalize(p['display_text'])
            p['chapter_title'] = chapter_map[p['chapter_id']]['chapter_title']
            p['volume'] = v['volume_number'];p['source_revision'] = v['revision_id']
            p['book_id']='quanshu';p['book_title']='紫微斗数全书';p['edition']=editions[0]['edition_title']
            p['source']=p['source_locator']['url'];p['license']=editions[0]['license'];p['license_url']=editions[0]['license_url']
            p['source_id']=p['passage_id'];p['paragraph_id']=p['passage_id'];p['document_id']=v['volume_id']
            body, title = p['normalized_text'], ontology.normalize(p['chapter_title'])
            inherited=set()
            for old_id in p['legacy_paragraph_ids']:
                previous=old_by_id[old_id]
                inherited.update(previous['star_tags']+previous['palace_tags']+previous['pattern_tags']+previous['sihua_tags'])
            found=[]
            for e in terms:
                if e['entity_type']=='brightness':continue
                aliases=normalized_aliases[e['entity_id']]
                scope=('body' if any(a in body for a in aliases) else 'chapter' if any(a in title for a in aliases)
                       else 'legacy_automatic_tag' if e['canonical_name'] in inherited else None)
                if scope:found.append({**e,'match_scope':scope})
            p['entities']=found
            for kind,key in [('star','star_tags'),('palace','palace_tags'),('pattern','pattern_tags'),('sihua','sihua_tags')]:
                p[key]=[e['canonical_name'] for e in found if e['entity_type']==kind]
            db.execute('INSERT INTO passage VALUES(?,?,?,?,?,?,?)',(p['passage_id'],p['chapter_id'],p['edition_id'],p['volume_id'],p['paragraph_order'],p['block_type'],encoded(p)))
            for old_id in p['legacy_paragraph_ids']:
                db.execute('INSERT INTO legacy_passage VALUES(?,?,?)',(old_id,p['passage_id'],encoded(old_by_id[old_id])))
            for e in found: db.execute('INSERT INTO mention VALUES(?,?,?)',(p['passage_id'],e['entity_id'],e['match_scope']))
            tags=' '.join(e['canonical_name'] for e in found)
            db.execute('INSERT INTO passage_fts VALUES(?,?,?,?)',(p['passage_id'],legacy.fts_tokens(body),legacy.fts_tokens(title),legacy.fts_tokens(tags)))
            if p['block_type'] in ('prose','poem'):
                for e in found:
                    if e['match_scope']!='body':continue
                    claim=dict(claim_id='claim-'+identity(p['passage_id'],e['entity_id'])[:22],subject_entity_id=e['entity_id'],
                        claim_text=p['display_text'],scope='historical_passage_only_not_modern_prediction',source_passage_id=p['passage_id'],
                        edition_id=p['edition_id'],school='unconfirmed',claim_type='source_view_candidate',verification_status='candidate')
                    db.execute('INSERT INTO claim VALUES(?,?,?,?,?)',(claim['claim_id'],e['entity_id'],p['passage_id'],p['edition_id'],encoded(claim)))
                seen=set()
                for clause in re.split(r'[。！？；\n]',p['original_text']):
                    norm=ontology.normalize(clause)
                    relevant=[e for e in terms if any(a in norm for a in normalized_aliases[e['entity_id']])]
                    stars=[e for e in relevant if e['entity_type']=='star']
                    objects=[e for e in relevant if e['entity_type'] in ('palace','sihua','pattern') or
                             (e['entity_type']=='brightness' and re.search(r'入庙|庙旺|落陷|失陷|旺地|平地|闲地|得地|利益', norm))]
                    pairs=[(a,b,'brightness_statement' if b['entity_type']=='brightness' else 'textual_statement_candidate') for a in stars for b in objects]
                    if re.search('同|会|拱|照|夹|合',norm):
                        pairs += [(a,b,'star_configuration_candidate') for i,a in enumerate(stars) for b in stars[i+1:]]
                    palaces=[e for e in relevant if e['entity_type']=='palace']
                    transforms=[e for e in relevant if e['entity_type']=='sihua']
                    positions=[e for e in relevant if e['entity_type']=='geometry']
                    patterns=[e for e in relevant if e['entity_type']=='pattern']
                    if re.search('对|会|拱|照|同|三合|关联',norm):
                        pairs += [(a,b,'palace_association_candidate') for i,a in enumerate(palaces) for b in palaces[i+1:]]
                    pairs += [(a,b,'transformation_palace_candidate') for a in transforms for b in palaces]
                    pairs += [(a,b,'geometry_statement_candidate') for a in stars+palaces for b in positions]
                    pairs += [(a,b,'pattern_condition_candidate') for a in patterns for b in stars+palaces+transforms]
                    for a,b,kind in pairs:
                        pair=(a['entity_id'],b['entity_id'],kind)
                        if pair in seen:continue
                        seen.add(pair)
                        value=dict(relation_id='rel-'+identity(p['passage_id'],pair)[:22],subject_entity_id=a['entity_id'],
                            relation_type=kind,object_entity_id=b['entity_id'],source_passage_id=p['passage_id'],source_edition_id=p['edition_id'],
                            evidence_text=clause,extraction_method='automatic_clause_keywords',verification_status='candidate',
                            verification_scope='textual_link_not_asserted_astrological_effect')
                        insert_relation(db,value)
            for e in found:
                if e['entity_type']!='pattern' or p['block_type'] not in ('prose','poem'):continue
                rule='zw-'+hashlib.sha256(e['canonical_name'].encode()).hexdigest()[:16]
                value=dict(rule_id=rule,rule_name=e['canonical_name'],source_passage_id=p['passage_id'],source_edition_id=p['edition_id'],
                           evidence_role='historical_reference',verification_status='candidate',extraction_method='automatic_name_or_legacy_tag',
                           rule_conditions_unchanged=True)
                db.execute('INSERT INTO rule_evidence VALUES(?,?,?,?,?)',(rule,p['passage_id'],'historical_reference','candidate',encoded(value)))
        all_passages+=passages
        diffs.append(dict(volume=v['volume_number'],legacy_units=len(old),legacy_ids_mapped=sum(len(p['legacy_paragraph_ids']) for p in passages),
                          heading_nodes=len(chapters),legacy_nonempty_chapters=len({o['chapter_id'] for o in old}),
                          blocks=len(passages),block_types=dict(Counter(p['block_type'] for p in passages)),unmatched=unmatched))
    # Independently selected literal statements checked against the pinned source.
    for subject,obj,quote in [('太阳','文昌','太陽會文昌於官祿'),('太阴','文曲','太陰會文曲於妻宮')]:
        p=next(x for x in all_passages if quote in x['original_text'])
        value=dict(relation_id='review-'+identity(p['passage_id'],quote)[:22],subject_entity_id=by_name[subject]['entity_id'],
            relation_type='historical_literal_configuration',object_entity_id=by_name[obj]['entity_id'],source_passage_id=p['passage_id'],
            source_edition_id=p['edition_id'],evidence_text=quote,extraction_method='codex_literal_source_review',verification_status='verified',
            verification_scope='literal_historical_statement_only',reviewer='Codex source comparison; not human authorization or modern efficacy review')
        insert_relation(db,value)
    assert db.execute('SELECT count(*) FROM legacy_passage').fetchone()[0]==2034
    db.execute('INSERT INTO meta VALUES(?,?)',('parser_difference',encoded(diffs)))
    db.execute('INSERT INTO meta VALUES(?,?)',('signature',token))
    db.commit()


@contextmanager
def index():
    token=signature()
    default=Path(__file__).resolve().parents[5]/'ziwei-kb-v2-local'/f'index-{token[:16]}.sqlite'
    path=Path(os.getenv('ZIWEI_KB_V2_DB') or default)
    # Explicitly refuse the known business and annual-cache database locations.
    if '.zhouyi-v4-cache' in path.parts or path.name in ('zhouyi.db','test.db','offsets-v1.sqlite3'):
        raise legacy.KnowledgeUnavailable('KB-V2 requires an independent owned index')
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path,timeout=20)
    try:
        app=db.execute('PRAGMA application_id').fetchone()[0]
        tables=db.execute("SELECT count(*) FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone()[0]
        if app not in (0,APP_ID) or (app==0 and tables):raise ValueError('Refuse foreign database')
        if app==0:db.execute(f'PRAGMA application_id={APP_ID}')
        db.execute('PRAGMA foreign_keys=ON')
        prior=db.execute("SELECT name FROM sqlite_master WHERE name='meta'").fetchone()
        ready=db.execute("SELECT value FROM meta WHERE key='signature'").fetchone() if prior else None
        if ready:
            if ready[0]!=token:raise ValueError('Stale index; choose a new independent database')
        else:build(db,token)
        yield db
    except (ValueError, OSError, sqlite3.Error) as exc:
        db.rollback()
        raise legacy.KnowledgeUnavailable('KB-V2 independent index unavailable') from exc
    finally:db.close()
