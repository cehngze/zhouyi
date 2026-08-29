/* ============================================================
   术数 Tab — 排盘中心（核心模块）
   每日运势 + 三板块分类 + 引擎卡片网格
   ============================================================ */
import { useEngines } from '@/hooks/useEngines';
import { useAppStore } from '@/store/appStore';
import EngineCard from '@/components/common/EngineCard';
import Icon from '@/components/common/Icon';
import { SECTION_MAP, type EngineSection, type Engine } from '@/types/engine';

const SECTION_TABS: { key: EngineSection | 'all'; icon: string; label: string }[] = [
  { key: 'all', icon: 'grid', label: '全部' },
  { key: 'mingli', icon: 'user', label: '命理术数' },
  { key: 'fengshui', icon: 'fengshui', label: '风水阳宅' },
  { key: 'yuce', icon: 'divination', label: '周易预测' },
];

export default function DivinationPage() {
  const { engines, loading, activeSection, setActiveSection } = useEngines();
  const openCastPanel = useAppStore((s) => s.openCastPanel);
  const pendingCastCustomerId = useAppStore((s) => s.pendingCastCustomerId);
  const setPendingCastCustomer = useAppStore((s) => s.setPendingCastCustomer);

  const now = new Date();
  const yi = ['祭祀', '祈福', '开光', '求嗣', '解除'];
  const ji = ['嫁娶', '安葬', '动土', '破土'];
  const daySpirits = ['青龙', '明堂', '天刑', '朱雀', '金匮', '天德', '白虎', '玉堂', '天牢', '玄武', '司命', '勾陈'];

  const handleEngineClick = (engine: Engine) => {
    /* 若来自档案页跳转，携带待绑定档案ID，消费后清除 */
    openCastPanel(engine, pendingCastCustomerId);
    if (pendingCastCustomerId) setPendingCastCustomer(null);
  };

  return (
    <div>
      {/* Daily fortune bar */}
      <div style={{
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        color: '#fff', padding: '16px 20px 20px', borderRadius: '0 0 18px 18px', marginBottom: 12,
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 14, marginBottom: 10 }}>
          <span style={{ fontSize: 18, fontWeight: 600 }}>{now.getFullYear()}年{now.getMonth() + 1}月{now.getDate()}日</span>
          <span style={{ fontSize: 13, opacity: 0.9 }}>农历六月初一</span>
        </div>
        <div style={{ fontSize: 12, opacity: 0.9, marginBottom: 12 }}>
          🐴 丙午年 · 星座：摩羯座 · 值日神：{daySpirits[now.getDay()]}
        </div>
        <div style={{ display: 'flex', gap: 16, fontSize: 13, background: 'rgba(255,255,255,0.15)', borderRadius: 10, padding: '10px 14px', backdropFilter: 'blur(4px)' }}>
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 11, opacity: 0.85, marginBottom: 4 }}>✅ 宜</div>
            <div>{yi.join('、')}</div>
          </div>
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 11, opacity: 0.85, marginBottom: 4 }}>⛔ 忌</div>
            <div>{ji.join('、')}</div>
          </div>
        </div>
      </div>

      {/* Section tabs */}
      <div style={{ display: 'flex', gap: 8, padding: '12px 0 4px', overflowX: 'auto' }}>
        {SECTION_TABS.map((tab) => (
          <div key={tab.key} onClick={() => setActiveSection(tab.key)} style={{
            flex: 1, minWidth: 96, padding: '10px 12px', borderRadius: 'var(--radius)',
            background: activeSection === tab.key
              ? 'linear-gradient(135deg, rgba(232,193,112,0.1), rgba(232,193,112,0.02))'
              : 'var(--card-bg)',
            boxShadow: 'var(--shadow)', textAlign: 'center', cursor: 'pointer',
            border: activeSection === tab.key ? '2px solid var(--gold)' : '2px solid transparent',
            transition: 'all 0.25s',
          }}>
            <div style={{ display: 'flex', justifyContent: 'center', color: activeSection === tab.key ? 'var(--gold-dark)' : 'var(--purple-primary)' }}>
              <Icon name={tab.icon} size={20} />
            </div>
            <div style={{ fontSize: 13, marginTop: 4, fontWeight: 600, color: 'var(--text)' }}>{tab.label}</div>
          </div>
        ))}
      </div>

      {/* Engine grid */}
      {loading ? (
        <div style={{ textAlign: 'center', color: 'var(--text-light)', padding: '30px 0' }}>📡 加载中...</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 14, padding: '16px 0' }}>
          {engines.map((engine) => (
            <EngineCard key={engine.id} engine={engine} onClick={handleEngineClick} />
          ))}
        </div>
      )}
    </div>
  );
}
