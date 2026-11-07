/* ============================================================
   根组件 — 落地页动画 + 主应用路由
   动画流程：idle（太极轮廓）→ spinning（填充+旋转1s）
            → whiteout（白屏0.2s）→ fadeout（渐变过渡0.5s）→ 主应用
   ============================================================ */
import { useEffect, useState, useCallback, useRef } from 'react';
import { useAppStore } from '@/store/appStore';
import { useAuth } from '@/hooks/useAuth';
import Layout from '@/components/Layout/Layout';
import BaguaCanvas from '@/components/Landing/BaguaCanvas';
import type { AnimationPhase } from '@/components/Landing/BaguaCanvas';
import HomePage from '@/pages/HomePage';
import ClassroomPage from '@/pages/ClassroomPage';
import DivinationPage from '@/pages/DivinationPage';
import PlazaPage from '@/pages/PlazaPage';
import UserCenterPage from '@/pages/UserCenterPage';
import AdminPage from '@/pages/AdminPage';

const PAGE_MAP: Record<string, () => React.ReactElement> = {
  home: HomePage,
  classroom: ClassroomPage,
  divination: DivinationPage,
  plaza: PlazaPage,
  usercenter: UserCenterPage,
  admin: AdminPage,
};

type LandingPhase = 'idle' | 'spinning' | 'whiteout' | 'fadeout';

/* 入口页按固定设计稿尺寸绘制，再整体等比缩放，浏览器缩放时相对位置不变 */
const LANDING_DESIGN_W = 1920;
const LANDING_DESIGN_H = 1080;

