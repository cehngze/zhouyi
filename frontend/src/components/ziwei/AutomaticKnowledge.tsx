import {useState} from 'react';
import * as kb from '@/api/knowledgeV21';
import {useReading} from './useReading';
import {LoadState} from './ReadingPanels';
const NOTICE='自动关联，尚未人工核验';
const kinds={star:'十四主星',palace:'十二宫',sihua:'四化',pattern:'格局'};
export function AutomaticProfile({name,onOpen,onTerm}:{name:string;onOpen:(id:string)=>void;onTerm:(name:string)=>void}){
  const data=useReading(kb.profile,name);
  if(!data.value)return <LoadState {...data}/>;
  const p=data.value;
  return <article aria-label="自动知识档案">
    <h4>{p.entity.canonical_name} · 自动知识档案</h4><p className="reading-note">{NOTICE}。计算规则保持原生口径；候选关联不代表确定吉凶。</p>
    <p>别名：{p.entity.aliases.join('、')} · 基础术语：{p.basic_terms.group_labels.join('、')||p.profile_kind}</p>
    <p>定义：{p.basic_terms.definition||'没有已确认的定义字段，保留为空。'}</p>
    {p.fields&&Object.entries(p.fields).map(([key,field])=><section key={key}><h5>{key==='elements'?'五行属性候选':'古籍星系候选'}</h5><p>{field.value||'未形成唯一候选，保留为空'} · {NOTICE}</p>
      {field.candidates.map((r,i)=><details key={r.source_passage_id+i}><summary>{r.value} · {r.chapter_title}</summary><p>{r.evidence_text}</p><p>{r.book_title} · {r.edition} · 卷{r.volume}</p><p>段落ID：{r.source_passage_id}</p><p>SHA-256：{r.original_sha256}</p><p>{r.license}</p><button onClick={()=>onOpen(r.source_passage_id)}>打开属性原文</button></details>)}
    </section>)}
    {p.placement_system&&<details><summary>排星分组：{p.placement_system.name}</summary><p>来自排星代码分组注释；与古籍北斗、南斗、中天分类分别保存。{NOTICE}</p><p>{p.placement_system.source_code.path}:{p.placement_system.source_code.line} · SHA-256：{p.placement_system.source_code.normalized_lf_sha256}</p></details>}
    {!!(p.transformations||p.native_mappings)?.length&&<section aria-label="原生四化映射"><h5>原生四化表关联</h5><p>source_reference / source_linked：复用原生查表结果。实际生年四化须以当前命盘计算为准。</p><ul>{(p.transformations||p.native_mappings)!.map(m=><li key={m.stem+m.transformation}>{m.stem} · {m.star} · {m.transformation}</li>)}</ul></section>}
    {p.native_rule&&<section aria-label="原生格局条件模板"><h5>原生规则条件模板</h5><p>{NOTICE}。下列是源码各分支可能出现的条件模板，并不表示当前命盘成立；实际成立、加分、破格以本盘规则引擎结果为准。</p><p>{p.native_rule.function_name} · {p.native_rule.source_code.path}:{p.native_rule.source_code.line}</p>
      {Object.entries(p.native_rule.condition_templates).map(([key,values])=><div key={key}><h6>{{required:'成立条件模板',bonus:'加分条件模板',breaking:'破格条件模板'}[key]||key}</h6><ul>{values.map((v,i)=><li key={i}>{v.text}{v.dynamic_template?'（动态模板）':''}</li>)}</ul></div>)}
    </section>}
    <details><summary>古籍词项关联候选 · {p.related_entities.length}项</summary><p>{NOTICE}。同句或同段出处仅是检索关联，不能推断确定的吉凶关系或规则成立。</p>{(['star','palace','sihua','pattern'] as const).map(kind=><section key={kind}><h5>{{star:'相关星曜',palace:'相关宫位',sihua:'相关四化',pattern:'相关格局'}[kind]}候选</h5><div className="kb-tags">{p.related_entities.filter(e=>e.entity_type===kind).map(e=><button key={e.entity_id} onClick={()=>onTerm(e.canonical_name)}>{e.canonical_name}</button>)}</div></section>)}</details>
    <details><summary>原典出处关联 · {p.references.length}项</summary><p>source_reference / source_linked：出处已定位，文字解释仍为候选。</p>{p.references.map((r,i)=><section className="reading-excerpt" key={r.source_passage_id+i}><p>{r.book_title} · {r.edition} · 卷{r.volume} · {r.chapter_title}</p><p>{r.source_passage_id} · SHA-256：{r.original_sha256}</p><p>{r.license}</p><a href={r.source} target="_blank" rel="noreferrer">固定来源</a><button onClick={()=>onOpen(r.source_passage_id)}>打开档案原文</button></section>)}</details>
  </article>;
}

