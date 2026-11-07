/* ============================================================
   四柱八字 · 专用结果视图（专业命理报告）
   - 顶部「命局总断」核心结论卡片
   - 4 个 Tab：基本信息 / 基本命盘 / 专业细盘 / 大运流盘
   - 「基本命盘」Tab 采用传统八字命盘风格（参考图样式）
   ============================================================ */
import { useState } from 'react';
import type { CastResult } from '@/types/engine';

/* 五行配色 */
const WX_COLOR: Record<string, string> = {
  金: '#9AA7B2', 木: '#3FAE5A', 水: '#3B82D6', 火: '#E0533D', 土: '#C99A4A',
};
const WX_ORDER = ['金', '木', '水', '火', '土'];

const POS_LABEL: Record<string, string> = { year: '年柱', month: '月柱', day: '日柱', hour: '时柱' };
const POS_ORDER = ['year', 'month', 'day', 'hour'];

/* 安全转数组：后端可能返回字符串或数组（如 wangshuai.yong 可能是 '水' 或 ['水','木']） */
const toArr = (x: any): string[] =>
  Array.isArray(x) ? x : (x === null || x === undefined || x === '' ? [] : [String(x)]);

type TabKey = 'info' | 'chart' | 'pro' | 'yun' | 'life';
const TABS: { key: TabKey; label: string }[] = [
  { key: 'info', label: '基本信息' },
  { key: 'chart', label: '基本命盘' },
  { key: 'pro', label: '专业细盘' },
  { key: 'yun', label: '大运流盘' },
  { key: 'life', label: '人生解读' },
];

/* 通用卡片 */
const Card = ({ title, children, extra }: { title?: string; children: React.ReactNode; extra?: React.ReactNode }) => (
  <div style={{
    background: 'var(--card-bg)', borderRadius: 'var(--radius)', boxShadow: 'var(--shadow-sm)',
    padding: '14px 16px', marginBottom: 12,
  }}>
    {title && <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text)', marginBottom: 10, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>{title}{extra}</div>}
    {children}
  </div>
);

/* 标签 */
const Tag = ({ text, color, bg }: { text: string; color?: string; bg?: string }) => (
  <span style={{
    display: 'inline-block', fontSize: 11, padding: '2px 8px', borderRadius: 8,
    background: bg || (color ? `${color}22` : 'var(--purple-bg)'),
    color: color || 'var(--purple-primary)', margin: '2px 4px 2px 0',
  }}>{text}</span>
);

/* 吉凶标签 */
const LEVEL_COLOR: Record<string, string> = { 吉: '#2FA86A', 平: '#9A8568', 凶: '#D9534F' };
const LevelTag = ({ level }: { level?: string }) => {
  if (!level) return null;
  const c = LEVEL_COLOR[level] || '#9A8568';
  return <span style={{ display: 'inline-block', fontSize: 11, padding: '1px 8px', borderRadius: 8, background: `${c}1A`, color: c, fontWeight: 700, border: `1px solid ${c}55` }}>{level}</span>;
};

/* ============================================================
   传统八字命盘组件（参考图风格）
   4 列网格：年柱 | 月柱 | 日主 | 时柱
   每列显示：天干 / 地支 / 十神 / 藏干 / 纳音 / 空亡
   底部：五行分析
   ============================================================ */
