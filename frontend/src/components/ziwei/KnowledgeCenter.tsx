import {useEffect,useRef,useState} from 'react';
import * as kb from '@/api/knowledgeV2';
import {useReading} from './useReading';
import {LoadState} from './ReadingPanels';
import './knowledge-v2.css';
import {AutomaticKnowledge,AutomaticProfile} from './AutomaticKnowledge';

const states:Record<string,string>={candidate:'自动提取候选，尚待核验',verified:'历史原句字面关系已核对',catalog_verified:'书目已核验，未导入正文',fixed_revision_verified:'固定修订已校验',edition_review:'独立底本待核',reuse_unknown:'影像复用未知',name_verified_definition_unreviewed:'名称已核对，权威定义待核',source_slice_verified:'原文定位已核验',not_imported:'未导入影像',prose:'正文',poem:'诗赋',diagram_or_preformatted:'原盘图或预格式',lead_in:'引导词/小标题候选',textual_statement_candidate:'原文词项关联候选',brightness_statement:'亮度论述候选',star_configuration_candidate:'星曜组合论述候选',historical_literal_configuration:'原典字面组合论述',palace_association_candidate:'宫位关联论述候选',transformation_palace_candidate:'四化宫位论述候选',geometry_statement_candidate:'位置论述候选',pattern_condition_candidate:'格局条件词项候选'};
const status=(value:string)=>states[value]||value;
const reasons:Record<string,string>={exact_phrase_in_original:'原文精确短语',original_text_match:'原文命中',chapter_title_match:'章节标题命中',automatic_term_tag_candidate:'自动术语标签候选',entity_filter_match:'符合术语筛选'};

function Tree({chapters,parent,onSelect}:{chapters:kb.Catalogue['chapters'];parent:string|null;onSelect:(id:string)=>void}){
  return <ul>{chapters.filter(c=>c.parent_chapter_id===parent).map(c=><li key={c.chapter_id}><button onClick={()=>onSelect(c.chapter_id)}>{c.chapter_title}</button><Tree chapters={chapters} parent={c.chapter_id} onSelect={onSelect}/></li>)}</ul>;
}

