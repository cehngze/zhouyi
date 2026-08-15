/* ============================================================
   主应用布局容器
   ============================================================ */
import type { ReactNode } from 'react';
import TopNav from './TopNav';
import AiPanel from '@/components/AiAssistant/AiPanel';
import CastPanel from '@/components/common/CastPanel';

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', background: 'var(--bg)' }}>
      <TopNav />
      <main style={{
        marginTop: 'var(--nav-height)',
        flex: 1,
        maxWidth: 'var(--content-max-width)',
        marginLeft: 'auto',
        marginRight: 'auto',
        padding: '0 var(--content-padding) 20px',
        width: '100%',
        boxSizing: 'border-box',
      }}>
        {children}
      </main>
      <AiPanel />
      <CastPanel />
    </div>
  );
}