function TraditionalBaziChart({
  pillars,
  cangGan,
  shishen,
  nayin,
  kongwang,
  lifeStages,
  wx,
  dayGan,
  dayZhi,
  dayWx,
  wangshuai,
  pattern,
  animal,
  birth,
}: {
  pillars: Record<string, string>;
  cangGan: any;
  shishen: any;
  nayin: any;
  kongwang: string[];
  lifeStages: any;
  wx: Record<string, number>;
  dayGan: string;
  dayZhi: string;
  dayWx: string;
  wangshuai: any;
  pattern: any;
  animal: string;
  birth: any;
}) {
  const maxWx = Math.max(...Object.values(wx), 1);

  const cgFull = (pos: string) =>
    (['本气', '中气', '余气'] as const).map((lv) => {
      const arr: string[] = cangGan?.[pos]?.[lv] || [];
      const g = arr[0];
      if (!g) return null;
      const s = shishen[`${pos}_zhi_${lv}_0`] || '';
      return { lv, g, s };
    }).filter((x) => x !== null);

  const isDay = (pos: string) => pos === 'day';

  return (
    <div>
      {/* 八字命盘标题 */}
      <div style={{
        textAlign: 'center', marginBottom: 14,
        padding: '10px 0 6px',
        borderBottom: '2px solid var(--gold)',
        position: 'relative',
      }}>
        <div style={{
          fontSize: 20, fontWeight: 800, letterSpacing: 6,
          color: 'var(--purple-primary)',
          fontFamily: 'var(--font-serif)',
        }}>
          八字命盘
        </div>
        <div style={{
          fontSize: 11, color: 'var(--text-muted)', marginTop: 4,
          letterSpacing: 2,
        }}>
          {birth.solar || ''}　{animal ? `生肖：${animal}` : ''}
        </div>
      </div>

      {/* 四柱八字网格（传统风格） */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)',
        border: '2px solid var(--purple-primary)',
        borderRadius: 12, overflow: 'hidden',
        marginBottom: 14,
      }}>
        {POS_ORDER.map((pos) => {
          const gan = pillars[pos]?.[0] || '';
          const zhi = pillars[pos]?.[1] || '';
          const isCenter = isDay(pos);
          return (
            <div key={pos} style={{
              borderLeft: pos === 'year' ? 'none' : '1px solid rgba(107,63,160,0.2)',
              background: isCenter
                ? 'linear-gradient(180deg, rgba(107,63,160,0.12), rgba(107,63,160,0.04))'
                : 'transparent',
              position: 'relative',
            }}>
              {/* 柱名（年柱/月柱/日主/时柱） */}
              <div style={{
                textAlign: 'center', padding: '6px 0 4px',
                background: isCenter
                  ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
                  : 'rgba(107,63,160,0.06)',
                color: isCenter ? '#fff' : 'var(--purple-primary)',
                fontSize: 12, fontWeight: 700, letterSpacing: 2,
              }}>
                {POS_LABEL[pos]}
                {isCenter && <span style={{ fontSize: 10, opacity: 0.8, marginLeft: 4 }}>（日主）</span>}
              </div>

              {/* 天干（大字） */}
              <div style={{
                textAlign: 'center', padding: '10px 0 2px',
                fontSize: 30, fontWeight: 800,
                fontFamily: 'var(--font-serif)',
                color: isCenter ? 'var(--purple-primary)' : 'var(--text)',
                letterSpacing: 2,
              }}>
                {gan}
              </div>

              {/* 天干十神 */}
              <div style={{
                textAlign: 'center', padding: '0 0 4px',
                fontSize: 11, color: 'var(--purple-secondary)',
                fontWeight: 600,
              }}>
                {shishen[`${pos}_gan`] || ''}
              </div>

              {/* 地支（大字） */}
              <div style={{
                textAlign: 'center', padding: '4px 0 2px',
                fontSize: 28, fontWeight: 700,
                fontFamily: 'var(--font-serif)',
                color: isCenter ? 'var(--purple-primary)' : 'var(--text)',
                letterSpacing: 2,
              }}>
                {zhi}
              </div>

              {/* 分隔线 */}
              <div style={{
                height: 1, background: 'linear-gradient(90deg, transparent, rgba(107,63,160,0.15), transparent)',
                margin: '4px 12px',
              }} />

              {/* 藏干 */}
              <div style={{
                textAlign: 'center', padding: '4px 4px 2px',
                fontSize: 11, lineHeight: 1.6, color: 'var(--text-muted)',
              }}>
                {cgFull(pos).map((item: any, i: number) => (
                  <span key={i} style={{ margin: '0 2px' }}>
                    {item.g}
                    <span style={{ color: 'var(--purple-secondary)', fontSize: 10 }}>{item.s}</span>
                    {i < cgFull(pos).length - 1 ? ' ' : ''}
                  </span>
                ))}
                {cgFull(pos).length === 0 && <span style={{ color: 'var(--border)' }}>—</span>}
              </div>

              {/* 纳音 */}
              <div style={{
                textAlign: 'center', padding: '2px 4px',
                fontSize: 11, color: 'var(--text-light)',
              }}>
                {nayin?.[pos] || '—'}
              </div>

              {/* 空亡（仅日柱显示） */}
              {isCenter && kongwang?.length > 0 && (
                <div style={{
                  textAlign: 'center', padding: '2px 4px 6px',
                  fontSize: 10, color: 'var(--danger)',
                }}>
                  空亡：{kongwang.join('、')}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* 五行分析 */}
      <div style={{
        background: 'var(--card-bg)', borderRadius: 'var(--radius)',
        boxShadow: 'var(--shadow-sm)', padding: '14px 16px', marginBottom: 12,
      }}>
        <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text)', marginBottom: 10 }}>
          五行分析
        </div>

        {/* 五行柱状图 */}
        <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', height: 80, marginBottom: 10 }}>
          {WX_ORDER.map((wxName) => {
            const val = wx[wxName] || 0;
            const pct = maxWx > 0 ? (val / maxWx) * 100 : 0;
            return (
              <div key={wxName} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100%', justifyContent: 'flex-end' }}>
                <span style={{ fontSize: 11, fontWeight: 700, color: WX_COLOR[wxName], marginBottom: 4 }}>{val.toFixed(1)}</span>
                <div style={{
                  width: '70%', height: `${Math.max(pct, 4)}%`,
                  background: `linear-gradient(to top, ${WX_COLOR[wxName]}, ${WX_COLOR[wxName]}99)`,
                  borderRadius: '4px 4px 0 0',
                  transition: 'height 0.3s',
                  minHeight: 4,
                }} />
                <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text)', marginTop: 4 }}>{wxName}</span>
              </div>
            );
          })}
        </div>

        {/* 旺衰/格局/用神摘要 */}
        <div style={{
          display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8,
          paddingTop: 8, borderTop: '1px solid var(--border-light)',
          fontSize: 12, color: 'var(--text-muted)',
        }}>
          <div>
            <span style={{ color: 'var(--text-light)' }}>日主旺衰：</span>
            <span style={{ fontWeight: 600, color: 'var(--text)' }}>
              {wangshuai?.conclusion || '—'}
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>格局：</span>
            <span style={{ fontWeight: 600, color: 'var(--text)' }}>
              {pattern?.pattern_name || '—'}
            </span>
          </div>
          <div>
            <span style={{ color: 'var(--text-light)' }}>日主：</span>
            <span style={{ fontWeight: 600, color: WX_COLOR[dayWx] || 'var(--text)' }}>
              {dayGan}{dayZhi}（{dayWx}）
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================
   主组件
   ============================================================ */
export default function BaziResultView({ result }: { result: CastResult }) {
  const [tab, setTab] = useState<TabKey>('chart');

  const chart: any = (result.chart || {}) as any;
  const raw: any = (result.result || {}) as any;

  const pillars: Record<string, string> = chart.pillars || raw.pillars || {};
  const cangGan: any = chart.cang_gan || raw.cang_gan || {};
  const shishen: any = chart.shishen || raw.shishen || {};
  const lifeStages: any = chart.life_stages || raw.life_stages || {};
  const shensha: any = chart.shensha || raw.shensha || {};
  const dayun: any[] = (chart.dayun || raw.dayun?.dayun) ?? [];
  const liunian: any[] = (chart.liunian || raw.dayun?.liunian) ?? [];
  const liuyue: any[] = chart.liuyue || raw.liuyue || [];
  const nayin: any = chart.nayin || raw.nayin || {};
  const kongwang: string[] = chart.kong_wang || raw.kong_wang || [];
  const animal: string = chart.animal || raw.animal || '';
  const wx: Record<string, number> = raw.wx_count || {};
  const wangshuai: any = raw.wangshuai || {};
  const pattern: any = raw.pattern || {};
  const hechong: any = raw.he_chong || {};
  const birth: any = raw.birth_info || {};
  const summary: any =
    chart.summary && Object.keys(chart.summary || {}).length
      ? chart.summary
      : (raw.summary || {});
  const liuqin: any[] = chart.liuqin || raw.liuqin || [];
  const extra: any = chart.extra_pillars || raw.extra_pillars || {};
  const tiaohuo: any = chart.tiaohuo || raw.tiaohuo || {};
  const dayGan = raw.day_gan || pillars.day?.[0] || '';
  const dayZhi = raw.day_zhi || pillars.day?.[1] || '';
  const dayWx = raw.day_wx || '';

  const curYear = new Date().getFullYear();
  const birthYear = birth.solar ? parseInt((birth.solar as string).match(/(\d+)年/)?.[1] || '0', 10) : 0;
  const curAge = birthYear ? curYear - birthYear : 0;

  const tg = (pos: string) => shishen[`${pos}_gan`] || '';
  const cgList = (pos: string) =>
    (['本气', '中气', '余气'] as const).map((lv) => {
      const arr: string[] = cangGan?.[pos]?.[lv] || [];
      const g = arr[0];
      const s = g ? shishen[`${pos}_zhi_${lv}_0`] || '' : '';
      return { lv, g, s };
    }).filter((x) => x.g);

  /* ---------- 核心结论卡片 ---------- */
  const ConclusionBanner = () => (
    <div style={{
      background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
      borderRadius: 'var(--radius)', padding: '16px 18px', marginBottom: 12, color: '#fff',
    }}>
      <div style={{ fontSize: 12, opacity: 0.85 }}>命局总断</div>
      <div style={{ fontSize: 15, fontWeight: 700, lineHeight: 1.6, margin: '6px 0 12px' }}>
        {summary?.结论 || summary?.overview || (
          pattern?.pattern_name
            ? `${pattern.pattern_name}格局，${wangshuai?.conclusion || '身弱'}，${pattern.reason?.slice(0, 40) || ''}`
            : '八字命盘已生成，详见下方专业分析'
        )}
      </div>
      <div style={{ display: 'flex', gap: 16, fontSize: 12, opacity: 0.9 }}>
        <span>日主：{dayGan}{dayZhi}（{dayWx}）</span>
        <span>生肖：{animal}</span>
        {pattern?.pattern_name && <span>格局：{pattern.pattern_name}</span>}
      </div>
    </div>
  );

  /* ---------- Tab 切换栏 ---------- */
  const TabBar = () => (
    <div style={{
      display: 'flex', background: 'var(--card-bg)', borderRadius: 10, padding: 3,
      boxShadow: 'var(--shadow-sm)', marginBottom: 12, overflow: 'hidden',
    }}>
      {TABS.map((t) => (
        <div key={t.key} onClick={() => setTab(t.key)} style={{
          flex: 1, textAlign: 'center', padding: '8px 0', fontSize: 13,
          fontWeight: tab === t.key ? 700 : 500, borderRadius: 8, cursor: 'pointer',
          transition: 'all 0.2s',
          color: tab === t.key ? '#fff' : 'var(--text-muted)',
          background: tab === t.key
            ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
            : 'transparent',
        }}>{t.label}</div>
      ))}
    </div>
  );

  /* ---------- 基本信息 Tab ---------- */
  const InfoTab = () => (
    <div>
      <ConclusionBanner />

      {/* 出生信息 */}
      <Card title="出生信息">
        <div style={{ fontSize: 13, lineHeight: 2, color: 'var(--text)' }}>
          {birth.solar && <div>📅 公历：{birth.solar}</div>}
          {birth.lunar && <div>🌙 农历：{birth.lunar}</div>}
          {birth.gender && <div>👤 性别：{birth.gender}</div>}
          {birth.location && <div>📍 出生地：{birth.location}</div>}
        </div>
      </Card>

      {/* 命局概要 */}
      <Card title="命局概要">
        <div style={{ fontSize: 13, lineHeight: 2, color: 'var(--text)' }}>
          <div>四柱：{pillars.year}{pillars.month}{pillars.day}{pillars.hour}</div>
          <div>日主：{dayGan}{dayZhi}（{dayWx}）</div>
          <div>生肖：{animal}</div>
          <div>格局：{pattern?.pattern_name || '—'} {pattern?.pattern_type ? `（${pattern.pattern_type}）` : ''}</div>
          <div>日主旺衰：{wangshuai?.conclusion || '—'}（{wangshuai?.score || '?'}分）</div>
        </div>
      </Card>

      {/* 五行统计 */}
      <Card title="五行统计">
        <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
          {WX_ORDER.map((wxName) => {
            const val = wx[wxName] || 0;
            const maxWxVal = Math.max(...Object.values(wx), 1);
            const pct = (val / maxWxVal) * 100;
            return (
              <div key={wxName} style={{ flex: 1, textAlign: 'center' }}>
                <div style={{
                  width: '100%', height: 60, borderRadius: 6,
                  background: `linear-gradient(to top, ${WX_COLOR[wxName]}, ${WX_COLOR[wxName]}55)`,
                  position: 'relative', overflow: 'hidden',
                }}>
                  <div style={{
                    position: 'absolute', bottom: 0, left: 0, right: 0,
                    height: `${Math.max(pct, 4)}%`,
                    background: WX_COLOR[wxName],
                    borderRadius: '0 0 6px 6px',
                    transition: 'height 0.3s',
                  }} />
                </div>
                <div style={{ fontSize: 12, fontWeight: 700, color: WX_COLOR[wxName], marginTop: 4 }}>{val.toFixed(1)}</div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{wxName}</div>
              </div>
            );
          })}
        </div>
        <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.7 }}>
          <div>最旺：{wangshuai?.most || '—'}　最弱：{wangshuai?.least || '—'}</div>
          {toArr(wangshuai?.yong).length > 0 && <div>喜用：{toArr(wangshuai?.yong).join('、')}</div>}
          {toArr(wangshuai?.ji).length > 0 && <div>忌仇：{toArr(wangshuai?.ji).join('、')}</div>}
        </div>
      </Card>

      {/* 大运概要 */}
      {dayun.length > 0 && (
        <Card title="大运概要">
          <div style={{ fontSize: 12, lineHeight: 1.8, color: 'var(--text-muted)' }}>
            {dayun.slice(0, 4).map((dy: any, i: number) => (
              <div key={i} style={{
                display: 'flex', gap: 8, padding: '4px 0',
                borderBottom: i < 3 ? '1px solid var(--border-light)' : 'none',
                fontWeight: dy.active ? 700 : 400,
                color: dy.active ? 'var(--purple-primary)' : 'var(--text-muted)',
              }}>
                <span style={{ width: 40 }}>{dy.key}</span>
                <span style={{ width: 56, fontWeight: 700, fontFamily: 'var(--font-serif)' }}>{dy.gz}</span>
                <span style={{ width: 60 }}>{dy.stage}</span>
                <span style={{ flex: 1 }}>{dy.tg}</span>
                {dy.active && <span style={{ color: 'var(--gold)', fontWeight: 700 }}>● 当前</span>}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );

  /* ---------- 基本命盘 Tab（传统风格） ---------- */
  const ChartTab = () => (
    <div>
      <TraditionalBaziChart
        pillars={pillars}
        cangGan={cangGan}
        shishen={shishen}
        nayin={nayin}
        kongwang={kongwang}
        lifeStages={lifeStages}
        wx={wx}
        dayGan={dayGan}
        dayZhi={dayZhi}
        dayWx={dayWx}
        wangshuai={wangshuai}
        pattern={pattern}
        animal={animal}
        birth={birth}
      />

      {/* 命局总断摘要 */}
      <Card title="命局总断">
        <div style={{ fontSize: 13, lineHeight: 1.8, color: 'var(--text)' }}>
          {summary?.结论 || summary?.overview || (
            <>
              <div>【四柱】{pillars.year}{pillars.month}{pillars.day}{pillars.hour}</div>
              <div>【日主】{dayGan}{dayZhi}（{dayWx}）　【生肖】{animal}</div>
              <div>【格局】{pattern?.pattern_name || '—'} {pattern?.pattern_type ? `（${pattern.pattern_type}）` : ''}</div>
              <div>【旺衰】{wangshuai?.conclusion || '—'}（{wangshuai?.score || '?'}分）</div>
              {toArr(wangshuai?.yong).length > 0 && <div>【喜用】{toArr(wangshuai?.yong).join('、')}　【忌仇】{toArr(wangshuai?.ji).join('、') || '—'}</div>}
            </>
          )}
        </div>
      </Card>
    </div>
  );

  /* ---------- 专业细盘 Tab ---------- */
  const ProTab = () => (
    <div>
      <ConclusionBanner />

      {/* 四柱命盘表格 */}
      <Card title="四柱命盘">
        <BaziGrid pillars={pillars} cangGan={cangGan} shishen={shishen} lifeStages={lifeStages} nayin={nayin} />
      </Card>

      {/* 五行统计 */}
      <Card title="五行统计（含藏干）">
        <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
          {WX_ORDER.map((wxName) => {
            const val = wx[wxName] || 0;
            const maxWxVal = Math.max(...Object.values(wx), 1);
            const pct = (val / maxWxVal) * 100;
            return (
              <div key={wxName} style={{ flex: 1, textAlign: 'center' }}>
                <div style={{
                  width: '100%', height: 60, borderRadius: 6,
                  background: `${WX_COLOR[wxName]}22`,
                  position: 'relative', overflow: 'hidden',
                }}>
                  <div style={{
                    position: 'absolute', bottom: 0, left: 0, right: 0,
                    height: `${Math.max(pct, 4)}%`,
                    background: `linear-gradient(to top, ${WX_COLOR[wxName]}, ${WX_COLOR[wxName]}99)`,
                    borderRadius: '0 0 6px 6px',
                    transition: 'height 0.3s',
                  }} />
                </div>
                <div style={{ fontSize: 12, fontWeight: 700, color: WX_COLOR[wxName], marginTop: 4 }}>{val.toFixed(1)}</div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{wxName}</div>
              </div>
            );
          })}
        </div>
        <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.7 }}>
          <div>最旺：{wangshuai?.most || '—'}　最弱：{wangshuai?.least || '—'}</div>
          {toArr(wangshuai?.yong).length > 0 && <div>喜用：{toArr(wangshuai?.yong).join('、')}　忌仇：{toArr(wangshuai?.ji).join('、') || '—'}</div>}
        </div>
      </Card>

      {/* 旺衰分析 */}
      {wangshuai?.score !== undefined && (
        <Card title="旺衰分析">
          <div style={{ fontSize: 13, lineHeight: 2, color: 'var(--text)' }}>
            <div>总分：{wangshuai.score} 分（令分 {wangshuai.ling_score || 0} + 地分 {wangshuai.di_score || 0} + 势分 {wangshuai.shi_score || 0}）</div>
            <div>结论：{wangshuai.conclusion || '—'}</div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
              注：令分（得月令40分）、地分（地支藏干30分）、势分（天干生扶30分）
            </div>
          </div>
        </Card>
      )}

      {/* 格局 */}
      {pattern?.pattern_name && (
        <Card title="格局">
          <div style={{ fontSize: 13, lineHeight: 1.8, color: 'var(--text)' }}>
            <div>{pattern.pattern_name}（{pattern.pattern_type || '—'}）</div>
            {pattern.reason && <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>{pattern.reason}</div>}
          </div>
        </Card>
      )}

      {/* 合冲刑害 */}
      {hechong && Object.keys(hechong).length > 0 && (
        <Card title="合冲刑害 · 空亡">
          <HeChongList hechong={hechong} kongwang={kongwang} />
        </Card>
      )}

      {/* 纳音 */}
      {nayin && Object.keys(nayin).length > 0 && (
        <Card title="纳音">
          <div style={{ fontSize: 13, lineHeight: 2, color: 'var(--text)' }}>
            {POS_ORDER.map((pos) => (
              <div key={pos}>{POS_LABEL[pos]}：{nayin[pos] || '—'}</div>
            ))}
          </div>
        </Card>
      )}

      {/* 十神六亲 */}
      {liuqin.length > 0 && (
        <Card title="十神六亲">
          <div style={{ fontSize: 12, lineHeight: 1.8, color: 'var(--text)' }}>
            {liuqin.map((x: any, i: number) => (
              <div key={i}>{x.pos} {x.ganzhi}：{x.shishen}（{x.liuqin}）· {x.root}</div>
            ))}
          </div>
        </Card>
      )}

      {/* 胎元/命宫/身宫 */}
      {extra && (extra.taiyuan || extra.minggong || extra.shengong) && (
        <Card title="胎元 · 命宫 · 身宫">
          <div style={{ fontSize: 13, lineHeight: 2, color: 'var(--text)' }}>
            {extra.taiyuan && <div>胎元：{extra.taiyuan}（受孕之基）</div>}
            {extra.minggong && <div>命宫：{extra.minggong}（先天禀赋·性格根基）</div>}
            {extra.shengong && <div>身宫：{extra.shengong}（后天作为·行运所依）</div>}
          </div>
        </Card>
      )}
    </div>
  );

  /* ---------- 大运流盘 Tab ---------- */
  const YunTab = () => (
    <div>
      <ConclusionBanner />

      {/* 大运 */}
      {dayun.length > 0 && (
        <Card title="大运">
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 8 }}>
            {raw.dayun?.forward === true ? '顺排' : raw.dayun?.forward === false ? '逆排' : ''}
            {dayun[0]?.start_age != null ? ` · 约 ${dayun[0].start_age} 岁起运（精确到分钟）` : ''}
          </div>
          <YunTable rows={dayun} />
        </Card>
      )}

      {/* 流年 */}
      {liunian.length > 0 && (
        <Card title="近 10 年流年">
          <YunTable rows={liunian} compact />
        </Card>
      )}

      {/* 流月 */}
      {liuyue.length > 0 && (
        <Card title="当前流月">
          <YunTable rows={liuyue} compact />
        </Card>
      )}

      {dayun.length === 0 && liunian.length === 0 && (
        <Card title="大运流年">
          <div style={{ fontSize: 13, color: 'var(--text-muted)', textAlign: 'center', padding: '20px 0' }}>
            暂无大运流年数据
          </div>
        </Card>
      )}
    </div>
  );

  /* ---------- 人生解读 Tab（性格/事业/财运/婚姻/健康） ---------- */
  const LifeReadingTab = () => {
    const items: { key: string; label: string }[] = [
      { key: '结论', label: '命局总断' },
      { key: '性格', label: '性格' },
      { key: '事业', label: '事业' },
      { key: '财运', label: '财运' },
      { key: '婚姻', label: '婚姻' },
      { key: '健康', label: '健康' },
    ];
    const hasData = items.some((it) => summary?.[it.key]);
    if (!hasData) {
      return (
        <Card title="人生解读">
          <div style={{ fontSize: 13, color: 'var(--text-muted)', textAlign: 'center', padding: '20px 0' }}>
            暂无人生解读数据
          </div>
        </Card>
      );
    }
    return (
      <div>
        {items.map((it) => {
          const txt = summary?.[it.key];
          if (!txt) return null;
          return (
            <Card key={it.key} title={it.label}>
              <div style={{ fontSize: 13, lineHeight: 1.9, color: 'var(--text)' }}>{txt}</div>
            </Card>
          );
        })}
      </div>
    );
  };

  /* ======== 渲染 ======== */
  return (
    <div>
      <TabBar />

      {tab === 'info' && <InfoTab />}
      {tab === 'chart' && <ChartTab />}
      {tab === 'pro' && <ProTab />}
      {tab === 'yun' && <YunTab />}
      {tab === 'life' && <LifeReadingTab />}
    </div>
  );
}

/* ============================================================
   四柱命盘网格（统一表格）
   ============================================================ */
function BaziGrid({
  pillars,
  cangGan,
  shishen,
  lifeStages,
  nayin,
}: {
  pillars: Record<string, string>;
  cangGan: any;
  shishen: any;
  lifeStages: any;
  nayin: any;
}) {
  const rows = [
    { label: '天干', render: (pos: string) => {
      const g = pillars[pos]?.[0] || '';
      return (
        <div style={{ fontSize: 22, fontWeight: 700, fontFamily: 'var(--font-serif)', color: 'var(--text)' }}>
          {g}
          <span style={{ fontSize: 11, color: 'var(--purple-secondary)', marginLeft: 4, fontWeight: 600 }}>
            {shishen[`${pos}_gan`] || ''}
          </span>
        </div>
      );
    }},
    { label: '地支', render: (pos: string) => (
      <div style={{ fontSize: 20, fontWeight: 700, fontFamily: 'var(--font-serif)', color: 'var(--text)' }}>
        {pillars[pos]?.[1] || ''}
      </div>
    )},
    { label: '本气', render: (pos: string) => {
      const arr: string[] = cangGan?.[pos]?.本气 || [];
      const g = arr[0];
      if (!g) return <span style={{ fontSize: 11, color: 'var(--border)' }}>—</span>;
      const s = shishen[`${pos}_zhi_本气_0`] || '';
      return <span style={{ fontSize: 13, fontWeight: 600 }}>{g}<span style={{ fontSize: 11, color: 'var(--purple-secondary)' }}>{s}</span></span>;
    }},
    { label: '中气', render: (pos: string) => {
      const arr: string[] = cangGan?.[pos]?.中气 || [];
      const g = arr[0];
      if (!g) return <span style={{ fontSize: 11, color: 'var(--border)' }}>—</span>;
      const s = shishen[`${pos}_zhi_中气_0`] || '';
      return <span style={{ fontSize: 13, fontWeight: 600 }}>{g}<span style={{ fontSize: 11, color: 'var(--purple-secondary)' }}>{s}</span></span>;
    }},
    { label: '余气', render: (pos: string) => {
      const arr: string[] = cangGan?.[pos]?.余气 || [];
      const g = arr[0];
      if (!g) return <span style={{ fontSize: 11, color: 'var(--border)' }}>—</span>;
      const s = shishen[`${pos}_zhi_余气_0`] || '';
      return <span style={{ fontSize: 13, fontWeight: 600 }}>{g}<span style={{ fontSize: 11, color: 'var(--purple-secondary)' }}>{s}</span></span>;
    }},
    { label: '星运', render: (pos: string) => <span style={{ fontSize: 12 }}>{lifeStages[pos]?.xingyun}</span> },
    { label: '自坐', render: (pos: string) => <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{lifeStages[pos]?.zizuo}</span> },
    { label: '纳音', render: (pos: string) => <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{nayin?.[pos]}</span> },
  ];

  return (
    <div style={{ border: '1px solid var(--border-light)', borderRadius: 10, overflow: 'hidden' }}>
      {rows.map((r, ri) => (
        <div key={r.label} style={{
          display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)',
          borderTop: ri === 0 ? 'none' : '1px solid var(--border-light)',
        }}>
          {POS_ORDER.map((pos) => (
            <div key={pos} style={{
              padding: ri === 0 ? '6px 4px' : '8px 4px',
              textAlign: 'center',
              borderLeft: pos === 'year' ? 'none' : '1px solid var(--border-light)',
              background: pos === 'day' ? 'rgba(107,63,160,0.06)' : 'transparent',
            }}>
              {ri === 0 && (
                <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-muted)', marginBottom: 4 }}>
                  {POS_LABEL[pos]}{pos === 'day' ? '（日主）' : ''}
                </div>
              )}
              {r.render(pos)}
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

/* ============================================================
   合冲刑害列表
   ============================================================ */
function HeChongList({ hechong, kongwang }: { hechong: any; kongwang: string[] }) {
  const map: [string, string, (x: any) => string][] = [
    ['gan_he', '天干五合', (x) => `${x.gan_a}${x.gan_b}化${x.hua_wx}`],
    ['zhi_liu_he', '地支六合', (x) => `${x.zhi_a}${x.zhi_b}化${x.hua_wx}`],
    ['zhi_san_he', '地支三合', (x) => `${x.pos.join('')}（${x.zhi.join('')}）化${x.hua_wx}`],
    ['zhi_hui_ju', '地支三会', (x) => `${x.pos.join('')}（${x.zhi.join('')}）会${x.hua_wx}`],
    ['zhi_liu_chong', '地支六冲', (x) => `${x.zhi_a}冲${x.zhi_b}`],
    ['zhi_hai', '地支相害', (x) => `${x.zhi_a}害${x.zhi_b}`],
  ];
  const items: React.ReactNode[] = [];
  for (const [k, label, fmt] of map) {
    const arr = hechong?.[k] || [];
    if (arr.length) items.push(<div key={k} style={{ fontSize: 13, marginBottom: 4 }}><b style={{ color: 'var(--purple-primary)' }}>{label}：</b>{(arr as any[]).map((x, i) => <span key={i} style={{ marginRight: 10 }}>{fmt(x)}</span>)}</div>);
  }
  if (kongwang?.length) items.push(<div key="kw" style={{ fontSize: 13, marginBottom: 4 }}><b style={{ color: 'var(--purple-primary)' }}>空亡：</b>{kongwang.join('、')}（日旬空亡）</div>);
  if (!items.length) items.push(<div key="none" style={{ fontSize: 13, color: 'var(--text-muted)' }}>命局无明显合冲刑害（以五行旺衰论）</div>);
  return <div>{items}</div>;
}

/* ============================================================
   大运/流年表格
   ============================================================ */
function YunTable({ rows, compact }: { rows: any[]; compact?: boolean }) {
  return (
    <div style={{ border: '1px solid var(--border-light)', borderRadius: 10, overflow: 'hidden' }}>
      {rows.map((r, i) => (
        <div key={i} style={{
          display: 'block', padding: '8px 10px',
          borderTop: i === 0 ? 'none' : '1px solid var(--border-light)',
          background: r.active ? 'rgba(107,63,160,0.10)' : 'transparent',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ width: compact ? 44 : 56, fontSize: 12, color: 'var(--text-muted)', flexShrink: 0 }}>{r.key}</span>
            <span style={{ width: 48, fontSize: 16, fontWeight: 700, fontFamily: 'var(--font-serif)' }}>{r.gz}</span>
            <span style={{ width: 44, fontSize: 12, color: 'var(--purple-primary)' }}>{r.tg}</span>
            <span style={{ width: 40, fontSize: 12 }}>{r.stage}</span>
            <LevelTag level={r.level} />
            <div style={{ flex: 1, minWidth: 0, overflow: 'hidden', textAlign: 'right' }}>
              {(r.shensha || []).slice(0, 2).map((s: string) => <Tag key={s} text={s} color="#C8983A" />)}
            </div>
            {r.extra && <span style={{ fontSize: 12, color: 'var(--text-muted)', flexShrink: 0, marginLeft: 6 }}>{r.extra}</span>}
            {r.active && <span style={{ fontSize: 11, color: 'var(--purple-primary)', fontWeight: 700, flexShrink: 0 }}>● 当前</span>}
          </div>
          {r.reason && <div style={{ fontSize: 11, color: 'var(--text-light)', marginTop: 4, paddingLeft: 2, lineHeight: 1.5 }}>{r.reason}</div>}
        </div>
      ))}
    </div>
  );
}