export function KnowledgeCenter({initialQuery='官禄宫',initialEntity=''}:{initialQuery?:string;initialEntity?:string}){
  const root=useRef<HTMLElement>(null);
  const catalog=useReading(kb.catalogue,'fixed');
  const [tab,setTab]=useState<'search'|'catalogue'|'entity'|'automatic'>(initialEntity?'entity':'search');
  const [input,setInput]=useState(initialQuery);
  const [filters,setFilters]=useState({star:'',palace:'',sihua:'',pattern:'',book:'',edition:'',volume:'',chapter:''});
  const [phrase,setPhrase]=useState(false);
  const [structural,setStructural]=useState(false);
  const [query,setQuery]=useState(new URLSearchParams({q:initialQuery}).toString());
  const results=useReading(kb.search,query);
  const [selected,setSelected]=useState('');
  const reader=useReading(kb.context,selected);
  const [term,setTerm]=useState(initialEntity);
  const [termInput,setTermInput]=useState(initialEntity||'紫微');
  const detail=useReading(kb.entity,term);
  const [right,setRight]=useState('');
  const [pair,setPair]=useState('');
  const comparison=useReading(kb.compare,pair);
  const [visibleClaims,setVisibleClaims]=useState(6);
  const [visibleRelations,setVisibleRelations]=useState(30);
  const pageOffset=Number(new URLSearchParams(query).get("offset")||0);
  function page(offset:number){const params=new URLSearchParams(query);params.set("offset",String(offset));setQuery(params.toString());}
  const excerpt=(text:string)=>text.length>280?text.slice(0,280)+"…（节选，查看原文阅读全文）":text;
  const current=reader.value?.paragraphs.find(p=>p.passage_id===reader.value?.selected_passage_id);
  useEffect(()=>{if(current)document.getElementById('kb-'+current.passage_id)?.scrollIntoView({block:'nearest'});},[current]);
  useEffect(()=>{if(!selected)root.current?.scrollIntoView({block:'start'});},[selected,tab,term,query]);
  function chooseTerm(name:string){setSelected('');setTerm(name);setTermInput(name);setVisibleClaims(6);setVisibleRelations(30);setTab('entity');}
  function open(id:string){setPair('');setSelected(id);}
  function chapter(id:string){setSelected('');setTab('search');setInput('');setFilters({...filters,chapter:id});setQuery(new URLSearchParams({q:'',chapter:id}).toString());}
  return <section ref={root} className="knowledge-center" aria-label="紫微知识中心">
    <h3>紫微知识中心</h3>
    <p className="reading-note">命盘计算事实、原典历史论述、规则结论和待核关联分别呈现。古籍原文不作为确定性的现代断语。</p>
    <nav aria-label="知识中心功能"><button onClick={()=>{setTab('search');setSelected('');}}>知识检索</button><button onClick={()=>{setTab('catalogue');setSelected('');}}>书籍目录</button><button onClick={()=>{setTab('entity');setSelected('');}}>术语与关系</button><button onClick={()=>{setTab('automatic');setSelected('');}}>自动知识档案</button></nav>
    {catalog.value?<p className="kb-summary">原有{catalog.value.stats.legacy_passage}个段落标识保留 · {catalog.value.stats.passage}个原文结构块 · {catalog.value.stats.entity}个术语 · 关系需按核验状态阅读</p>:<LoadState {...catalog}/>}
    {selected ? !reader.value ? <LoadState {...reader}/> : <article aria-label="古籍原文阅读">
      <button onClick={()=>setSelected('')}>返回检索结果</button><h4>{reader.value.chapter_title}</h4>
      <div className="reading-actions"><button disabled={!reader.value.previous_passage_id} onClick={()=>open(reader.value!.previous_passage_id!)}>上一段</button><button disabled={!reader.value.next_passage_id} onClick={()=>open(reader.value!.next_passage_id!)}>下一段</button>
        <label>段落跳转<select aria-label="段落跳转" value={reader.value.selected_passage_id} onChange={e=>open(e.target.value)}>{reader.value.paragraphs.map(p=><option key={p.passage_id} value={p.passage_id}>{p.paragraph_order} · {status(p.block_type)}</option>)}</select></label></div>
      {reader.value.paragraphs.map(p=><section id={'kb-'+p.passage_id} className={'reading-excerpt '+(p.passage_id===reader.value!.selected_passage_id?'kb-selected':'')} key={p.passage_id}>
        <small>{p.book_title ?? '紫微斗数全书'} · {p.edition} · 卷{p.volume} · 段{p.paragraph_order} · {status(p.block_type)}</small>
        <p>{p.passage_id}</p><pre className="kb-text">{p.display_text}</pre>
        <details><summary>原始Wikitext及定位</summary><pre className="kb-text">{p.original_text}</pre><p>SHA-256：{p.original_sha256}</p><p>兼容段号：{p.legacy_paragraph_ids.join('、')}</p></details>
        <a href={p.source} target="_blank" rel="noreferrer">原始固定版本</a><p>{p.license}</p>
        <div className="kb-tags">{p.entities.filter(e=>e.entity_type!=='brightness').map(e=><button key={e.entity_id} onClick={()=>chooseTerm(e.canonical_name)}>查看术语 {e.canonical_name}</button>)}</div>
      </section>)}
      <section aria-label="原文对照"><h4>原文与异文对照</h4><p>七卷明刊本目前只有书目。没有第二个已核实全文底本；文本差异不能自动判为同源异文。</p><label>对照段落ID<input aria-label="对照段落ID" value={right} onChange={e=>setRight(e.target.value)}/></label><button disabled={!right.trim()} onClick={()=>setPair(new URLSearchParams({left:reader.value!.selected_passage_id,right:right.trim()}).toString())}>对照原文</button>
        {pair && (!comparison.value?<LoadState {...comparison}/>:<><p>{comparison.value.note}</p><div className="kb-compare"><pre aria-label="左文原文" className="kb-text">{comparison.value.left.original_text}</pre><pre aria-label="右文原文" className="kb-text">{comparison.value.right.original_text}</pre></div></>)}
      </section>
    </article> : tab==='automatic' ? <AutomaticKnowledge onOpen={open}/> : tab==='catalogue' ? <div aria-label="古籍书籍目录">
      {catalog.value?.books.map(book=><article className="reading-excerpt" key={book.book_id}><h4>{book.title}</h4><p>作者/题署：{book.author||book.attributed_author||'未确认，不由索引推定'}</p><p>{book.introduction}</p>
        {catalog.value!.editions.filter(e=>e.book_id===book.book_id).map(e=><section key={e.edition_id}><h5>{e.edition_title}</h5><p>{status(e.verification_status)} · {e.volume_count??'卷数未核'}卷 · {status(e.image_reuse_status)}</p><p>{e.publication_info}</p><p>{e.license}</p><a href={e.source_url} target="_blank" rel="noreferrer">文献来源与书目</a>
          {catalog.value!.volumes.filter(v=>v.edition_id===e.edition_id).map(v=><details key={v.volume_id}><summary>{v.volume_title}</summary><nav aria-label={v.volume_title+'章节目录'}><Tree chapters={catalog.value!.chapters.filter(c=>c.volume_id===v.volume_id)} parent={null} onSelect={chapter}/></nav></details>)}
        </section>)}
      </article>)}
    </div> : tab==='entity' ? <div aria-label="术语知识关系">
      <form onSubmit={e=>{e.preventDefault();chooseTerm(termInput.trim());}}><label>术语名称<input aria-label="术语名称" value={termInput} onChange={e=>setTermInput(e.target.value)}/></label><button>查看术语</button></form>
      {term&&(!detail.value?<LoadState {...detail}/>:<><h4>{detail.value.entity.canonical_name}</h4><p>别名：{detail.value.entity.aliases.join('、')}</p><p>{detail.value.entity.description||'未添加未经原典核实的权威定义。'}</p><p>{detail.value.note}</p>
        <h5>相关术语与宫位、四化、格局</h5><div className="kb-tags">{detail.value.related_entities.map(e=><button key={e.entity_id} onClick={()=>chooseTerm(e.entity_id)}>{e.canonical_name}</button>)}</div>
        <h5>有出处的关系（{detail.value.relations.length}条）</h5>{detail.value.relations.slice(0,visibleRelations).map(r=><details key={r.relation_id}><summary>{status(r.relation_type)} · {status(r.verification_status)}</summary><p>{r.evidence_text}</p><p>提取方式：{r.extraction_method.startsWith('automatic')?'同句关键词自动抽取':'固定原句字面核对'}</p><button onClick={()=>open(r.source_passage_id)}>查看关系原文依据</button></details>)}
        {visibleRelations<detail.value.relations.length&&<button onClick={()=>setVisibleRelations(n=>n+30)}>继续阅读关系</button>}
        <h5>不同来源的历史观点（{detail.value.claims.length}条）</h5>{detail.value.claims.slice(0,visibleClaims).map(c=><article className="reading-excerpt" key={c.claim_id}><p>{c.book_title} · 卷{c.volume} · {c.chapter_title} · {c.edition_id}</p><pre className="kb-text">{excerpt(c.claim_text)}</pre><p>流派未确认 · {status(c.verification_status)}</p><button onClick={()=>open(c.source_passage_id)}>查看观点原文</button></article>)}
        {visibleClaims<detail.value.claims.length&&<button onClick={()=>setVisibleClaims(n=>n+6)}>继续阅读观点</button>}
        <h5>涉及古籍</h5>{detail.value.passages.map(p=><p key={p.passage_id}><button onClick={()=>open(p.passage_id)}>{p.book_title??'紫微斗数全书'} · {p.chapter_title} · 段{p.paragraph_order}</button></p>)}
        <details><summary>自动知识结构化档案</summary><AutomaticProfile name={term} onOpen={open} onTerm={chooseTerm}/></details>
      </>)}
    </div> : <div aria-label="知识检索结果">
      <form className="kb-search" onSubmit={e=>{e.preventDefault();setQuery(new URLSearchParams({q:input,phrase:String(phrase),include_structural:String(structural),...filters}).toString());}}>
        <label>关键词<input aria-label="知识关键词" value={input} maxLength={200} onChange={e=>setInput(e.target.value)}/></label>
        <label><input type="checkbox" checked={phrase} onChange={e=>setPhrase(e.target.checked)}/>原文精确短语</label>
        <label><input type="checkbox" checked={structural} onChange={e=>setStructural(e.target.checked)}/>包含引导词与结构块</label>
        {(['star','palace','sihua','pattern'] as const).map((k,i)=><label key={k}>{['星曜','宫位','四化','格局'][i]}<input aria-label={'知识'+['星曜','宫位','四化','格局'][i]+'筛选'} value={filters[k]} onChange={e=>setFilters({...filters,[k]:e.target.value})}/></label>)}
        <label>书籍<select aria-label="知识书籍筛选" value={filters.book} onChange={e=>setFilters({...filters,book:e.target.value})}><option value="">全部书籍</option>{catalog.value?.books.map(b=><option key={b.book_id} value={b.book_id}>{b.title}</option>)}</select></label>
        <label>版本<select aria-label="知识版本筛选" value={filters.edition} onChange={e=>setFilters({...filters,edition:e.target.value,volume:'',chapter:''})}><option value="">全部版本</option>{catalog.value?.editions.map(x=><option key={x.edition_id} value={x.edition_id}>{x.edition_title}</option>)}</select></label>
        <label>卷册<select aria-label="知识卷册筛选" value={filters.volume} onChange={e=>setFilters({...filters,volume:e.target.value,chapter:''})}><option value="">全部卷册</option>{catalog.value?.volumes.filter(v=>!filters.edition||v.edition_id===filters.edition).map(v=><option key={v.volume_id} value={v.volume_id}>{v.volume_title}</option>)}</select></label>
        <label>章节<select aria-label="知识章节筛选" value={filters.chapter} onChange={e=>setFilters({...filters,chapter:e.target.value})}><option value="">全部章节</option>{catalog.value?.chapters.filter(c=>!filters.volume||c.volume_id===filters.volume).map(c=><option key={c.chapter_id} value={c.chapter_id}>{c.chapter_title}</option>)}</select></label><button>检索知识</button>
      </form>
      {!results.value?<LoadState {...results}/>:<><p>共{results.value.total}个结构块，显示第{pageOffset+1}—{pageOffset+results.value.items.length}项。</p><div className="reading-actions"><button disabled={!pageOffset} onClick={()=>page(Math.max(0,pageOffset-12))}>上一页结果</button><button disabled={pageOffset+12>=results.value.total} onClick={()=>page(pageOffset+12)}>下一页结果</button></div>{!results.value.items.length&&<p>未检索到对应依据</p>}
        {results.value.items.map(p=><article className="reading-excerpt" key={p.passage_id}><h4>{p.book_title??'紫微斗数全书'} · 卷{p.volume} · {p.chapter_title}</h4><pre className="kb-text">{excerpt(p.display_text)}</pre><p>{p.edition} · 段{p.paragraph_order} · {status(p.block_type)} · {status(p.verification_status)}</p><p>{p.hit_reasons?.map(r=>reasons[r]||r).join('；')}</p><a href={p.source} target="_blank" rel="noreferrer">固定版本来源</a><p>{p.license}</p><button onClick={()=>open(p.passage_id)}>查看上下文 · {p.passage_id}</button><button onClick={()=>setRight(p.passage_id)}>设为对照右文</button><div className="kb-tags">{p.entities.filter(e=>e.entity_type==='star'||e.entity_type==='palace').slice(0,10).map(e=><button key={e.entity_id} onClick={()=>chooseTerm(e.canonical_name)}>查看术语 {e.canonical_name}</button>)}</div></article>)}
      </>}
    </div>}
  </section>;
}