function LandingScreen() {
  const enterApp = useAppStore((s) => s.enterApp);
  const [phase, setPhase] = useState<LandingPhase>('idle');
  const [removed, setRemoved] = useState(false);
  const [scale, setScale] = useState(1);
  const timersRef = useRef<ReturnType<typeof setTimeout>[]>([]);

  /* 清理所有定时器 */
  useEffect(() => {
    const timers = timersRef.current;
    return () => { timers.forEach(clearTimeout); };
  }, []);

  /* 计算整体缩放比例：按短边适配，保持设计稿比例锁死 */
  useEffect(() => {
    const computeScale = () => {
      setScale(Math.min(
        window.innerWidth / LANDING_DESIGN_W,
        window.innerHeight / LANDING_DESIGN_H,
      ));
    };
    computeScale();
    window.addEventListener('resize', computeScale);
    return () => window.removeEventListener('resize', computeScale);
  }, []);

  const baguaPhase: AnimationPhase =
    phase === 'idle' ? 'idle' : phase === 'spinning' ? 'spinning' : 'done';

  const handleEnter = useCallback(() => {
    if (phase !== 'idle') return; // 防止重复点击

    setPhase('spinning');

    const t1 = setTimeout(() => setPhase('whiteout'), 1000);
    const t2 = setTimeout(() => setPhase('fadeout'), 1200);
    const t3 = setTimeout(() => {
      setRemoved(true);
      enterApp();
    }, 1700);

    timersRef.current = [t1, t2, t3];
  }, [phase, enterApp]);

  if (removed) return null;

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 10000,
        background: 'radial-gradient(ellipse at center, #3d1e5e 0%, #1a0b2e 55%, #0b0418 100%)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        overflow: 'hidden',
        animation: phase === 'fadeout' ? 'landingFadeOut 0.5s ease forwards' : 'none',
      }}
    >
      {/* 固定设计稿画布：整体等比缩放 */}
      <div
        style={{
          position: 'absolute',
          width: LANDING_DESIGN_W,
          height: LANDING_DESIGN_H,
          left: '50%',
          top: '50%',
          transform: `translate(-50%, -50%) scale(${scale})`,
          transformOrigin: 'center center',
        }}
      >
        {/* 八卦 Canvas */}
        <BaguaCanvas animationPhase={baguaPhase} />

        {/* 标题 */}
        <div
          style={{
            position: 'absolute',
            top: 60,
            left: 0,
            right: 0,
            zIndex: 3,
            textAlign: 'center',
            animation: 'fadeInDown 1.2s ease',
            opacity: phase === 'idle' ? 1 : 0,
            transition: 'opacity 0.3s ease',
          }}
        >
          <h1
            style={{
              fontSize: 54,
              fontWeight: 700,
              color: 'var(--gold)',
              letterSpacing: 8,
              margin: 0,
              textShadow: '0 0 30px rgba(232,193,112,0.6), 0 2px 10px rgba(0,0,0,0.5)',
              fontFamily: 'var(--font-serif)',
            }}
          >
            欢迎来到周易综合术数平台
          </h1>
        </div>

        {/* 居中 "点击进入" 圆形按钮（太极图正中心） */}
        {phase === 'idle' && (
          <div
            onClick={handleEnter}
            style={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              zIndex: 4,
              cursor: 'pointer',
              width: 219,
              height: 219,
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: 'linear-gradient(135deg, #A78BFA 0%, #7C3AED 100%)',
              border: 'none',
              boxShadow:
                 '0 0 30px rgba(124, 58, 237, 0.5), 0 0 60px rgba(124, 58, 237, 0.25), inset 0 0 20px rgba(167, 139, 250, 0.3), inset 0 0 8px rgba(255,255,255,0.05)',
              animation: 'landingEntryPulse 2.6s ease-in-out infinite',
              userSelect: 'none',
              WebkitUserSelect: 'none',
              transition: 'transform 0.18s ease, box-shadow 0.18s ease',
            }}
            onMouseEnter={(e) => {
              const el = e.currentTarget as HTMLDivElement;
              el.style.transform = 'translate(-50%, -50%) scale(1.06)';
              el.style.boxShadow =
                '0 0 32px rgba(140,165,255,0.7), 0 0 64px rgba(100,120,220,0.45), inset 0 0 20px rgba(180,200,255,0.35)';
            }}
            onMouseLeave={(e) => {
              const el = e.currentTarget as HTMLDivElement;
              el.style.transform = 'translate(-50%, -50%) scale(1)';
              el.style.boxShadow =
                '0 0 24px rgba(120,140,240,0.55), 0 0 48px rgba(80,100,200,0.35), inset 0 0 16px rgba(160,180,255,0.25)';
            }}
          >
            <span
              style={{
                fontFamily: 'var(--font-serif)',
                fontSize: 18,
                fontWeight: 700,
                color: '#FFFFFF',
                letterSpacing: 4,
                textShadow: '0 1px 6px rgba(0,0,0,0.35)',
              }}
            >
              点击进入
            </span>
          </div>
        )}

        {/* 页脚 */}
        <div
          style={{
            position: 'absolute',
            bottom: 18,
            left: 0,
            right: 0,
            zIndex: 2,
            textAlign: 'center',
            color: 'rgba(255,255,255,0.45)',
            fontSize: 12,
            letterSpacing: 1,
            opacity: phase === 'idle' ? 1 : 0,
            transition: 'opacity 0.3s ease',
          }}
        >
          © 周易综合术数平台 v4 · 新架构版
        </div>
      </div>

      {/* 白屏遮罩 */}
      {(phase === 'whiteout' || phase === 'fadeout') && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            zIndex: 100,
            background: '#FFFFFF',
            animation: phase === 'whiteout'
              ? 'landingWhiteout 0.2s ease forwards'
              : 'none',
            opacity: phase === 'fadeout' ? 1 : undefined,
          }}
        />
      )}

    </div>
  );
}

function AppContent() {
  const { showLanding, activeTab } = useAppStore();
  const { restoreLogin } = useAuth();
  const [justEntered, setJustEntered] = useState(false);

  useEffect(() => {
    restoreLogin();
  }, [restoreLogin]);

  /* 标记首次进入主应用（用于入场动画） */
  useEffect(() => {
    if (!showLanding) {
      setJustEntered(true);
      const timer = setTimeout(() => setJustEntered(false), 600);
      return () => clearTimeout(timer);
    }
  }, [showLanding]);

  if (showLanding) {
    return <LandingScreen />;
  }

  const PageComponent = PAGE_MAP[activeTab] || HomePage;

  return (
    <div style={justEntered ? { animation: 'mainAppFadeIn 0.5s ease' } : undefined}>
      <Layout>
        <div style={{ animation: 'fadeTab 0.25s ease' }} key={activeTab}>
          <PageComponent />
        </div>
      </Layout>
    </div>
  );
}

export default function App() {
  return <AppContent />;
}
