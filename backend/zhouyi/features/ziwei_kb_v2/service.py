"""FTS retrieval, reading, source comparison and explicitly qualified links."""
from collections import Counter
import difflib
from functools import lru_cache
import hashlib
import json
import re

from .. import ziwei_knowledge as legacy
from ..ziwei_rules import analyze_rules
from . import ontology, parser, sources, store


@lru_cache(maxsize=6)
def _raw(revision, size, mtime, ctime):
    expected=next(h for r,h in legacy.VOLUMES.values() if r==revision)
    raw=(legacy.DATA/f'quanshu-{revision}.wiki').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Original fixed revision changed')
    return raw.decode('utf8')


def checked(payload):
    p=json.loads(payload) if isinstance(payload,str) else payload
    try:
        revision=p['source_revision']
        if revision not in {r for r,h in legacy.VOLUMES.values()}:raise ValueError('Unknown fixed revision')
        file=legacy.DATA/f'quanshu-{revision}.wiki';st=file.stat()
        raw=_raw(revision,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        loc=p['source_locator'];a,b=loc['char_start'],loc['char_end']
        if not (type(a) is int and type(b) is int and 0<=a<b<=len(raw)):raise ValueError('Bad source slice')
        exact=raw[a:b]
        expected_id=parser.passage_id(p['edition_id'],revision,a,exact)
        url=f'https://zh.wikisource.org/w/index.php?oldid={revision}'
        display=parser.display(exact)
        tagged=re.match(r'\s*<(poem|nowiki)\b[^>]*>',exact,re.I)
        if tagged:display=parser.display(exact[tagged.end():].rsplit('</'+tagged[1]+'>',1)[0])
        if (p['passage_id']!=expected_id or p['original_text']!=exact or p['original_sha256']!=parser.digest(exact)
                or p['display_text']!=display or p['normalized_text']!=ontology.normalize(display)
                or p['edition_id']!=sources.EDITION or p['source']!=url or loc['url']!=url
                or loc['revision_id']!=revision):raise ValueError('Fabricated source or text rejected')
    except (KeyError, ValueError, TypeError, StopIteration, OSError) as exc:
        raise legacy.KnowledgeUnavailable('Passage source verification failed') from exc
    return p


def _resolve(db, name, kind=None):
    if not name:return None
    norm=ontology.normalize(name)
    rows=db.execute('SELECT e.payload FROM alias a JOIN entity e ON e.id=a.entity_id WHERE a.normalized=? ORDER BY e.id',(norm,))
    for (payload,) in rows:
        item=json.loads(payload)
        if kind is None or item['entity_type']==kind:return item
    return None


def catalogue():
    with store.index() as db:
        def rows(table):return [json.loads(x[0]) for x in db.execute(f'SELECT payload FROM {table} ORDER BY rowid')]
        return dict(books=rows('book'),editions=rows('edition'),volumes=rows('volume'),chapters=rows('chapter'),
                    version=store.VERSION,stats=_stats(db),note='catalog_verified不代表已取得影像复用许可或已有全文。')


def _stats(db):
    counts={table:db.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in
            ('book','edition','volume','chapter','passage','legacy_passage','entity','alias','relation','claim','rule_evidence')}
    counts['block_types']=dict(db.execute('SELECT kind,count(*) FROM passage GROUP BY kind'))
    counts['relation_statuses']=dict(db.execute('SELECT status,count(*) FROM relation GROUP BY status'))
    counts['relation_types']=dict(db.execute('SELECT kind,count(*) FROM relation GROUP BY kind'))
    counts['entity_types']=dict(db.execute('SELECT kind,count(*) FROM entity GROUP BY kind'))
    counts['human_verified_relations']=0
    counts['verified_scope']='verified仅指两条历史原句的字面关系核对，不代表现代效力或人工授权。'
    counts['parser_difference']=json.loads(db.execute("SELECT value FROM meta WHERE key='parser_difference'").fetchone()[0])
    counts['index_signature']=db.execute("SELECT value FROM meta WHERE key='signature'").fetchone()[0]
    return counts


def search(query='',limit=12,*,offset=0,phrase=False,include_structural=False,star=None,palace=None,sihua=None,pattern=None,
           book=None,edition=None,volume=None,chapter=None):
    with store.index() as db:
        filters=[]
        for name,kind in ((star,'star'),(palace,'palace'),(sihua,'sihua'),(pattern,'pattern')):
            if not name:continue
            term=_resolve(db,name,kind)
            if not term:return dict(items=[],total=0,status='no_results',version=store.VERSION)
            filters.append(term['entity_id'])
        tokens=re.findall(r'"([^"]+)"|(\S+)',query[:200])
        terms=[]
        for quoted,word in tokens:
            value=quoted or word
            resolved=_resolve(db,value)
            terms.append((ontology.normalize(value),ontology.normalize(resolved['canonical_name']) if resolved else ontology.normalize(value)))
        expressions=[]
        for raw,canonical in terms:
            choices=list(dict.fromkeys(legacy.fts_tokens(t) for t in (raw,canonical) if legacy.fts_tokens(t)))
            if choices:expressions.append('('+' OR '.join('"'+x+'"' for x in choices)+')')
        if terms and len(expressions)!=len(terms):return dict(items=[],total=0,status='no_results',version=store.VERSION)
        if expressions:
            rows=db.execute('SELECT p.payload FROM passage_fts f JOIN passage p ON p.id=f.passage_id WHERE passage_fts MATCH ?',(' AND '.join(expressions),))
        else:rows=db.execute('SELECT payload FROM passage ORDER BY rowid')
        ranked=[]
        for (payload,) in rows:
            p=checked(payload)
            if not include_structural and p['block_type'] not in ('prose','poem'):continue
            if book=='gusuifu':
                if '骨髓赋' not in ontology.normalize(p['chapter_title']):continue
            elif book and book!=p['book_id']:continue
            if any(v and v!=p[k] for v,k in ((edition,'edition_id'),(volume,'volume_id'),(chapter,'chapter_id'))):continue
            if filters:
                mentions={x[0] for x in db.execute('SELECT entity_id FROM mention WHERE passage_id=?',(p['passage_id'],))}
                if any(f not in mentions for f in filters):continue
            body=p['normalized_text'];title=ontology.normalize(p['chapter_title']);full=ontology.normalize(query.strip('"'))
            if phrase and full not in body:continue
            direct=sum(raw in body or canonical in body for raw,canonical in terms)
            headings=sum(raw in title or canonical in title for raw,canonical in terms)
            exact=bool(full and full in body)
            reasons=[]
            if exact:reasons.append('exact_phrase_in_original')
            if direct:reasons.append('original_text_match')
            if headings:reasons.append('chapter_title_match')
            if not direct and not headings and terms:reasons.append('automatic_term_tag_candidate')
            if filters:reasons.append('entity_filter_match')
            p['hit_reasons']=reasons;p['relationship_status']='source_text_only_no_modern_prediction'
            ranked.append(((exact,direct,headings),p))
        ranked.sort(key=lambda x:x[0],reverse=True)
        offset=max(0,int(offset))
        return dict(items=[p for _,p in ranked[offset:offset+max(1,min(50,limit))]],total=len(ranked),offset=offset,
                    status='found' if ranked else 'no_results',version=store.VERSION)


def passage(passage_id):
    with store.index() as db:
        row=db.execute('SELECT payload FROM passage WHERE id=?',(passage_id,)).fetchone()
        if not row:
            row=db.execute('SELECT p.payload FROM legacy_passage l JOIN passage p ON p.id=l.passage_id WHERE l.id=?',(passage_id,)).fetchone()
        return checked(row[0]) if row else None


def context(passage_id):
    p=passage(passage_id)
    if p is None:return None
    with store.index() as db:
        paragraphs=[checked(r[0]) for r in db.execute('SELECT payload FROM passage WHERE chapter_id=? ORDER BY ord',(p['chapter_id'],))]
        index=next(i for i,x in enumerate(paragraphs) if x['passage_id']==p['passage_id'])
        return dict(selected_passage_id=p['passage_id'],chapter_id=p['chapter_id'],chapter_title=p['chapter_title'],
                    paragraphs=paragraphs,previous_passage_id=paragraphs[index-1]['passage_id'] if index else None,
                    next_passage_id=paragraphs[index+1]['passage_id'] if index+1<len(paragraphs) else None)


def compare(left_id,right_id):
    left,right=passage(left_id),passage(right_id)
    if left is None or right is None:return None
    matcher=difflib.SequenceMatcher(None,left['original_text'],right['original_text'],autojunk=False)
    return dict(left=left,right=right,opcodes=matcher.get_opcodes(),same_edition=left['edition_id']==right['edition_id'],
                verification_status='text_comparison_only',note='文字差异不自动确认为同源异文、观点矛盾或版本优劣；七卷本未导入正文。')


def entity(name_or_id):
    with store.index() as db:
        row=db.execute('SELECT payload FROM entity WHERE id=?',(name_or_id,)).fetchone()
        item=json.loads(row[0]) if row else _resolve(db,name_or_id)
        if item is None:return None
        ident=item['entity_id']
        relations=[json.loads(r[0]) for r in db.execute('SELECT payload FROM relation WHERE subject_id=? OR object_id=? ORDER BY status DESC,id',(ident,ident))]
        # Recheck source IDs and evidence, including after local index corruption.
        witnesses={}
        for rel in relations:
            pid=rel['source_passage_id']
            if pid not in witnesses:
                source=db.execute('SELECT payload FROM passage WHERE id=?',(pid,)).fetchone()
                witnesses[pid]=checked(source[0]) if source else None
            p=witnesses[pid]
            if p is None or p['edition_id']!=rel['source_edition_id'] or rel['evidence_text'] not in p['original_text']:
                raise legacy.KnowledgeUnavailable('Relation source verification failed')
        claims=[json.loads(r[0]) for r in db.execute('SELECT payload FROM claim WHERE subject_id=? ORDER BY edition_id,passage_id',(ident,))]
        for claim in claims:
            source=db.execute('SELECT payload FROM passage WHERE id=?',(claim['source_passage_id'],)).fetchone()
            witness=checked(source[0]) if source else None
            if witness is None or claim['edition_id']!=witness['edition_id'] or claim['claim_text']!=witness['display_text']:
                raise legacy.KnowledgeUnavailable('Claim source verification failed')
            claim.update(source=witness['source'],book_title=witness['book_title'],volume=witness['volume'],chapter_title=witness['chapter_title'])
        related_ids={r['object_entity_id'] if r['subject_entity_id']==ident else r['subject_entity_id'] for r in relations}
        related=[json.loads(db.execute('SELECT payload FROM entity WHERE id=?',(key,)).fetchone()[0]) for key in sorted(related_ids)]
        witness=[checked(r[0]) for r in db.execute('SELECT p.payload FROM mention m JOIN passage p ON p.id=m.passage_id WHERE m.entity_id=? ORDER BY p.rowid LIMIT 12',(ident,))]
        return dict(entity=item,related_entities=related,relations=relations,claims=claims,passages=witness,
                    note='自动关系均candidate；不同来源观点并列，不选择唯一正确结论。人工核验关系数为0。')


def rule_links(rule_id):
    with store.index() as db:
        return [json.loads(r[0]) for r in db.execute('SELECT payload FROM rule_evidence WHERE rule_id=? ORDER BY passage_id',(rule_id,))]


def palace(chart,branch):
    original=analyze_rules(chart)
    facts=next((p for p in original['palace_analysis'] if p['branch']==branch),None)
    if facts is None:return None
    rules=[r for r in original['rules'] if r['rule_id'] in facts['rule_ids']]
    queries=list(dict.fromkeys([facts['name'],*[s['name'] for s in facts['stars'] if s['name'] in legacy.STARS],
                               *['化'+s['siHua'] for s in facts['stars'] if s.get('siHua')]]))
    return dict(computed_facts=facts,fact_origin='native_engine_snapshot',rule_results=rules,
        historical_sources=[dict(query=q,**search(q,limit=2)) for q in queries],
        rule_evidence=[dict(rule_id=r['rule_id'],links=rule_links(r['rule_id'])) for r in rules],
        evidence_roles=store.ROLES,unverified_link_status='candidate',
        note='命盘计算事实、原典历史论述、规则结论和待核关联分别呈现。检索结果不改变规则成立条件。')
