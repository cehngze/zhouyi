"""Typed knowledge views, reusing the existing FTS5 and native rule projections."""
import json
from ..ziwei_kb_v2 import service as base,store as bs,ontology
from ..ziwei_knowledge import KnowledgeUnavailable
from . import engine,native


def checked_reference(ref):
    p=base.passage(ref['source_passage_id'])
    if p is None or any(ref[k]!=p[v] for k,v in (
        ('source_edition_id','edition_id'),('original_sha256','original_sha256'),
        ('source','source'),('license','license'),('book_title','book_title'),('edition','edition'),
        ('volume','volume'),('chapter_id','chapter_id'),('chapter_title','chapter_title'))):
        raise KnowledgeUnavailable('Knowledge reference checksum or provenance mismatch')
    if ref.get('evidence_text') and ref['evidence_text'] not in p['original_text']:
        raise KnowledgeUnavailable('Knowledge evidence is not a literal source slice')
    return p


def catalogue():
    with engine.index() as db:
        return dict(version='ziwei-kb-v21/1',stats=engine.metrics(db),notice=engine.NOTICE,
            profiles=[dict(entity_id=e,entity_type=k,canonical_name=n) for e,k,n in db.execute('SELECT id,kind,name FROM profile ORDER BY rowid')],
            relationship_types=['chart_fact','rule_result','text_candidate','source_reference','alias_mapping'],
            source_commit=native.COMMIT,commercial_approved=False)


def profile(name):
    with bs.index() as db:
        entity=base._resolve(db,name)
    with engine.index() as db:
        row=db.execute('SELECT payload FROM profile WHERE id=? OR name=?',(entity['entity_id'] if entity else name,name)).fetchone()
    if not row:return None
    item=json.loads(row[0])
    for ref in item['references']:checked_reference(ref)
    for field in item.get('fields',{}).values():
        for ref in field['candidates']:checked_reference(ref)
    return item


def relations(entity=None,kind=None,limit=30,offset=0):
    if kind and kind not in ('text_candidate','source_reference','alias_mapping'):
        return dict(items=[],total=0,note='命盘计算事实及规则结果仅在本人命盘接口返回。')
    filters=[];args=[]
    if entity:
        with bs.index() as db:resolved=base._resolve(db,entity)
        eid=resolved['entity_id'] if resolved else entity
        filters.append('(subject_id=? OR object_id=?)');args.extend([eid,eid])
    if kind:filters.append('relation_type=?');args.append(kind)
    where=' WHERE '+' AND '.join(filters) if filters else ''
    with engine.index() as db:
        total=db.execute('SELECT count(*) FROM knowledge_relation'+where,args).fetchone()[0]
        items=[json.loads(r[0]) for r in db.execute('SELECT payload FROM knowledge_relation'+where+' ORDER BY id LIMIT ? OFFSET ?',(*args,max(1,min(100,limit)),max(0,offset)))]
    for item in items:
        if item.get('source_reference'):checked_reference(item['source_reference'])
        if item['status'] not in ('candidate','source_linked') or item['human_verification']!='unverified':
            raise KnowledgeUnavailable('Automatic knowledge cannot be marked human verified')
    return dict(items=items,total=total,notice=engine.NOTICE)


def search(query='',limit=12,*,stars='',offset=0,phrase=False,**filters):
    names=[v.strip() for v in stars.replace('，',',').replace('、',',').split(',') if v.strip()]
    if len(names)>14:return dict(items=[],total=0,status='no_results')
    with bs.index() as db:
        resolved=[base._resolve(db,n,'star') for n in names]
    if any(x is None for x in resolved):return dict(items=[],total=0,status='no_results')
    required={x['entity_id'] for x in resolved}
    # FTS5 narrows the candidates. Exact entity matching is applied before pagination.
    effective=' '.join([query,*[x['canonical_name'] for x in resolved]])
    found=[];cursor=0
    while True:
        page=base.search(effective,50,offset=cursor,phrase=False,**filters)
        for p in page['items']:
            if not required.issubset({e['entity_id'] for e in p['entities']}):continue
            if phrase and ontology.normalize(query.strip('"')) not in p['normalized_text']:continue
            found.append(dict(p,relation_type='source_reference',relation_status='source_linked',
                extraction_status='candidate',human_verification='unverified',notice=engine.NOTICE))
        cursor+=len(page['items'])
        if cursor>=page['total'] or not page['items']:break
    offset=max(0,offset)
    return dict(items=found[offset:offset+max(1,min(50,limit))],total=len(found),offset=offset,
        status='found' if found else 'no_results',version='ziwei-kb-v21/1',notice=engine.NOTICE)


def palace(chart,branch,owner_id,record_id):
    result=base.palace(chart,branch)
    if result is None:return None
    snapshot,rows=engine.store_chart(chart,owner_id,record_id)
    result.update(snapshot_sha256=snapshot,knowledge_relations=[r for r in rows
        if (r.get('branch')==branch or r.get('palace')==result['computed_facts']['name']
            or (r['relation_type']=='rule_result' and r['rule']['rule_id'] in result['computed_facts']['rule_ids']))],
        notice=engine.NOTICE)
    return result
