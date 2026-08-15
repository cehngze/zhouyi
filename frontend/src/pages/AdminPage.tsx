/* ============================================================
   管理后台页 — 数据概览 / 用户管理（admin + super_admin）
   ============================================================ */
import { useCallback, useEffect, useState, type CSSProperties } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { PERM_LABELS } from '@/types/engine';
import {
  apiGetUserStats,
  apiGetEngineUsage,
  apiGetPaymentStats,
  apiListUsers,
  apiSetUserRole,
  type AdminUserStats,
  type AdminPaymentStats,
  type AdminUser,
} from '@/api/admin';

const ROLE_OPTIONS = ['free', 'paid', 'master', 'admin', 'super_admin'] as const;
const PAGE_SIZE = 20;

export default function AdminPage() {
  const { user, isLoggedIn } = useAuth();
  const isAdmin = user?.permission_level === 'admin' || user?.permission_level === 'super_admin';
  const isSuper = user?.permission_level === 'super_admin';

  const [subTab, setSubTab] = useState<'overview' | 'users'>('overview');
  const [userStats, setUserStats] = useState<AdminUserStats | null>(null);
  const [engineUsage, setEngineUsage] = useState<Record<string, number> | null>(null);
  const [paymentStats, setPaymentStats] = useState<AdminPaymentStats | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [keyword, setKeyword] = useState('');
  const [loading, setLoading] = useState(false);
  const [roleLoading, setRoleLoading] = useState<number | null>(null);
  const [msg, setMsg] = useState('');

  const loadStats = useCallback(() => {
    apiGetUserStats().then(setUserStats).catch(() => {});
    apiGetEngineUsage().then(setEngineUsage).catch(() => {});
    apiGetPaymentStats().then(setPaymentStats).catch(() => {});
  }, []);

  const loadUsers = useCallback(async (p = 0, kw = keyword) => {
    setLoading(true);
    try {
      const r = await apiListUsers({ keyword: kw || undefined, limit: PAGE_SIZE, offset: p * PAGE_SIZE });
      setUsers(r.users);
      setTotal(r.total);
    } catch {
      setUsers([]);
      setTotal(0);
    }
    setLoading(false);
  }, [keyword]);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  useEffect(() => {
    if (isSuper) loadUsers(page);
  }, [isSuper, page, loadUsers]);

  if (!isLoggedIn || !user) {
    return <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-light)' }}>请先登录</div>;
  }
  if (!isAdmin) {
    return <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-light)' }}>⚠️ 无权限访问管理后台</div>;
  }

  const handleSearch = () => {
    setPage(0);
    loadUsers(0);
  };

  const handleRoleChange = async (target: AdminUser, newLevel: string) => {
    setRoleLoading(target.id);
    setMsg('');
    try {
      const r = await apiSetUserRole(target.id, newLevel);
      if (r.success) {
        setMsg(`✓ 已调整「${target.username}」为 ${PERM_LABELS[newLevel as keyof typeof PERM_LABELS]}`);
        await loadUsers(page);
        loadStats();
      } else {
        setMsg('✗ ' + (r.message || '调整失败'));
      }
    } catch (err: unknown) {
      const m = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '调整失败';
      setMsg('✗ ' + m);
    }
    setRoleLoading(null);
  };

  const cardStyle: CSSProperties = {
    background: 'var(--card-bg)',
    borderRadius: 16,
    padding: 20,
    boxShadow: 'var(--shadow)',
    border: '1px solid var(--border-color)',
  };

  return (
    <div style={{ maxWidth: 'var(--content-max-width)', margin: '0 auto', padding: '18px var(--content-padding) 40px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
        <h2 style={{ margin: 0, fontSize: 20, fontWeight: 800 }}>🛡️ 管理后台</h2>
        <span style={{ fontSize: 12, padding: '3px 10px', borderRadius: 12, background: 'rgba(139,92,246,0.1)', color: 'var(--purple-primary)', fontWeight: 600 }}>
          {PERM_LABELS[user.permission_level]}
        </span>
      </div>

      <div style={{ display: 'flex', gap: 8, marginBottom: 18 }}>
        <div
          onClick={() => setSubTab('overview')}
          style={{
            padding: '8px 18px', borderRadius: 20, cursor: 'pointer', fontSize: 13, fontWeight: 600,
            background: subTab === 'overview' ? 'var(--purple-primary)' : 'var(--card-bg)',
            color: subTab === 'overview' ? '#fff' : 'var(--text)',
            boxShadow: 'var(--shadow)',
          }}
        >📊 数据概览</div>
        {isSuper && (
          <div
            onClick={() => setSubTab('users')}
            style={{
              padding: '8px 18px', borderRadius: 20, cursor: 'pointer', fontSize: 13, fontWeight: 600,
              background: subTab === 'users' ? 'var(--purple-primary)' : 'var(--card-bg)',
              color: subTab === 'users' ? '#fff' : 'var(--text)',
              boxShadow: 'var(--shadow)',
            }}
          >👥 用户管理</div>
        )}
      </div>

      {subTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 }}>
          <div style={cardStyle}>
            <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 10 }}>👥 用户统计</div>
            <div style={{ fontSize: 28, fontWeight: 800, color: 'var(--purple-primary)' }}>{userStats?.total_users ?? '—'}</div>
            <div style={{ fontSize: 12, color: 'var(--text-light)', marginTop: 4 }}>
              今日新增 {userStats?.today_new_users ?? 0} · 近30天活跃 {userStats?.active_users_30d ?? 0}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>
              {Object.entries(userStats?.level_distribution || {}).map(([lv, n]) => (
                <span key={lv} style={{ fontSize: 11, padding: '2px 8px', borderRadius: 10, background: 'rgba(232,193,112,0.12)', color: 'var(--gold-dark)' }}>
                  {PERM_LABELS[lv as keyof typeof PERM_LABELS] || lv} {n}
                </span>
              ))}
            </div>
          </div>

          <div style={cardStyle}>
            <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 10 }}>💳 付费转化</div>
            <div style={{ fontSize: 28, fontWeight: 800, color: 'var(--purple-primary)' }}>
              ¥{(paymentStats?.total_revenue ?? 0).toLocaleString()}
            </div>
            <div style={{ fontSize: 12, color: 'var(--text-light)', marginTop: 4 }}>
              付费用户 {paymentStats?.paid_users ?? 0} / {paymentStats?.total_users ?? 0} · 转化率 {(paymentStats?.conversion_rate ?? 0).toFixed(1)}%
            </div>
          </div>

          <div style={cardStyle}>
            <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 10 }}>🔮 引擎使用排行</div>
            {engineUsage && Object.keys(engineUsage).length > 0 ? (
              Object.entries(engineUsage).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([eng, cnt], i) => (
                <div key={eng} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '4px 0', borderBottom: '1px solid #f4f1fa' }}>
                  <span>{i + 1}. {eng}</span>
                  <span style={{ color: 'var(--text-light)' }}>{cnt} 次</span>
                </div>
              ))
            ) : (
              <div style={{ fontSize: 12, color: 'var(--text-light)' }}>暂无排盘记录</div>
            )}
          </div>
        </div>
      )}

      {subTab === 'users' && (
        <div style={cardStyle}>
          <div style={{ display: 'flex', gap: 10, marginBottom: 14 }}>
            <input
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="搜索用户名 / 邮箱 / 手机号"
              style={{
                flex: 1, padding: '9px 14px', borderRadius: 10, border: '1px solid var(--border-color)',
                fontSize: 13, outline: 'none',
              }}
            />
            <button
              onClick={handleSearch}
              style={{
                padding: '0 20px', borderRadius: 10, border: 'none', cursor: 'pointer',
                background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                color: '#fff', fontWeight: 700, fontSize: 13,
              }}
            >搜索</button>
          </div>

          {msg && (
            <div style={{ fontSize: 13, marginBottom: 10, color: msg.startsWith('✓') ? '#2EAA6F' : 'var(--danger)' }}>{msg}</div>
          )}

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ background: 'rgba(139,92,246,0.05)', color: 'var(--text-muted)' }}>
                  <th style={thStyle}>ID</th>
                  <th style={thStyle}>用户名</th>
                  <th style={thStyle}>邮箱</th>
                  <th style={thStyle}>手机号</th>
                  <th style={thStyle}>等级</th>
                  <th style={thStyle}>订阅到期</th>
                  <th style={thStyle}>注册时间</th>
                  <th style={thStyle}>操作</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={8} style={{ padding: 20, textAlign: 'center', color: 'var(--text-light)' }}>加载中…</td></tr>
                ) : users.length === 0 ? (
                  <tr><td colSpan={8} style={{ padding: 20, textAlign: 'center', color: 'var(--text-light)' }}>暂无用户</td></tr>
                ) : users.map((u) => (
                  <tr key={u.id} style={{ borderBottom: '1px solid #f4f1fa' }}>
                    <td style={tdStyle}>{u.id}</td>
                    <td style={tdStyle}>{u.username}{u.id === user.id ? '（我）' : ''}</td>
                    <td style={tdStyle}>{u.email || '—'}</td>
                    <td style={tdStyle}>{u.phone || '—'}</td>
                    <td style={tdStyle}>
                      <span style={{ padding: '2px 8px', borderRadius: 10, fontSize: 11, background: 'rgba(139,92,246,0.08)', color: 'var(--purple-primary)' }}>
                        {PERM_LABELS[u.permission_level]}
                      </span>
                    </td>
                    <td style={tdStyle}>{u.subscription_expires ? u.subscription_expires.slice(0, 10) : '未订阅'}</td>
                    <td style={tdStyle}>{u.created_at ? u.created_at.slice(0, 10) : '—'}</td>
                    <td style={tdStyle}>
                      <select
                        value={u.permission_level}
                        disabled={u.id === user.id || roleLoading !== null}
                        onChange={(e) => handleRoleChange(u, e.target.value)}
                        style={{ padding: '5px 8px', borderRadius: 8, border: '1px solid var(--border-color)', fontSize: 12, cursor: 'pointer' }}
                      >
                        {ROLE_OPTIONS.map((lv) => (
                          <option key={lv} value={lv}>{PERM_LABELS[lv]}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 14, fontSize: 12, color: 'var(--text-light)' }}>
            <span>共 {total} 位用户 · 第 {page + 1} 页</span>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => setPage(Math.max(0, page - 1))} disabled={page === 0} style={pageBtnStyle}>上一页</button>
              <button
                onClick={() => setPage(page + 1)}
                disabled={(page + 1) * PAGE_SIZE >= total}
                style={pageBtnStyle}
              >下一页</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const thStyle: CSSProperties = { textAlign: 'left', padding: '10px', fontWeight: 700, fontSize: 12, whiteSpace: 'nowrap' };
const tdStyle: CSSProperties = { padding: '10px', fontSize: 12, whiteSpace: 'nowrap' };
const pageBtnStyle: CSSProperties = {
  padding: '6px 14px', borderRadius: 8, border: '1px solid var(--border-color)',
  background: 'var(--card-bg)', cursor: 'pointer', fontSize: 12, color: 'var(--text)',
};
