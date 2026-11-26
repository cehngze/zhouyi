import { useEffect, useRef, useState } from 'react';
import { DataPanel, LoadState, ReportsPanel, RulesPanel } from '../ReadingPanels';
import { KnowledgeCenter } from '../KnowledgeCenter';
import { PalacePanel } from '../PalacePanel';
import { useReading } from '../useReading';
import type { Palace } from './lib/types';
import * as api from '@/api/interpretation';

const tabs = ['13维解读', '十二宫分析', '规则分析', '古籍知识', 'AI 助手', '报告'] as const;
type Tab = typeof tabs[number];

const prompts = ['命格综合', '事业发展', '感情婚姻', '财富分析', '四化关系', '大限和流年'];

function Assistant({ id, question, setQuestion, onSelect }: {
  id: number;
  question: string;
  setQuestion: (s: string) => void;
  onSelect: (id?: number) => void;
}) {
  const sessions = useReading(api.getSessions, id);
  const [current, setCurrent] = useState<api.Session>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState('');
  const [answer, setAnswer] = useState('');
  const inFlight = useRef<AbortController | null>(null);
  useEffect(() => () => { inFlight.current?.abort(); }, []);
  function select(s: api.Session | undefined) { setCurrent(s); onSelect(s?.id); }
  async function run(fn: (signal: AbortSignal) => Promise<void>) {
    if (inFlight.current)
      return;
    const c = new AbortController();
    inFlight.current = c;
    setBusy(true);
    setError('');
    try {
      await fn(c.signal);
    }
    catch (e) {
      if (!c.signal.aborted)
        setError(api.readableError(e));
    }
    finally {
      inFlight.current = null;
      setBusy(false);
    }
  }
  async function send(signal: AbortSignal) {
    const text = question.trim();
    if (!text)
      return;
    const session = current ?? await api.createSession(id);
    if (signal.aborted)
      return;
    select(session);
    setPending(text);
    setAnswer('');
    try {
      await api.sendQuestion(session.id, text, delta => setAnswer(previous => previous + delta), signal);
      setQuestion('');
    }
    finally {
      if (!signal.aborted) {
        // 服务端决定消息是否完整保存，断流或刷新后也以历史会话为准。
        try {
          select(await api.getSession(session.id, signal));
        }
        finally {
          setPending('');
          setAnswer('');
          sessions.reload();
        }
      }
    }
  }
  const ended = current && current.status !== 'open' && current.status !== 'active';
  return <div className="reading-conversation"><div className="reading-actions">
    <button disabled={busy} onClick={() => { select(undefined); setQuestion(''); setError(''); }}>新会话</button>
    {sessions.value ? <label>历史会话 <select aria-label="历史会话" disabled={busy} value={current?.id ?? ''} onChange={e => {
      const value = Number(e.target.value);
      if (value)
        void run(async (signal) => { select(await api.getSession(value, signal)); setQuestion(''); });
      else
        select(undefined);
    }}><option value="">选择会话</option>{sessions.value.items.map(s => <option value={s.id} key={s.id}>#{s.id} {s.title}</option>)}</select></label> : <LoadState {...sessions} />}
    {current && !ended && <button disabled={busy} onClick={() => void run(async (signal) => { await api.closeSession(current.id); select(await api.getSession(current.id, signal)); sessions.reload(); })}>结束会话</button>}
  </div>
    {current && <h3>解读会话 #{current.id}</h3>}
    {current?.messages?.map((m, i) => <div className="reading-excerpt" key={i}><small>{m.role === 'user' ? '我的提问' : 'DeepSeek'} · {m.status}</small><p>{m.content}</p>{m.role === 'assistant' && <small>{m.model} {m.usage?.total_tokens != null && (' · ' + m.usage.total_tokens + ' tokens')}</small>}{!!m.sources?.length && <details><summary>本轮古籍资料</summary>{m.sources.map(s => <p key={s.source_id}>{s.book_title} · {s.chapter_title} · {s.source_id} · {s.source}</p>)}</details>}</div>)}
    {pending && <><p>{pending}</p><div aria-live="polite" className="reading-text">{answer || '等待回答…'}</div></>}
    {error && <p role="alert">{error}</p>}
    {ended ? <p>此会话已结束。历史内容仍可查看和导出。</p> : <>
      <div className="reading-actions">{prompts.map(p => <button key={p} disabled={busy} onClick={() => setQuestion('请结合本盘解读' + p + '，说明所依据的命盘事实和来源。')}>{p}</button>)}</div>
      <form onSubmit={e => { e.preventDefault(); void run(send); }}>
        <label>向 DeepSeek 提问<textarea aria-label="向 DeepSeek 提问" value={question} disabled={busy} onChange={e => setQuestion(e.target.value)} maxLength={1200} rows={3} /></label>
        <button disabled={busy || !question.trim()}>发送提问</button>
      </form></>}
  </div>;
}

function SavedInsights({ id, palace }: {
  id: number;
  palace?: Palace | null;
}) {
  const [tab, setTab] = useState<Tab>('13维解读');
  const [visitedAI, setVisitedAI] = useState(false);
  const [question, setQuestion] = useState('');
  const [session, setSession] = useState<number>();
  const status = useReading(api.getAIStatus, id);
  function open(t: Tab) {
    setTab(t); if (t === 'AI 助手')
      setVisitedAI(true);
  }
  useEffect(() => {
    if (palace) {
      open('十二宫分析');
    }
  }, [palace]);
  return <section className="reading-workbench" aria-label="智能解读工作台">
    <div className="reading-title"><h2>智能解读工作台</h2><span>命盘 #{id}</span></div>
    {status.value && !status.value.configured && <p role="status">AI 深度解读暂未配置，基础排盘、规则分析、知识检索及报告功能不受影响。</p>}
    <nav className="reading-tabs" aria-label="解读工具">{tabs.map(t => <button key={t} aria-pressed={tab === t} onClick={() => open(t)}>{t}</button>)}</nav>
    {tab === '13维解读' && <DataPanel id={id} />}
    {tab === '十二宫分析' && <PalacePanel id={id} branch={palace?.branch} />}
    {tab === '规则分析' && <RulesPanel id={id} />}
    {tab === '古籍知识' && <KnowledgeCenter />}
    {visitedAI && <div hidden={tab !== 'AI 助手'}>
      {!status.value ? <LoadState {...status} /> : status.value.configured ?
        <Assistant id={id} question={question} setQuestion={setQuestion} onSelect={setSession} /> :
        <><p>DeepSeek 尚未配置，AI 深度解读暂不可用。当前可正常使用排盘、基础解读、规则分析、古籍检索及报告功能。</p><button disabled>发送提问</button></>}
    </div>}
    {tab === '报告' && <ReportsPanel id={id} session={session} />}
  </section>;
}
export default function InsightPanel({ recordId, selectedPalace }: {
  recordId?: number | null;
  selectedPalace?: Palace | null;
}) {
  return recordId ? <SavedInsights key={recordId} id={recordId} palace={selectedPalace} /> : <p className="reading-note">保存命盘后可查看13维解读、检索古籍及向 DeepSeek 提问。</p>;
}
