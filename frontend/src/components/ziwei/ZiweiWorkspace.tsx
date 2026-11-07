import { useRef, useState } from 'react';
import BirthForm, { type BirthFormState } from './source/BirthForm';
import ChartBoard from './source/ChartBoard';
import InsightPanel from './source/InsightPanel';
import type { ZiweiChart, Palace } from './source/lib/types';
import { castEngine } from '@/api/engines';
import './source.css';
import './source-utilities.css';

export default function ZiweiWorkspace({ onClose }: { onClose: () => void }) {
  const input = useRef<BirthFormState | null>(null);
  const [chart, setChart] = useState<ZiweiChart | null>(null);
  const [palace, setPalace] = useState<Palace | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [calendar, setCalendar] = useState('solar');
  const [leap, setLeap] = useState(false);
  const [brightness, setBrightness] = useState('default');
  const [lateZishi, setLateZishi] = useState('next-day');
  const [leapMonth, setLeapMonth] = useState('split');
  async function submit() {
    if (!input.current) return;
    const f = input.current;
    if (f.unknownTime) { setError('完整排盘需要已知出生时间，请填写时间。'); return; }
    setBusy(true); setError('');
    try {
      // 不使用来源 Demo 表单的简化时辰值：保留原始钟表时间，由内部计算服务统一校正。
      const response = await castEngine('ziwei', { input_data: {
        year: Number(f.year), month: Number(f.month), day: Number(f.day),
        hour: Number(f.clockHour), minute: Number(f.clockMinute), gender: f.gender,
        name: f.name, ...(f.province ? { longitude: f.longitude } : {}),
        calendar_type: calendar, is_leap_month: leap,
        school_config: { brightnessSchool: brightness, lateZishi, leapMonth },
      } });
      const value = response.result.source_chart as ZiweiChart | undefined;
      if (!value?.palaces) throw new Error('计算服务没有返回完整来源命盘');
      setChart(value); setPalace(null);
    } catch (e) { setError(e instanceof Error ? e.message : '排盘失败'); }
    finally { setBusy(false); }
  }
  return <div className="ziwei-source" style={{ position: 'fixed', inset: 12, zIndex: 2100, overflow: 'auto', background: 'var(--card-bg)', padding: 20, borderRadius: 12 }}>
    <button onClick={onClose}>关闭紫微排盘</button>
    <h2>紫微斗数 · 来源算法排盘</h2>
    <p>采用 ziwei-doushu 原生算法；不包含来源商业断语和 AI 服务。</p>
    {error && <p role="alert" style={{ color: 'var(--danger)' }}>{error}</p>}
    {chart ? <><button onClick={() => setChart(null)}>重新排盘</button><ChartBoard chart={chart} onPalaceSelect={setPalace} /><InsightPanel chart={chart} selectedPalace={palace} />{palace && <section><h3>{palace.name}</h3><p>{palace.stars.map(s => `${s.name}${s.siHua ? `化${s.siHua}` : ''}`).join(' · ')}</p></section>}</> : <>
      <label>历法<select value={calendar} onChange={e => setCalendar(e.target.value)}><option value="solar">公历</option><option value="lunar">农历</option></select></label>
      {calendar === 'lunar' && <label><input type="checkbox" checked={leap} onChange={e => setLeap(e.target.checked)} />闰月</label>}
      <label>亮度流派<select value={brightness} onChange={e => setBrightness(e.target.value)}>{['default','QS','XD1','ZZ','XD2'].map(v => <option key={v}>{v}</option>)}</select></label>
      <label>晚子时<select value={lateZishi} onChange={e => setLateZishi(e.target.value)}><option value="next-day">视为次日</option><option value="current-day">视为当日</option><option value="all-current">日时均当日</option><option value="day-cur-time-next">日当日、时次日</option></select></label>
      <label>闰月规则<select value={leapMonth} onChange={e => setLeapMonth(e.target.value)}><option value="split">十五日分半</option><option value="prev-month">归本月</option><option value="next-month">归下月</option></select></label>
      <BirthForm calendarType={calendar as 'solar' | 'lunar'} loading={busy} onFormSave={value => { input.current = value; }} onSubmit={() => void submit()} />
    </>}
  </div>;
}
