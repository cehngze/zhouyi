/* ============================================================
   顶部导航栏 — Logo 左 / 菜单居中(间距放大) / 搜索与用户右侧
   ============================================================ */
import { useState, useRef, useEffect } from 'react';
import { useAppStore } from '@/store/appStore';
import { useAuth } from '@/hooks/useAuth';
import { PERM_LABELS, type NavTab } from '@/types/engine';
import Icon from '@/components/common/Icon';
import AuthModal from '@/components/common/AuthModal';

const TAB_CONFIG: { key: NavTab; label: string }[] = [
  { key: 'home', label: '首页' },
  { key: 'classroom', label: '课堂' },
  { key: 'divination', label: '术数' },
  { key: 'plaza', label: '广场' },
];

export default function TopNav() {
  const {
    activeTab,
    setActiveTab,
    authModalOpen,
    authModalMode,
    openAuthModal,
    closeAuthModal,
    exitApp,
  } = useAppStore();
  const { user, isLoggedIn, logout } = useAuth();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [searchKw, setSearchKw] = useState('');
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    };
    document.addEventListener('click', handleClick);
    return () => document.removeEventListener('click', handleClick);
  }, []);

  const handleSearch = () => {
    if (!searchKw.trim()) return;
    alert(`🔍 全局搜索: ${searchKw}\n（后续接入真实搜索接口 /api/v1/search）`);
  };

  const menuItems: { label: string; icon: string; tab?: NavTab; action?: () => void }[] = [
    { label: '个人资料', icon: 'user', tab: 'usercenter' },
    { label: '我的权限', icon: 'shield', tab: 'usercenter' },
    { label: '我的记录', icon: 'list', tab: 'home' },
    { label: '学习进度', icon: 'classroom', tab: 'classroom' },
    ...(user?.permission_level === 'admin' || user?.permission_level === 'super_admin'
      ? [{ label: '管理后台', icon: 'gear', action: () => window.open('/admin.html', '_blank') }]
      : []),
  ];

  const handleMenuClick = (item: { tab?: NavTab; action?: () => void }) => {
    if (item.tab) setActiveTab(item.tab);
    if (item.action) item.action();
    setDropdownOpen(false);
  };

  return (
    <>
      <div style={{
        position: 'fixed', top: 0, left: 0, right: 0, height: 'var(--nav-height)',
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        color: '#fff', boxShadow: '0 2px 10px rgba(107,63,160,0.22)', zIndex: 100,
      }}>
        <div style={{
          width: '100%', height: '100%', maxWidth: 'var(--content-max-width)',
          margin: '0 auto', padding: '0 var(--content-padding)',
          display: 'flex', alignItems: 'center', gap: 18,
        }}>
          {/* Logo */}
          <div
            onClick={exitApp}
            title="返回入口页"
            style={{
              display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0, paddingRight: 8,
              borderRight: '1px solid rgba(255,255,255,0.18)', cursor: 'pointer', userSelect: 'none',
            }}
          >
            <div style={{
              width: 38, height: 38, borderRadius: '50%',
              background: 'radial-gradient(circle at 30% 30%, #fff, rgba(255,255,255,0.2))',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              color: 'var(--purple-primary)', fontSize: 20, fontWeight: 800,
              boxShadow: '0 2px 8px rgba(0,0,0,0.18)',
            }}>☯</div>
            <span style={{ fontSize: 18, fontWeight: 800, letterSpacing: 2, fontFamily: 'var(--font-display)', textShadow: '0 1px 3px rgba(0,0,0,0.25)' }}>
              周<em style={{ fontStyle: 'normal', color: 'var(--gold)' }}>易</em>综合
            </span>
          </div>

          {/* 导航菜单：首页到广场均匀分布填充 */}
          <div style={{
            display: 'flex', background: 'rgba(255,255,255,0.12)', padding: 6,
            borderRadius: 30, backdropFilter: 'blur(4px)', flex: 1, justifyContent: 'space-evenly', flexShrink: 0,
          }}>
            {TAB_CONFIG.map((tab) => (
              <div key={tab.key} onClick={() => setActiveTab(tab.key)} style={{
                flex: 1, padding: '10px 16px', fontSize: 14, fontWeight: activeTab === tab.key ? 700 : 500,
                borderRadius: 24, cursor: 'pointer', whiteSpace: 'nowrap', letterSpacing: 1, textAlign: 'center',
                color: activeTab === tab.key ? 'var(--purple-primary)' : 'rgba(255,255,255,0.85)',
                background: activeTab === tab.key ? '#fff' : 'transparent',
                boxShadow: activeTab === tab.key ? '0 2px 8px rgba(0,0,0,0.14)' : 'none',
                transition: 'all 0.25s',
              }}>{tab.label}</div>
            ))}
          </div>

          {/* 搜索框：右侧，宽度 240px */}
          <div style={{
            display: 'flex', alignItems: 'center', background: '#fff', borderRadius: 40,
            padding: '4px 4px 4px 14px', width: 240, height: 40, flexShrink: 0,
            boxShadow: '0 2px 8px rgba(0,0,0,0.12)', boxSizing: 'border-box',
          }}>
            <span style={{ display: 'flex', marginRight: 8, opacity: 0.5, color: 'var(--text)' }}>
              <Icon name="search" size={15} />
            </span>
            <input
              type="text" value={searchKw} onChange={(e) => setSearchKw(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="搜索姓名/备注/标签..."
              style={{ flex: 1, minWidth: 0, border: 'none', outline: 'none', background: 'transparent', fontSize: 13, color: 'var(--text)' }}
            />
            <button onClick={handleSearch} style={{
              background: 'linear-gradient(135deg, var(--gold), var(--gold-dark))',
              color: '#3A1F00', border: 'none', padding: '0 14px', height: 32,
              borderRadius: 30, fontWeight: 700, fontSize: 12, cursor: 'pointer', whiteSpace: 'nowrap',
            }}>搜索</button>
          </div>

          {/* 右侧：公告 + 用户 */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
            <div title="公告" style={{
              width: 36, height: 36, borderRadius: '50%', background: 'rgba(255,255,255,0.12)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              cursor: 'pointer', color: '#fff',
            }}>
              <Icon name="bell" size={18} />
            </div>

            {!isLoggedIn ? (
              <div style={{ display: 'flex', gap: 8 }}>
                <button onClick={() => openAuthModal('register')} style={{
                  padding: '7px 16px', fontSize: 13, fontWeight: 500, borderRadius: 20,
                  cursor: 'pointer', border: '1.5px solid rgba(255,255,255,0.5)',
                  background: 'transparent', color: '#fff',
                }}>注册</button>
                <button onClick={() => openAuthModal('login')} style={{
                  padding: '7px 16px', fontSize: 13, fontWeight: 600, borderRadius: 20,
                  cursor: 'pointer', border: 'none', background: 'var(--gold)', color: '#3A1F00',
                }}>登录</button>
              </div>
            ) : (
              <div ref={dropdownRef} style={{ position: 'relative' }}>
                <div
                  role="button"
                  tabIndex={0}
                  title={user?.username}
                  onClick={(e) => { e.stopPropagation(); setDropdownOpen(!dropdownOpen); }}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); setDropdownOpen(!dropdownOpen); } }}
                  style={{
                    display: 'flex', alignItems: 'center', padding: '4px',
                    background: 'rgba(255,255,255,0.15)', border: '1px solid rgba(255,255,255,0.25)',
                    borderRadius: 30, cursor: 'pointer',
                  }}
                >
                  <div style={{
                    width: 30, height: 30, borderRadius: '50%',
                    background: 'rgba(232,193,112,0.85)', display: 'flex',
                    alignItems: 'center', justifyContent: 'center',
                    fontSize: 16, color: '#3A1F00', fontWeight: 700,
                  }}>{user?.username?.charAt(0).toUpperCase() || '☯'}</div>
                </div>

                {dropdownOpen && (
                  <div style={{
                    position: 'absolute', top: 'calc(100% + 10px)', right: 0,
                    minWidth: 240, background: 'var(--card-bg)', borderRadius: 14,
                    boxShadow: 'var(--shadow-lg)', overflow: 'hidden', zIndex: 200, color: 'var(--text)',
                  }}>
                    <div style={{
                      padding: '14px 16px',
                      background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                      color: '#fff',
                    }}>
                      <div style={{ fontWeight: 700, fontSize: 14 }}>{user?.username}</div>
                      <span style={{
                        display: 'inline-block', marginTop: 4, fontSize: 11, padding: '2px 8px',
                        borderRadius: 10, background: 'rgba(232,193,112,0.9)', color: '#5C3A00', fontWeight: 600,
                      }}>
                        {user ? PERM_LABELS[user.permission_level] : ''}
                      </span>
                    </div>
                    {menuItems.map((item) => (
                      <div
                        key={item.label}
                        onClick={() => handleMenuClick(item)}
                        style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px', fontSize: 13, cursor: 'pointer', borderBottom: '1px solid #f6f4fa', color: 'var(--text)' }}
                      >
                        <span style={{ color: 'var(--purple-primary)', display: 'flex' }}><Icon name={item.icon} size={17} /></span>
                        <span style={{ flex: 1 }}>{item.label}</span>
                        <span style={{ color: 'var(--text-light)' }}><Icon name="chevronRight" size={15} /></span>
                      </div>
                    ))}
                    <div
                      onClick={() => { logout(); setDropdownOpen(false); }}
                      style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px', fontSize: 13, cursor: 'pointer', color: 'var(--danger)', borderTop: '4px solid #f4f0fa' }}
                    >
                      <span style={{ display: 'flex' }}><Icon name="logout" size={17} /></span>
                      <span style={{ flex: 1 }}>退出登录</span>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      <AuthModal open={authModalOpen} mode={authModalMode} onClose={closeAuthModal} />
    </>
  );
}
