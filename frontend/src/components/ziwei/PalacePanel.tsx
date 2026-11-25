import { useEffect, useState } from 'react';
import { getRules, getPalaceEvidence } from '@/api/interpretation';
import { useReading } from './useReading';
import { BooksPanel, LoadState } from './ReadingPanels';

function PalaceEvidence({id,branch}:{id:number;branch:number}){
  const data=useReading(getPalaceEvidence,id+':'+branch);
  if(!data.value)return <LoadState {...data}/>;
  return <section aria-label="本宫知识关联"><h4>星曜、宫位、四化与格局的古籍关联</h4>
    <p>按本盘事实中的名称检索原文，具体断语仍需核对篇章条件。</p>
    {data.value.links.map(link=><div key={link.query}><h5>{link.query}</h5>
      {link.sources.length ? link.sources.map(p=><p key={p.source_id}><a href={p.source} target="_blank" rel="noreferrer">{p.book_title} · {p.chapter_title}</a> · {p.source_id} · {p.original_text}</p>) : <p>未检索到对应依据，待解释。</p>}</div>)}
  </section>;
}

export function PalacePanel({id, branch}:{id:number;branch?:number}) {
  const data = useReading(getRules,id);
  const [selected,setSelected] = useState(branch ?? 0);
  const [books,setBooks] = useState(false);
  useEffect(()=>{if(branch != null){setSelected(branch);setBooks(false);}},[branch]);
  if(!data.value)return <LoadState {...data}/>;
  const analysis=data.value;
  const p=analysis.palace_analysis.find(p=>p.branch===selected);
  if(!p)return <p>本盘缺少所选宫位资料。</p>;
  return <article aria-label="本地宫位分析">
    <nav aria-label="十二宫选择">{analysis.palace_analysis.map(x=><button key={x.branch} aria-pressed={x.branch===selected} onClick={()=>{setSelected(x.branch);setBooks(false);}}>{x.name}</button>)}</nav>
    <h3>{p.name} · {p.stem_name}{p.branch_name}</h3>
    <p>{p.is_ming?'命宫 ':''}{p.is_shen?'身宫 ':''}{p.in_ming_san_fang?'属于命宫三方四正':''}</p>
    <h4>本宫星曜与四化</h4>
    <ul>{p.stars.map(s=><li key={s.name}>{s.name} · {({major:'主星',minor:'辅杂星',lucky:'吉辅星',sha:'煞星'})[s.type] || s.type} · {s.brightnessRaw || '亮度未定'} {s.siHua?'化'+s.siHua:''} · 同宫 {p.stars.filter(x=>x!==s).map(x=>x.name).join('、')}</li>)}</ul>
    <h4>三方四正</h4>{p.san_fang.map(x=><p key={x.branch}>{x.relationship} · {x.palace} · {x.stars.map(s=>s.name+(s.siHua?'化'+s.siHua:'')).join('、')}</p>)}
    <h4>对应大限</h4><p>{p.da_xians.map(x=>x.startAge+'—'+x.endAge+'岁').join('、') || '暂无大限'}</p>
    <h4>相关格局</h4>{analysis.rules.filter(r=>p.rule_ids.includes(r.rule_id)).map(r=><details key={r.rule_id}><summary>{r.rule_name}</summary><p>成立条件 {r.conditions.required.join('、')}</p><p>加分 {r.conditions.bonus.join('、') || '无'}</p><p>破格 {r.conditions.breaking.join('、') || '无'}</p><p>{r.source}</p></details>)}
    <p>以上为命盘事实及原生规则关联，具体解释需对照古籍与成立条件。</p>
    <button onClick={()=>setBooks(v=>!v)}>检索本宫古籍</button><button onClick={()=>{document.querySelector('[aria-label^="选择宫位"]')?.scrollIntoView({behavior:'smooth'});}}>返回命盘</button>
    {books && <><PalaceEvidence id={id} branch={p.branch}/><BooksPanel key={p.branch} initialQuery={p.name}/></>}
  </article>;
}
