import { useEffect, useState } from 'react';
import { getRules } from '@/api/interpretation';
import { useReading } from './useReading';
import { LoadState } from './ReadingPanels';
import { KnowledgeCenter } from './KnowledgeCenter';
import { palace as v2Palace } from '@/api/knowledgeV21';

function PalaceEvidence({id,branch}:{id:number;branch:number}){
  const data=useReading(v2Palace,id+':'+branch);
  if(!data.value)return <LoadState {...data}/>;
  return <section aria-label="本宫知识关联"><h4>星曜、宫位、四化与格局的古籍关联</h4>
    <details><summary>计算事实与规则结果（分开保存）</summary><p>chart_fact / computed：原生命盘计算；rule_result / computed：既有规则执行。仅本人命盘可见，不写入公共古籍关系。</p>{data.value.knowledge_relations.map((r,i)=><p key={i}>{r.relation_type} · {r.status} · {r.rule?.rule_name||[r.subject,r.predicate,r.object].join(' → ')}</p>)}</details>
    <h4>原典历史论述与待核关联</h4><p>{data.value.note}</p><p>以下均为待核词项关联，不替代规则成立条件。</p>
    {data.value.historical_sources.map(link=><div key={link.query}><h5>{link.query}</h5>
      {link.items.length ? link.items.map(p=><p key={p.passage_id}><a href={p.source} target="_blank" rel="noreferrer">{p.book_title} · {p.chapter_title}</a> · {p.passage_id} · {p.display_text}</p>) : <p>未检索到对应依据</p>}</div>)}
  </section>;
}

export function PalacePanel({id, branch}:{id:number;branch?:number}) {
  const data = useReading(getRules,id);
  const [selected,setSelected] = useState(branch ?? 0);
  const [books,setBooks] = useState(false);
  const [entity,setEntity]=useState('');
  useEffect(()=>{if(branch != null){setSelected(branch);setBooks(false);setEntity('');}},[branch]);
  if(!data.value)return <LoadState {...data}/>;
  const analysis=data.value;
  const p=analysis.palace_analysis.find(p=>p.branch===selected);
  if(!p)return <p>本盘缺少所选宫位资料。</p>;
  return <article aria-label="本地宫位分析">
    <nav aria-label="十二宫选择">{analysis.palace_analysis.map(x=><button key={x.branch} aria-pressed={x.branch===selected} onClick={()=>{setSelected(x.branch);setBooks(false);setEntity('');}}>{x.name}</button>)}</nav>
    <h3>{p.name} · {p.stem_name}{p.branch_name}</h3>
    <p>{p.is_ming?'命宫 ':''}{p.is_shen?'身宫 ':''}{p.in_ming_san_fang?'属于命宫三方四正':''}</p>
    <p>命盘计算事实：以下星曜、四化与宫位来自原生排盘快照。</p>
    <h4>本宫星曜与四化</h4>
    <ul>{p.stars.map(s=><li key={s.name}>{s.name} · {({major:'主星',minor:'辅杂星',lucky:'吉辅星',sha:'煞星'})[s.type] || s.type} · {s.brightnessRaw || '亮度未定'} {s.siHua?'化'+s.siHua:''} · 同宫 {p.stars.filter(x=>x!==s).map(x=>x.name).join('、')}</li>)}</ul>
    <h4>三方四正</h4>{p.san_fang.map(x=><p key={x.branch}>{x.relationship} · {x.palace} · {x.stars.map(s=>s.name+(s.siHua?'化'+s.siHua:'')).join('、')}</p>)}
    <div className="kb-tags">{p.stars.map(s=><button key={s.name} onClick={()=>setEntity(s.name)}>在知识中心查看{s.name}</button>)}<button onClick={()=>setEntity(p.name.endsWith('宫')?p.name:p.name+'宫')}>在知识中心查看{p.name}</button></div>
    {entity&&<><button onClick={()=>setEntity('')}>收起术语知识</button><KnowledgeCenter key={entity} initialEntity={entity}/></>}
    <h4>对应大限</h4><p>{p.da_xians.map(x=>x.startAge+'—'+x.endAge+'岁').join('、') || '暂无大限'}</p>
    <p>规则引擎结论：成立、加分与破格条件由原生规则计算，古籍检索不会更改这些条件。</p>
    <h4>相关格局</h4>{analysis.rules.filter(r=>p.rule_ids.includes(r.rule_id)).map(r=><details key={r.rule_id}><summary>{r.rule_name}</summary><p>成立条件 {r.conditions.required.join('、')}</p><p>加分 {r.conditions.bonus.join('、') || '无'}</p><p>破格 {r.conditions.breaking.join('、') || '无'}</p><p>{r.source}</p></details>)}
    <p>以上为命盘事实及原生规则关联，具体解释需对照古籍与成立条件。</p>
    <button onClick={()=>setBooks(v=>!v)}>检索本宫古籍</button><button onClick={()=>{document.querySelector('[aria-label^="选择宫位"]')?.scrollIntoView({behavior:'smooth'});}}>返回命盘</button>
    {books && <><PalaceEvidence id={id} branch={p.branch}/><KnowledgeCenter key={p.branch} initialQuery={p.name}/></>}
  </article>;
}
