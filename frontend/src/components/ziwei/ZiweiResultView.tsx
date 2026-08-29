/* ============================================================
   紫微斗数 · 专用结果视图（专业命理排盘）
   - 顶部「命盘总断」核心结论卡片
   - 4 个 Tab：命盘总览 / 十二宫详解 / 四化·大限 / 综合论断
   - 命盘总览 = 外圈十二宫方格 + 中央信息卡（参考专业排盘界面）
   - 数据来自 CastResult 的 chart（渲染专用）与 result（分析统计），
     综合论断复用 report.sections（后端已生成的排盘文本）。
   ============================================================ */
import { useState, useRef, useLayoutEffect } from 'react';
import type { CastResult, ReportSection } from '@/types/engine';

/* ---------- 煞星集合（用于着色，其余辅星作吉星处理） ---------- */
const SHA_STARS = new Set([
  '擎羊', '陀罗', '火星', '铃星', '地空', '地劫',
  '天刑', '天姚', '阴煞', '劫煞', '孤辰', '寡宿',
  '破碎', '大耗', '蜚廉', '天虚', '天哭', '丧门',
  '吊客', '白虎', '官符', '天月', '月煞', '天煞',
]);

/* ---------- 四化配色 ---------- */
const SIHUA_COLOR: Record<string, string> = {
  禄: '#2EAA6F', 权: '#6B3FA0', 科: '#3A7BD5', 忌: '#C94040',
};

/* ---------- 地支 → 宫格区域（顺时针方形排盘：巳顶左→午→未→申顶右→酉→戌→亥→子→丑→寅底左→卯→辰） ---------- */
const ZHI_AREA: Record<string, string> = {
  巳: 'si', 午: 'wu', 未: 'wei', 申: 'shen',
  辰: 'chen', 酉: 'you',
  卯: 'mao', 戌: 'xu',
  寅: 'yin', 丑: 'chou', 子: 'zi', 亥: 'hai',
};

/* ---------- 通用卡片 ---------- */
const Card = ({ title, children, extra }: { title?: string; children: React.ReactNode; extra?: React.ReactNode }) => (
  <div style={{
    background: 'var(--card-bg)', borderRadius: 'var(--radius)', boxShadow: 'var(--shadow-sm)',
    padding: '14px 16px', marginBottom: 12,
  }}>
    {title && (
      <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text)', marginBottom: 10, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        {title}{extra}
      </div>
    )}
    {children}
  </div>
);

/* ---------- 标签 ---------- */
const Tag = ({ text, color, bg }: { text: string; color?: string; bg?: string }) => (
  <span style={{
    display: 'inline-block', fontSize: 11, padding: '2px 8px', borderRadius: 8,
    background: bg || (color ? `${color}22` : 'var(--purple-bg)'),
    color: color || 'var(--purple-primary)', margin: '2px 4px 2px 0',
  }}>{text}</span>
);

/* ---------- 键值行 ---------- */
const Row = ({ label, value }: { label: string; value?: React.ReactNode }) => (
  <div style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: '1px dashed var(--border-light)', fontSize: 13 }}>
    <span style={{ color: 'var(--text-muted)' }}>{label}</span>
    <span style={{ color: 'var(--text)', fontWeight: 600, textAlign: 'right' }}>{value || '—'}</span>
  </div>
);

/* ---------- 星曜标签（主星紫 / 煞星红 / 辅吉金） ---------- */
const StarTag = ({ name, kind }: { name: string; kind: 'main' | 'aux' }) => {
  let color = 'var(--gold)';
  if (kind === 'main') color = 'var(--purple-primary)';
  else if (SHA_STARS.has(name)) color = '#C94040';
  return (
    <span style={{
      display: 'inline-block', fontSize: 11, lineHeight: 1.5, padding: '1px 7px', borderRadius: 7,
      background: `${color}1A`, color, fontWeight: kind === 'main' ? 800 : 600, margin: '2px 3px 2px 0',
    }}>{name}</span>
  );
};

