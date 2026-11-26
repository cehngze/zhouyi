import { useState } from 'react';
import * as service from '@/api/interpretation';
import { topics, type Topic, type Dataset, type Chapter } from '@/api/interpretation';
import { useReading } from './useReading';

export function LoadState({ error, reload }: {
  error?: string;
  reload: () => void;
}) {
  return error ? <p role="alert">{error} <button onClick={reload}>重试</button></p> : <p role="status">读取中…</p>;
}
const labels: Record<string, string> = {
  A: '直接依赖亮度', B: '可能依赖亮度', C: '间接关联', D: '未观察到亮度依赖',
  internal_preview_only: '内部预览', quarantined: '隔离', license_review: '授权待核',
  reference_school_mismatch: '出生键相同，排盘口径不同，仅供参考',
  reference_same_school: '出生键和流派口径一致，辅杂星亮度仍有差异',
  audited_1990_partial: '1990 年逐段亮度审计已完成，仅展示预览候选',
  year_unassessed: '本年度双审计资料尚未就绪，正文隔离',
  audited_internal_preview: '年度双审计已校验，仅显示内部预览候选',
  review_unavailable: '年度双审计资料缺失或不完整',
  audit_sha256_mismatch: '审核文件摘要不匹配',
  locator_mismatch: '段落定位或原文摘要不匹配',
  brightness_route_not_candidate: '亮度审计未列为预览候选',
  internal_preview_unreviewed: '仅供内部预览，商用授权待核',
  course_quarantine: '课程引文', course_fingerprint: '命中课程原文指纹',
  course_section: '课程关联章节', rights_review: '出处或授权待核',
  classic_edition_review: '古籍整理版本待核', quotation_review: '引文授权待核',
  license_audit_unavailable: '缺少本年度授权审计依据',
  brightness_A: '直接依赖亮度', brightness_B: '可能依赖亮度',
  brightness_C: '宫位或组合间接关联', brightness_unknown: '亮度依据待核',
  year_not_approved_for_internal_preview: '本年度尚未通过内部预览验收',
  paragraph_count_mismatch: '审核段落数量不匹配',
  paragraph_audit_version_mismatch: '段落审核版本不匹配',
  audit_version_mismatch: '年度审核版本不匹配',
  audit_incomplete: '年度审核尚未完成',
  source_version_mismatch: '数据来源版本不匹配',
  source_or_review_metadata_missing: '数据来源或审核信息缺失',
  copyright_evidence_incomplete: '版权核验依据不完整',
};
const label = (key: string) => labels[key] || (key.startsWith('copyright_') ? labels[key.slice(10)] : undefined) || key;

export function DimensionContent({ dataset, topic }: {
  dataset: Dataset;
  topic: Topic;
}) {
  const value = dataset.dimensions[topic];
  return <article>
    <h3>{topics[topic]}</h3>
    <p className="reading-note">本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。</p>
    <dl className="reading-meta">
      <dt>数据版本</dt><dd>{dataset.dataset_version} · 引擎 {dataset.source_engine_commit}</dd>
      <dt>出生键</dt><dd>{dataset.chart_key}</dd>
      <dt>匹配状态</dt><dd>{label(dataset.match_status)}</dd>
      <dt>亮度口径</dt><dd>{dataset.brightness_school} · 闰月 {dataset.leap_month_policy} · {label(dataset.brightness_status)}</dd>
      <dt>内容审核状态</dt><dd>{label(dataset.brightness_status)}</dd>
      <dt>授权状态</dt><dd>{label(dataset.license_status)} · 商业使用尚未获人工审核批准</dd>
      <dt>来源</dt><dd><a href={dataset.source_url} target="_blank" rel="noreferrer">{dataset.attribution || 'ziwei-doushu'}</a> · <a href={dataset.license_url} target="_blank" rel="noreferrer">许可说明</a></dd>
    </dl>
    {dataset.warnings?.map((w, i) => <p className="reading-note" key={i}>{w}</p>)}
    {!value?.paragraphs.length && <p>此主题暂无可展示的解读段落。</p>}
    {value && Object.entries(value.withheld).filter(([, n]) => n > 0).map(([reason, n]) => <p className="reading-note" key={reason}>已隔离 · {label(reason)} · {n} 段</p>)}
    {value?.paragraphs.map(p => <section key={p.number} className="reading-excerpt"><small>第 {p.number} 段 · {label(p.brightness_class)} · {label(p.license_status)}</small><p>{p.text}</p></section>)}
  </article>;
}

export function DataPanel({ id }: {
  id: number;
}) {
  const data = useReading(service.getDataset, id);
  const [topic, setTopic] = useState<Topic>('overview');
  return <div className="reading-columns"><nav aria-label="解读主题">{(Object.keys(topics) as Topic[]).map(t => <button key={t} aria-pressed={topic === t} onClick={() => setTopic(t)}>{topics[t]}</button>)}</nav>
    {data.value ? <DimensionContent dataset={data.value} topic={topic} /> : <LoadState {...data} />}</div>;
}