export function AutomaticKnowledge({onOpen}:{onOpen:(id:string)=>void}){
  const data=useReading(kb.catalogue,'fixed');
  const [kind,setKind]=useState('star');const [term,setTerm]=useState('紫微');
  const [stars,setStars]=useState('紫微,天府');const [palace,setPalace]=useState('');const [sihua,setSihua]=useState('');
  const [query,setQuery]=useState('stars='+encodeURIComponent('紫微,天府'));
  const result=useReading(kb.search,query);
  return <section aria-label="自动知识中心"><h4>自动知识档案与组合检索</h4><p>{NOTICE}</p>
    {data.value?<><p>{data.value.stats.entities}个知识实体引用 · {data.value.stats.automatic_relations}条静态关联 · 人工核验关系为0</p><nav aria-label="自动知识类别">{Object.entries(kinds).map(([key,label])=><button aria-pressed={key===kind} key={key} onClick={()=>{setKind(key);setTerm(data.value!.profiles.find(p=>p.entity_type===key)!.canonical_name);}}>{label}</button>)}</nav>
      <nav aria-label="自动知识实体">{data.value.profiles.filter(p=>p.entity_type===kind).map(p=><button key={p.entity_id} onClick={()=>setTerm(p.canonical_name)}>{p.canonical_name}</button>)}</nav></>:<LoadState {...data}/>}
    <AutomaticProfile name={term} onOpen={onOpen} onTerm={setTerm}/>
    <section aria-label="多星组合检索"><h4>多星、宫位与四化组合检索</h4><p>检索同段术语候选；不把共现自动解释为吉凶。</p><form onSubmit={e=>{e.preventDefault();setQuery(new URLSearchParams({stars,palace,sihua}).toString());}}>
      <label>多星名称<input aria-label="多星名称" value={stars} onChange={e=>setStars(e.target.value)}/></label><label>组合宫位<input aria-label="组合宫位" value={palace} onChange={e=>setPalace(e.target.value)}/></label><label>组合四化<input aria-label="组合四化" value={sihua} onChange={e=>setSihua(e.target.value)}/></label><button>检索自动关联</button></form>
      {!result.value?<LoadState {...result}/>:<><p>组合命中{result.value.total}个结构块，展示前{result.value.items.length}项。</p>{!result.value.items.length&&<p>未检索到对应依据</p>}{result.value.items.map(p=><article className="reading-excerpt" key={p.passage_id}><p>{p.book_title} · {p.edition} · 卷{p.volume} · {p.chapter_title}</p><pre className="kb-text">{p.display_text}</pre><p>{p.passage_id} · SHA-256：{p.original_sha256}</p><p>source_reference / source_linked · {NOTICE}</p><p>关联实体：{p.entities.map(e=>e.canonical_name).join('、')}</p><p>{p.license}</p><a href={p.source} target="_blank" rel="noreferrer">原典来源</a><button onClick={()=>onOpen(p.passage_id)}>打开组合原文</button></article>)}</>}
    </section>
  </section>;
}
