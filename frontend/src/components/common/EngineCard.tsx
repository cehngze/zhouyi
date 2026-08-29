/* ============================================================
   引擎卡片组件
   ============================================================ */
import type { Engine } from '@/types/engine';
import Icon from './Icon';

interface EngineCardProps {
  engine: Engine;
  onClick: (engine: Engine) => void;
}

export default function EngineCard({ engine, onClick }: EngineCardProps) {
  return (
    <div onClick={() => onClick(engine)} style={{
      background: 'var(--card-bg)', borderRadius: 'var(--radius)',
      boxShadow: 'var(--shadow)', padding: '22px 12px', textAlign: 'center',
      cursor: 'pointer', border: '2px solid transparent',
      transition: 'all 0.2s',
      display: 'flex', flexDirection: 'column', alignItems: 'center',
    }}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'translateY(-2px)';
        e.currentTarget.style.borderColor = 'var(--purple-light)';
        e.currentTarget.style.boxShadow = '0 4px 16px rgba(107,63,160,0.15)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = '';
        e.currentTarget.style.borderColor = 'transparent';
        e.currentTarget.style.boxShadow = 'var(--shadow)';
      }}
    >
      <div style={{
        width: 56, height: 56, borderRadius: '50%',
        background: 'var(--purple-bg)', color: 'var(--purple-primary)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        marginBottom: 12,
      }}>
        <Icon name={engine.icon} size={30} />
      </div>
      <div style={{ fontSize: 15, fontWeight: 600, color: 'var(--text)', marginTop: 2 }}>{engine.name}</div>
    </div>
  );
}
