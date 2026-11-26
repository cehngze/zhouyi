import { fetchRecords, saveRecord, type DivinationRecord } from '@/api/records';
import SourceResult from './SourceResult';
import { useEffect, useRef, useState } from 'react';
import BirthForm, { type BirthFormState } from './source/BirthForm';
import ChartBoard from './source/ChartBoard';
import InsightPanel from './source/InsightPanel';
import type { ZiweiChart, Palace } from './source/lib/types';
import { castEngine } from '@/api/engines';
import { fetchProfile } from '@/api/profiles';
import { useAppStore } from '@/store/appStore';
import type { CastResult } from '@/types/engine';
import { makeZiweiRecord, profileToZiweiBirth, hasZiHourAssumption, ZI_HOUR_NOTICE } from './persistence';
import { KnowledgeCenter } from './KnowledgeCenter';
import './source.css';
import './source-utilities.css';

export default function ZiweiWorkspace({ onClose, customerId = null }: { onClose: () => void; customerId?: number | null }) {
  const [history, setHistory] = useState<DivinationRecord[] | null>(null);
  const [knowledgeOpen,setKnowledgeOpen]=useState(false);
  const [openedRecord, setOpenedRecord] = useState<DivinationRecord | null>(null);
  const [historyError, setHistoryError] = useState('');
  const historyEpoch = useRef(0);
  const input = useRef<BirthFormState | null>(null);
  const [chart, setChart] = useState<ZiweiChart | null>(null);
  const [palace, setPalace] = useState<Palace | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [calendar, setCalendar] = useState('solar');
  const [leap, setLeap] = useState(false);
  const [brightness, setBrightness] = useState('default');
  const [lateZishi, setLateZishi] = useState('next-day');
  const [unknownTime, setUnknownTime] = useState(false);
  const [leapMonth, setLeapMonth] = useState('split');
  const [initialData, setInitialData] = useState<Partial<BirthFormState>>({});
  const [profileLoading, setProfileLoading] = useState(customerId != null);
  const [profileError, setProfileError] = useState(false);
  const [birthPlace, setBirthPlace] = useState('');
  const [response, setResponse] = useState<CastResult | null>(null);
  const submitted = useRef<Record<string, unknown> | null>(null);
  const submittedCustomer = useRef<number | null>(null);
  const requestEpoch = useRef(0);
  const [sharePublic, setSharePublic] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedId, setSavedId] = useState<number | null>(null);
  const saved = savedId != null;
  const [saveError, setSaveError] = useState('');

  const user = useAppStore(s => s.user);
  useEffect(() => {
    // 客户切换使在途排盘失效；命盘、输入与客户关联必须来自同一会话。
    requestEpoch.current += 1;
    setChart(null); setResponse(null); setSavedId(null); setSaving(false); setBusy(false);
    setSharePublic(false); setError(''); setSaveError('');
    setCalendar('solar'); setLeap(false);
    submitted.current = null; submittedCustomer.current = null;
    setInitialData({}); setBirthPlace(''); setUnknownTime(false);
    setProfileError(false);
    if (customerId == null) { setProfileLoading(false); return; }
    input.current = null;
    let cancelled = false;
    setProfileLoading(true);
    fetchProfile(customerId).then(profile => {
      if (cancelled) return;
      const birth = profileToZiweiBirth(profile);
      setInitialData(birth); setUnknownTime(birth.unknownTime === true);
      setBirthPlace(profile.birth_place || '');
    }).catch(() => { if (!cancelled) { setProfileError(true); setError('档案读取失败，已暂停排盘，请关闭后重新进入。'); } })
      .finally(() => { if (!cancelled) setProfileLoading(false); });
    return () => { cancelled = true; requestEpoch.current += 1; };
  }, [customerId, user?.id]);
  useEffect(() => {
    historyEpoch.current += 1; setHistory(null); setOpenedRecord(null); setHistoryError('');
    return () => { historyEpoch.current += 1; };
  }, [customerId, user?.id]);
  async function loadHistory() {
    const epoch = ++historyEpoch.current;
    setHistoryError(''); setOpenedRecord(null);
    try {
      const data = await fetchRecords({ engine_type: 'ziwei', ...(customerId != null ? { customer_id: customerId } : {}), limit: 50 });
      if (epoch === historyEpoch.current) setHistory(data.records);
    } catch { if (epoch === historyEpoch.current) setHistoryError('历史记录读取失败，请重试。'); }
  }
  async function save() {
    if (!response || !submitted.current || saving || saved) return;
    const epoch = requestEpoch.current;
    setSaving(true); setSaveError('');
    try {
      const result = await saveRecord(makeZiweiRecord(response, submitted.current, submittedCustomer.current, sharePublic));
      if (epoch !== requestEpoch.current) return;
      setSavedId(result.record_id);
    } catch { if (epoch === requestEpoch.current) setSaveError('保存失败，请稍后重试。'); }
    finally { if (epoch === requestEpoch.current) setSaving(false); }
  }
  async function submit() {
    if (profileLoading || profileError) return;
    if (!input.current) return;
    const f = input.current;
    if (f.gender !== 'male' && f.gender !== 'female') { setError('请选择并确认性别后排盘'); return; }
    const epoch = ++requestEpoch.current;
    const activeCustomerId = customerId;
    setBusy(true); setError('');
    try {
      // 不使用来源 Demo 表单的简化时辰值：保留原始钟表时间，由内部计算服务统一校正。
      const inputData = {
        year: Number(f.year), month: Number(f.month), day: Number(f.day),
        ...(f.unknownTime ? { unknown_time: true, time_assumption: 'zi-hour' }
          : { hour: Number(f.clockHour), minute: Number(f.clockMinute) }), gender: f.gender,
        name: f.name, birth_place: birthPlace || [f.province, f.city].filter(Boolean).join(' '),
        ...(f.province ? { longitude: f.longitude } : {}),
        calendar_type: calendar, is_leap_month: leap,
        school_config: { brightnessSchool: brightness, lateZishi, leapMonth },
      };
      const response = await castEngine('ziwei', { input_data: inputData });
      if (epoch !== requestEpoch.current) return;
      const value = response.result.source_chart as ZiweiChart | undefined;
      if (!value?.palaces) throw new Error('计算服务没有返回完整来源命盘');
      setChart(value); setPalace(null);
      setResponse(response); submitted.current = structuredClone(inputData); submittedCustomer.current = activeCustomerId;
      setSavedId(null); setSharePublic(false); setSaveError('');
    } catch (e) { if (epoch === requestEpoch.current) setError(e instanceof Error ? e.message : '排盘失败'); }
    finally { if (epoch === requestEpoch.current) setBusy(false); }
  }
  return <div className="ziwei-source" style={{ position: 'fixed', inset: 12, zIndex: 2100, overflow: 'auto', background: 'var(--card-bg)', padding: 20, borderRadius: 12 }}>
    <button onClick={onClose}>关闭紫微排盘</button>
    <h2>紫微斗数 · 来源算法排盘</h2>
    <p>使用 ziwei-doushu 原生算法排盘。</p>
    {user&&<button onClick={()=>setKnowledgeOpen(v=>!v)}>{knowledgeOpen?'收起紫微知识中心':'打开紫微知识中心'}</button>}
    {knowledgeOpen&&<KnowledgeCenter/>}
    {user && <button onClick={() => void loadHistory()}>查看紫微历史记录</button>}
    {historyError && <p role="alert">{historyError}</p>}
    {history && <section aria-label="紫微历史记录"><button onClick={() => { historyEpoch.current += 1; setHistory(null); setOpenedRecord(null); }}>关闭历史记录</button>{history.length === 0 && <p>暂无紫微记录。</p>}{history.map(record => <button key={record.id} onClick={() => setOpenedRecord(record)}>查看记录 #{record.id}</button>)}{openedRecord && <SourceResult key={openedRecord.id} recordId={openedRecord.id} result={{ result: openedRecord.result_data || {} } as CastResult} />}</section>}
    {error && <p role="alert" style={{ color: 'var(--danger)' }}>{error}</p>}
    {chart ? <><button onClick={() => setChart(null)}>重新排盘</button><div><label><input type="checkbox" checked={sharePublic} disabled={saved || saving} onChange={e => setSharePublic(e.target.checked)} />公开为云案例（将分享出生资料与命盘，请确认已获得本人同意）</label><button onClick={() => void save()} disabled={!user || saved || saving}>{saving ? '保存中…' : saved ? '已保存排盘记录' : '保存排盘记录'}</button>{!user && <p>登录后可保存排盘记录。</p>}{customerId != null && <p>已关联档案 #{customerId}</p>}{saveError && <p role="alert">{saveError}</p>}</div>{hasZiHourAssumption(response?.result.source_chart) && <p role="status">{ZI_HOUR_NOTICE}</p>}<ChartBoard chart={chart} onPalaceSelect={setPalace} /><InsightPanel recordId={user ? savedId : null} selectedPalace={palace} />{palace && <section><h3>{palace.name}</h3><p>{palace.stars.map(s => `${s.name}${s.siHua ? `化${s.siHua}` : ''}`).join(' · ')}</p></section>}</> : <>
      <label>历法<select value={calendar} onChange={e => setCalendar(e.target.value)}><option value="solar">公历</option><option value="lunar">农历</option></select></label>
      {calendar === 'lunar' && <label><input type="checkbox" checked={leap} onChange={e => setLeap(e.target.checked)} />闰月</label>}
      <label>亮度流派<select value={brightness} onChange={e => setBrightness(e.target.value)}>{['default','QS','XD1','ZZ','XD2'].map(v => <option key={v}>{v}</option>)}</select></label>
      <label>晚子时<select disabled={unknownTime} value={lateZishi} onChange={e => setLateZishi(e.target.value)}><option value="next-day">视为次日</option><option value="current-day">视为当日</option><option value="all-current">日时均当日</option><option value="day-cur-time-next">日当日、时次日</option></select></label>
      {unknownTime && <p role="status">未知出生时间按照子时假设排盘，不应用晚子时日期偏移。</p>}
      <label>闰月规则<select value={leapMonth} onChange={e => setLeapMonth(e.target.value)}><option value="split">十五日分半</option><option value="prev-month">归本月</option><option value="next-month">归下月</option></select></label>
      <label>出生地点<input aria-label="出生地点备注" value={birthPlace} onChange={e => setBirthPlace(e.target.value)} /></label>
      {profileLoading ? <p role="status">正在读取关联档案…</p> : profileError ? <p>无法加载此档案，排盘已暂停。</p> : <BirthForm calendarType={calendar as 'solar' | 'lunar'} initialData={initialData} loading={busy} onFormSave={value => { input.current = value; setUnknownTime(value.unknownTime); }} onSubmit={() => void submit()} />}
    </>}
  </div>;
}