/* ---------- 四化标签 ---------- */
const SihuaTag = ({ text }: { text: string }) => {
  // text 形如 "紫微化权"
  const m = text.match(/化(.)$/);
  const hua = m ? m[1] : '';
  const color = SIHUA_COLOR[hua] || 'var(--purple-primary)';
  return (
    <span style={{
      display: 'inline-block', fontSize: 10.5, padding: '1px 6px', borderRadius: 6,
      background: `${color}1A`, color, fontWeight: 700, margin: '2px 3px 2px 0',
    }}>{text}</span>
  );
};

type TabKey = 'overview' | 'palaces' | 'sihua' | 'verdict';
const TABS: { key: TabKey; label: string }[] = [
  { key: 'overview', label: '命盘总览' },
  { key: 'palaces', label: '十二宫详解' },
  { key: 'sihua', label: '四化·大限' },
  { key: 'verdict', label: '综合论断' },
];

export default function ZiweiResultView({ result }: { result: CastResult }) {
  const [tab, setTab] = useState<TabKey>('overview');

  const chart: any = (result.chart || {}) as any;
  const raw: any = (result.result || {}) as any;
  const report: any = (result.report || {}) as any;

  const gongData: Record<string, any> = raw.gong_data || chart.gong_data || {};
  const daXian: any[] = raw.da_xian || chart.da_xian || [];
  const wuxingJuName: string = raw.wuxing_ju_name || chart.wuxing_ju || '';
  const mingGongZhi: any = raw.ming_gong_zhi;
  const shenGongZhi: any = raw.shen_gong_zhi;
  const ziweiZhi: any = raw.ziwei_zhi;
  const tianfuZhi: any = raw.tianfu_zhi;
  const nianGan: string = raw.nian_gan || '';
  const dayGz: string = raw.day_gz || '';
  const genderCn: string = raw.gender_cn || '';
  const shichenZhi: string = raw.shichen_zhi || '';
  const datetime: string = raw.datetime || '';
  const name: string = raw.name || '匿名';
  const birthPlace: string = raw.birth_place || '';

  const getGong = (zhi: any) => gongData[String(zhi)] || {};
  const zhiName = (zhi: any) => getGong(zhi).zhi || '';
  const gongNameOf = (zhi: any) => getGong(zhi).gong_name || '';

  /* 聚合四化：禄/权/科/忌 */
  const sihuaList: { star: string; hua: string; gong: string; zhi: string }[] = [];
  Object.values(gongData).forEach((g: any) => {
    (g.sihua || []).forEach((pair: any) => {
      const star = Array.isArray(pair) ? pair[0] : pair.star;
      const hua = Array.isArray(pair) ? pair[1] : pair.hua;
      if (star && hua) sihuaList.push({ star, hua, gong: g.gong_name, zhi: g.zhi });
    });
  });
  const byHua: Record<string, typeof sihuaList> = { 禄: [], 权: [], 科: [], 忌: [] };
  sihuaList.forEach((x) => { if (byHua[x.hua]) byHua[x.hua].push(x); });

  /* 命宫/身宫/紫微/天府 信息 */
  const mg = getGong(mingGongZhi);
  const sg = getGong(shenGongZhi);
  const zv = getGong(ziweiZhi);
  const tf = getGong(tianfuZhi);

  /* 焦点宫：用于「三方四正」联动高亮，默认命宫 */
  const [focusZhi, setFocusZhi] = useState<any>(mingGongZhi);
  const focusGong: any = getGong(focusZhi);
  const focusSfz: any = focusGong.sanfang_sizheng || {};
  const focusZhiIdxSet: Set<number> = new Set(focusSfz.sizheng_zhi_idx || []);
  const focusBenZhi: any = focusGong.zhi_idx;
  const focusDuiZhi: any = focusSfz.sizheng_zhi_idx ? focusSfz.sizheng_zhi_idx[3] : undefined;
  const roleOf = (zhiIdx: any): 'ben' | 'san' | 'dui' | '' => {
    if (!focusZhiIdxSet.size) return '';
    if (zhiIdx === focusBenZhi) return 'ben';
    if (zhiIdx === focusDuiZhi) return 'dui';
    return 'san';
  };

  /* 测量每宫中心坐标（提升到此层，进入总览 Tab 时测量一次，切换焦点不重测、不闪烁） */
  const gridWrapRef = useRef<HTMLDivElement>(null);
  const [centers, setCenters] = useState<Record<number, { x: number; y: number }>>({});
  useLayoutEffect(() => {
    const wrap = gridWrapRef.current;
    if (!wrap) return;
    const compute = () => {
      const base = wrap.getBoundingClientRect();
      const c: Record<number, { x: number; y: number }> = {};
      wrap.querySelectorAll<HTMLElement>('[data-zhi-idx]').forEach((el) => {
        const idx = Number(el.dataset.zhiIdx);
        const r = el.getBoundingClientRect();
        c[idx] = { x: r.left - base.left + r.width / 2, y: r.top - base.top + r.height / 2 };
      });
      setCenters(c);
    };
    compute();
    window.addEventListener('resize', compute);
    return () => window.removeEventListener('resize', compute);
  }, [tab]);

  /* ---------- 顶部总断 ---------- */
  const ConclusionBanner = () => (
    <div style={{
      background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
      borderRadius: 'var(--radius)', padding: '15px 18px', marginBottom: 12, color: '#fff',
    }}>
      <div style={{ fontSize: 12, opacity: 0.85 }}>紫微命盘总断</div>
      <div style={{ fontSize: 15, fontWeight: 700, lineHeight: 1.6, margin: '6px 0 12px' }}>
        {name} · {genderCn}命　命宫「{mg.zhi || '—'}」　五行局「{wuxingJuName || '—'}」
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', fontSize: 12 }}>
        <span style={{ background: 'rgba(255,255,255,0.18)', padding: '2px 10px', borderRadius: 10 }}>身宫「{sg.zhi || '—'}」</span>
        <span style={{ background: 'rgba(255,255,255,0.18)', padding: '2px 10px', borderRadius: 10 }}>紫微落「{zv.zhi || '—'}」</span>
        <span style={{ background: 'rgba(255,255,255,0.18)', padding: '2px 10px', borderRadius: 10 }}>天府落「{tf.zhi || '—'}」</span>
      </div>
    </div>
  );

  /* ---------- 宫格单元（含三方四正高亮 + 紫微帝星） ---------- */
  const PalaceCell = ({ g }: { g: any }) => {
    const zhiIdx = g.zhi_idx;
    const dx = daXian.find((d: any) => String(d.zhi_idx) === String(zhiIdx));
    const isZiwei = (g.zhuxing || []).includes('紫微');
    const role = roleOf(zhiIdx);          // '' | 'ben' | 'san' | 'dui'
    const inFocus = role !== '';

    let border = '1px solid var(--border)';
    let bg = 'var(--card-bg)';
    let opacity = 1;
    let boxShadow = 'none';
    if (isZiwei) {                        // 紫微：金边帝星，始终突出
      border = '2px solid var(--gold)';
      bg = '#FBF6E9';
    } else if (inFocus) {
      if (role === 'ben') { border = '2px solid var(--purple-primary)'; bg = 'var(--purple-bg)'; boxShadow = '0 2px 10px rgba(107,63,160,0.18)'; }
      else if (role === 'dui') { border = '2px solid var(--gold)'; bg = '#FBF6E9'; }
      else { border = '1.5px dashed var(--purple-secondary)'; bg = '#F5F0FB'; }
    } else {
      opacity = 0.58;
    }

    return (
      <div onClick={() => setFocusZhi(zhiIdx)} data-zhi-idx={zhiIdx} style={{
        gridArea: ZHI_AREA[g.zhi] || 'auto',
        background: bg, border, borderRadius: 10, padding: '7px 8px', minHeight: 92,
        display: 'flex', flexDirection: 'column', cursor: 'pointer',
        opacity, boxShadow, transition: 'all .15s',
      }}>
        {/* 宫名 + 地支 + 命/身/帝 标记 */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
          <span style={{ fontSize: 12, fontWeight: 800, color: 'var(--text)' }}>{g.gong_name}</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 3 }}>
            {isZiwei && <span style={{ fontSize: 10, color: '#7A5A12', background: 'var(--gold)', borderRadius: 5, padding: '0 5px', fontWeight: 800 }}>帝</span>}
            {g.is_ming && <span style={{ fontSize: 10, color: '#fff', background: 'var(--purple-primary)', borderRadius: 5, padding: '0 5px', fontWeight: 700 }}>命</span>}
            {g.is_shen && <span style={{ fontSize: 10, color: 'var(--purple-secondary)', background: '#EDE3F7', borderRadius: 5, padding: '0 5px', fontWeight: 700 }}>身</span>}
            <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{g.zhi}</span>
          </span>
        </div>
        {/* 主星 */}
        <div style={{ flex: 1 }}>
          {(g.zhuxing || []).map((s: string, i: number) => <StarTag key={`m${i}`} name={s} kind="main" />)}
          {(g.fuxing_shaxing || []).map((s: string, i: number) => <StarTag key={`a${i}`} name={s} kind="aux" />)}
        </div>
        {/* 四化 */}
        {(g.sihua_display || []).length > 0 && (
          <div style={{ marginTop: 3 }}>{(g.sihua_display as string[]).map((t: string, i: number) => <SihuaTag key={`h${i}`} text={t} />)}</div>
        )}
        {/* 大限岁数 */}
        {dx && (
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 3 }}>
            大限 {dx.start_age}~{dx.end_age}岁
          </div>
        )}
      </div>
    );
  };

  /* ---------- Tab 1：命盘总览 ---------- */
  const OverviewTab = () => {
    /* 三方四正连线：三方=本宫+三合(三角虚线)，对宫=本宫+6(金色实线直径)
       centers / gridWrapRef 由父组件测量并提升，避免切换焦点时连线闪烁 */
    const sfzIdx: number[] = focusSfz.sizheng_zhi_idx || [];
    const [bIdx, s1Idx, s2Idx, dIdx] = sfzIdx;
    const lineEls: React.ReactNode[] = [];
    if (bIdx !== undefined && centers[bIdx]) {
      const b = centers[bIdx];
      if (s1Idx !== undefined && s2Idx !== undefined && centers[s1Idx] && centers[s2Idx]) {
        const s1 = centers[s1Idx], s2 = centers[s2Idx];
        const tri: React.CSSProperties = { stroke: 'var(--purple-primary)', strokeWidth: 2, strokeDasharray: '6 4', fill: 'none' };
        lineEls.push(<line key="t1" x1={b.x} y1={b.y} x2={s1.x} y2={s1.y} style={tri} />);
        lineEls.push(<line key="t2" x1={s1.x} y1={s1.y} x2={s2.x} y2={s2.y} style={tri} />);
        lineEls.push(<line key="t3" x1={s2.x} y1={s2.y} x2={b.x} y2={b.y} style={tri} />);
      }
      if (dIdx !== undefined && centers[dIdx]) {
        const d = centers[dIdx];
        lineEls.push(
          <line key="d1" x1={b.x} y1={b.y} x2={d.x} y2={d.y}
            style={{ stroke: 'var(--gold)', strokeWidth: 3, strokeLinecap: 'round' }} />
        );
      }
      const dot = (idx: number | undefined, color: string, r = 4.5) => {
        if (idx === undefined || !centers[idx]) return null;
        return (
          <circle key={`c${idx}`} cx={centers[idx]!.x} cy={centers[idx]!.y} r={r}
            style={{ fill: color, stroke: '#fff', strokeWidth: 1.4 }} />
        );
      };
      lineEls.push(dot(bIdx, 'var(--purple-primary)'));
      lineEls.push(dot(s1Idx, '#9E7BC8'));
      lineEls.push(dot(s2Idx, '#9E7BC8'));
      lineEls.push(dot(dIdx, 'var(--gold)'));
    }

    return (
    <div>
      <div ref={gridWrapRef} style={{ position: 'relative', maxWidth: 480, margin: '0 auto' }}>
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gridTemplateAreas: `"si wu wei shen" "chen info info you" "mao info info xu" "yin chou zi hai"`,
        gap: 6,
      }}>
        {Object.values(gongData).map((g: any, i: number) => <PalaceCell key={i} g={g} />)}
        {/* 中央信息卡 */}
        <div style={{
          gridArea: 'info', background: 'linear-gradient(160deg, #F5F0FB, #FBFAFE)',
          border: '1px solid var(--border)', borderRadius: 12, padding: '12px 14px',
          display: 'flex', flexDirection: 'column', justifyContent: 'center',
          position: 'relative', zIndex: 4,
        }}>
          <div style={{ fontSize: 16, fontWeight: 800, color: 'var(--purple-primary)', textAlign: 'center' }}>{name}</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', textAlign: 'center', marginBottom: 8 }}>
            {genderCn}命 · {wuxingJuName} · {shichenZhi}时
          </div>
          <Row label="公历" value={datetime} />
          <Row label="命宫" value={mg.zhi ? `${mg.zhi}（${mg.gong_name}）` : '—'} />
          <Row label="身宫" value={sg.zhi ? `${sg.zhi}（${sg.gong_name}）` : '—'} />
          <Row label="紫微" value={zv.zhi || '—'} />
          <Row label="天府" value={tf.zhi || '—'} />
          <Row label="年干" value={nianGan || '—'} />
          <Row label="日柱" value={dayGz || '—'} />
          {birthPlace && <Row label="出生地" value={birthPlace} />}
        </div>
      </div>
      {/* 三方四正连线叠加层（不拦截点击） */}
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex: 3, overflow: 'visible' }}>
        {lineEls}
      </svg>
      </div>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', textAlign: 'center', marginTop: 8 }}>
        外圈十二宫顺时针排布（巳→午→未→申→酉→戌→亥→子→丑→寅→卯→辰）
      </div>
      {/* 三方四正 焦点提示 + 图例 */}
      <div style={{
        marginTop: 10, padding: '9px 12px', borderRadius: 'var(--radius)',
        background: 'var(--purple-bg)', border: '1px solid var(--border-light)',
      }}>
        <div style={{ fontSize: 12.5, color: 'var(--text)', textAlign: 'center' }}>
          <b style={{ color: 'var(--purple-primary)' }}>{focusGong.gong_name}</b> 的三方四正：
          <span style={{ marginLeft: 4 }}>
            {(focusSfz.sizheng || []).map((n: string, i: number) => (
              <span key={i} style={{ fontWeight: 700, color: 'var(--purple-primary)' }}>
                {i > 0 && <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}> · </span>}{n}
              </span>
            ))}
          </span>
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, justifyContent: 'center', marginTop: 7, fontSize: 11, color: 'var(--text-muted)' }}>
          <span><span style={{ display: 'inline-block', width: 9, height: 9, border: '2px solid var(--purple-primary)', borderRadius: 2, verticalAlign: 'middle', marginRight: 4 }} />本宫</span>
          <span><span style={{ display: 'inline-block', width: 9, height: 9, border: '1.5px dashed var(--purple-secondary)', borderRadius: 2, verticalAlign: 'middle', marginRight: 4 }} />三合</span>
          <span><span style={{ display: 'inline-block', width: 9, height: 9, border: '2px solid var(--gold)', borderRadius: 2, verticalAlign: 'middle', marginRight: 4 }} />对宫</span>
          <span><span style={{ display: 'inline-block', width: 9, height: 9, border: '2px solid var(--gold)', background: '#FBF6E9', borderRadius: 2, verticalAlign: 'middle', marginRight: 4 }} />紫微·帝星</span>
          <span style={{ color: 'var(--text-light)' }}>点击任意宫可切换焦点</span>
        </div>
      </div>
    </div>
  );
  };

  /* ---------- Tab 2：十二宫详解 ---------- */
  const PalacesTab = () => {
    const ordered = Object.values(gongData).sort(
      (a: any, b: any) => (a.is_ming ? -1 : 0) - (b.is_ming ? -1 : 0)
    );
    return (
      <div>
        {ordered.map((g: any, i: number) => (
          <Card key={i} title={`${g.gong_name}（${g.zhi}）${g.is_ming ? ' ★命宫' : ''}${g.is_shen ? ' ☆身宫' : ''}`}>
            <div style={{ fontSize: 13, lineHeight: 2 }}>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>主星：</span>
                {(g.zhuxing || []).length ? g.zhuxing.map((s: string, j: number) => <StarTag key={j} name={s} kind="main" />) : <span style={{ color: 'var(--text-muted)' }}>—（空宫）</span>}
              </div>
              <div>
                <span style={{ color: 'var(--text-muted)' }}>辅煞：</span>
                {(g.fuxing_shaxing || []).length ? g.fuxing_shaxing.map((s: string, j: number) => <StarTag key={j} name={s} kind="aux" />) : <span style={{ color: 'var(--text-muted)' }}>—</span>}
              </div>
              {(g.sihua_display || []).length > 0 && (
                <div>
                  <span style={{ color: 'var(--text-muted)' }}>四化：</span>
                  {g.sihua_display.map((t: string, j: number) => <SihuaTag key={j} text={t} />)}
                </div>
              )}
            </div>
          </Card>
        ))}
      </div>
    );
  };

  /* ---------- Tab 3：四化·大限 ---------- */
  const SihuaTab = () => (
    <div>
      <Card title="年干四化">
        <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8 }}>
          年干「{nianGan}」四化：禄（进益）· 权（掌控）· 科（声名）· 忌（执滞）
        </div>
        {(['禄', '权', '科', '忌'] as const).map((h) => (
          <div key={h} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '5px 0', borderBottom: '1px dashed var(--border-light)' }}>
            <Tag text={h} color={SIHUA_COLOR[h]} bg={`${SIHUA_COLOR[h]}1A`} />
            <div style={{ fontSize: 13 }}>
              {byHua[h].length ? byHua[h].map((x, j) => (
                <span key={j} style={{ marginRight: 10 }}>
                  <b style={{ color: 'var(--purple-primary)' }}>{x.star}</b>
                  <span style={{ color: 'var(--text-muted)' }}>（{x.gong}·{x.zhi}）</span>
                </span>
              )) : <span style={{ color: 'var(--text-muted)' }}>—</span>}
            </div>
          </div>
        ))}
      </Card>

      <Card title={`大限（${daXian.length} 步 · 十年一宫）`}>
        <div style={{ display: 'flex', overflowX: 'auto', gap: 8, paddingBottom: 4 }}>
          {daXian.map((d: any, i: number) => {
            const g = getGong(d.zhi_idx);
            const isMing = String(d.zhi_idx) === String(mingGongZhi);
            return (
              <div key={i} style={{
                flex: '0 0 auto', width: 116, background: isMing ? 'var(--purple-bg)' : 'var(--card-bg)',
                border: `1px solid ${isMing ? 'var(--purple-primary)' : 'var(--border)'}`,
                borderRadius: 10, padding: '8px 10px',
              }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--purple-primary)' }}>第{d.step}限</div>
                <div style={{ fontSize: 12, color: 'var(--text)', margin: '2px 0' }}>{d.start_age}~{d.end_age}岁</div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{g.zhi}（{g.gong_name}）</div>
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );

  /* ---------- Tab 4：综合论断（复用后端 report.sections） ---------- */
  const VerdictTab = () => {
    const sections: ReportSection[] = report.sections || [];
    if (!sections.length) {
      return <Card><div style={{ fontSize: 13, color: 'var(--text-muted)' }}>暂无解读内容</div></Card>;
    }
    return (
      <div>
        {sections.map((s: ReportSection, i: number) => (
          <Card key={i} title={s.title}>
            <div style={{ fontSize: 13, lineHeight: 1.85, color: 'var(--text)', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
              {s.content}
            </div>
          </Card>
        ))}
      </div>
    );
  };

  /* ---------- 主体 ---------- */
  return (
    <div>
      <ConclusionBanner />

      {/* Tab 切换 */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 12, flexWrap: 'wrap' }}>
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              flex: '1 1 auto', minWidth: 76, padding: '8px 4px', fontSize: 13, fontWeight: 600,
              borderRadius: 'var(--radius)', cursor: 'pointer', transition: 'all .15s',
              background: tab === t.key ? 'var(--purple-primary)' : 'var(--card-bg)',
              color: tab === t.key ? '#fff' : 'var(--text-muted)',
              border: `1px solid ${tab === t.key ? 'var(--purple-primary)' : 'var(--border)'}`,
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && <OverviewTab />}
      {tab === 'palaces' && <PalacesTab />}
      {tab === 'sihua' && <SihuaTab />}
      {tab === 'verdict' && <VerdictTab />}
    </div>
  );
}