export function RulesPanel({ id }: {
  id: number;
}) {
  const data = useReading(service.getRules, id);
  if (!data.value)
    return <LoadState {...data} />;
  return <div><p className="reading-note">格局规则版本 {data.value.version}</p>
    <h3>生年四化</h3>{data.value.si_hua.map((s,i)=><div key={i}>
      <p>{s.source} · {s.source_stem || '天干未定'} · {s.star}化{s.si_hua} · {s.palace}</p>
      <p>三方四正 {s.san_fang_branches.map(b=>data.value?.palace_analysis.find(p=>p.branch===b)?.name).join('、')}</p>
      <p>关联格局 {data.value?.rules.filter(r=>s.rule_ids.includes(r.rule_id)).map(r=>r.rule_name).join('、') || '未检出'}</p>
    </div>)}
    {!data.value.rules.length && <p>本盘未检出成立的格局。</p>}
    {data.value.rules.map(r => <details key={r.rule_id}><summary>{r.rule_name}</summary>
      <p>{r.conclusion}</p><dl className="reading-meta">
        <dt>成立条件</dt><dd>{r.conditions.required.join('；') || '未列出'}</dd>
        <dt>加分项</dt><dd>{r.conditions.bonus.join('；') || '无'}</dd>
        <dt>破格条件</dt><dd>{r.conditions.breaking.join('；') || '无'}</dd>
        <dt>涉及宫位</dt><dd>{r.palaces.join('、')}</dd>
        <dt>命盘依据与四化</dt><dd>{r.matched_facts.map(f => <div key={f.branch}>{f.palace} · {f.stars.map(s => s.name + (s.brightnessRaw ? '（' + s.brightnessRaw + '）' : '') + (s.siHua ? '化' + s.siHua : '')).join('、')}</div>)}</dd>
        <dt>规则出处</dt><dd>{r.source}</dd>
      </dl></details>)}</div>;
}

function Context({ entry }: {
  entry: Chapter;
}) {
  return <article><h3>{entry.book_title} · {entry.chapter_title}</h3>{entry.paragraphs.map(p => <div key={p.source_id} className="reading-excerpt"><small>{p.source_id}</small><p>{p.original_text}</p><a href={p.source} target="_blank" rel="noreferrer">固定版本来源</a><small> · {p.license}</small></div>)}</article>;
}

function loadChapter(id: string, signal: AbortSignal) { return id ? service.getChapter(id, signal) : Promise.resolve(null); }

export function BooksPanel({initialQuery='官禄宫'}:{initialQuery?:string}) {
  const [input, setInput] = useState(initialQuery);
  const [filters,setFilters]=useState({star:'',palace:'',pattern:'',sihua:'',edition:''});
  const [query, setQuery] = useState(new URLSearchParams({q:initialQuery}).toString());
  const [chapter, setChapter] = useState('');
  const data = useReading(service.searchFilteredBooks, query);
  const context = useReading(loadChapter, chapter);
  return <div><form className="reading-actions" onSubmit={e => { e.preventDefault(); setQuery(new URLSearchParams({q:input.trim(),...filters}).toString()); setChapter(''); }}>
    {(['star','palace','pattern','sihua','edition'] as const).map((k,i)=><label key={k}>{['星曜筛选','宫位筛选','格局筛选','四化筛选','来源版本'][i]}<input aria-label={['星曜筛选','宫位筛选','格局筛选','四化筛选','来源版本'][i]} value={filters[k]} maxLength={64} onChange={e=>setFilters({...filters,[k]:e.target.value})}/></label>)}
    <input aria-label="古籍关键词" value={input} onChange={e => setInput(e.target.value)} maxLength={120} /><button disabled={!input.trim()}>检索古籍</button></form>
    {chapter ? <><button onClick={() => setChapter('')}>返回检索结果</button>{context.value ? <Context entry={context.value} /> : <LoadState {...context} />}</> :
      !data.value ? <LoadState {...data} /> : <>
        {!data.value.items.length && <p>未检索到相关古籍段落。{data.value.status}</p>}
        {data.value.items.map(p => <article className="reading-excerpt" key={p.source_id}><h3>{p.book_title} · {p.chapter_title}</h3><p>{p.original_text}</p>
          <small>{[...p.star_tags, ...p.palace_tags].join(' · ')}</small>
          <p className="reading-note"><a href={p.source} target="_blank" rel="noreferrer">固定版本原文</a> · {p.license} · {p.version}</p><button onClick={() => setChapter(p.source_id)}>查看上下文 · {p.source_id}</button>
        </article>)}</>}</div>;
}

export function ReportsPanel({ id, session }: {
  id: number;
  session?: number;
}) {
  const list = useReading(service.getReports, id);
  const [report, setReport] = useState<service.Report>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function open(reportId?: number) {
    setBusy(true);
    setError('');
    try {
      const r = reportId ? await service.getReport(reportId) : await service.createReport(id, session);
      setReport(r);
      if (!reportId)
        list.reload();
    }
    catch (e) {
      setError(service.readableError(e));
    }
    finally {
      setBusy(false);
    }
  }
  function download() {
    if (!report)
      return;
    const url = URL.createObjectURL(new Blob([report.markdown], { type: 'text/markdown;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'ziwei-' + id + '-report-' + report.id + '.md';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <div><button disabled={busy} onClick={() => void open()}>生成并保存报告</button>{session && <small> 包含会话 #{session}</small>}
    {error && <p role="alert">{error}</p>}
    {list.value ? <div className="reading-actions">{list.value.items.map(r => <button key={r.id} disabled={busy} onClick={() => void open(r.id)}>报告 #{r.id} · {r.created_at}</button>)}</div> : <LoadState {...list} />}
    {report && <article><h3>解读报告 #{report.id}</h3><button onClick={download}>导出 Markdown</button><p className="reading-text">{report.markdown}</p></article>}</div>;
}
