/* ============================================================
   用户中心页 — 个人资料 / 权限矩阵 / 修改密码
   ============================================================ */
import { useEffect, useState, type CSSProperties } from 'react';
import { useAppStore } from '@/store/appStore';
import { useAuth } from '@/hooks/useAuth';
import { PERM_LABELS, type UserState } from '@/types/engine';
import {
  apiGetPermissions,
  apiGetMe,
  apiUpdateProfile,
  apiChangePassword,
  saveUserState,
  type PermissionInfo,
} from '@/api/auth';
import {
  apiGetPaymentPlans,
  apiSubscribe,
  apiPurchaseEngine,
  type PaymentPlans,
} from '@/api/payments';

const PERM_NAMES: Record<string, string> = {
  divination: '排盘占卜',
  professional_terms: '专业术语',
  popular_explanation: '通俗解读',
  learning: '学习功能',
  records_basic: '基础记录',
  records_full: '完整记录',
  export: '数据导出',
  cloud_sync: '云同步',
  cross_compare: '多体系对比',
  customer_mgmt: '客户管理',
  batch_cast: '批量排盘',
  view_user_data: '查看用户数据',
  manage_content: '内容管理',
  manage_admins: '管理管理员',
  system_config: '系统配置',
  payment_mgmt: '付费管理',
};

const PERM_ICONS: Record<string, string> = {
  divination: '🔮',
  professional_terms: '📋',
  popular_explanation: '💬',
  learning: '📚',
  records_basic: '📝',
  records_full: '📊',
  export: '📤',
  cloud_sync: '☁️',
  cross_compare: '⚖️',
  customer_mgmt: '👥',
  batch_cast: '⚡',
  view_user_data: '👁️',
  manage_content: '✏️',
  manage_admins: '🛡️',
  system_config: '⚙️',
  payment_mgmt: '💳',
};

export default function UserCenterPage() {
  const { user, isLoggedIn, logout } = useAuth();
  const setUser = useAppStore(s => s.setUser);
  const { setActiveTab } = useAppStore();
  const [permInfo, setPermInfo] = useState<PermissionInfo | null>(null);
  const [payPlans, setPayPlans] = useState<PaymentPlans | null>(null);
  const [payLoading, setPayLoading] = useState('');
  const [payMsg, setPayMsg] = useState('');
  const [tab, setTab] = useState<'profile' | 'security' | 'permissions'>('profile');

  // 编辑资料
  const [editEmail, setEditEmail] = useState('');
  const [editPhone, setEditPhone] = useState('');
  const [profileMsg, setProfileMsg] = useState('');
  const [profileLoading, setProfileLoading] = useState(false);

  // 修改密码
  const [oldPwd, setOldPwd] = useState('');
  const [newPwd, setNewPwd] = useState('');
  const [confirmPwd, setConfirmPwd] = useState('');
  const [pwdMsg, setPwdMsg] = useState('');
  const [pwdLoading, setPwdLoading] = useState(false);

  useEffect(() => {
    if (!isLoggedIn) {
      setActiveTab('home');
      return;
    }
    // 加载权限信息
    apiGetPermissions()
      .then(setPermInfo)
      .catch(() => {});
    apiGetPaymentPlans()
      .then(setPayPlans)
      .catch(() => {});
    // 初始化编辑字段
    if (user) {
      setEditEmail(user.email || '');
      setEditPhone(user.phone || '');
    }
  }, [isLoggedIn, user, setActiveTab]);

  if (!isLoggedIn || !user) {
    return (
      <div style={{ textAlign: 'center', padding: 60, color: 'var(--text-light)' }}>
        请先登录后查看用户中心
      </div>
    );
  }

  const handleSaveProfile = async () => {
    setProfileLoading(true);
    setProfileMsg('');
    try {
      const r = await apiUpdateProfile(editEmail || null, editPhone || null);
      saveUserState(r.user);
      setUser(r.user as UserState);
      setProfileMsg('✓ 资料更新成功');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '更新失败';
      setProfileMsg('✗ ' + msg);
    }
    setProfileLoading(false);
  };

  /* 购买成功后同步本地用户态 + 权限信息 */
  const refreshAfterPayment = async (updatedUser?: UserState) => {
    if (updatedUser) {
      saveUserState(updatedUser);
      setUser(updatedUser);
    } else {
      const me = await apiGetMe();
      saveUserState(me);
      setUser(me as UserState);
    }
    const perms = await apiGetPermissions();
    setPermInfo(perms);
  };

  const handleSubscribe = async (planKey: string) => {
    setPayLoading(`subscribe:${planKey}`);
    setPayMsg('');
    try {
      const r = await apiSubscribe(planKey);
      if (r.success) {
        await refreshAfterPayment(r.user);
        setPayMsg('✓ 订阅成功');
      } else {
        setPayMsg('✗ ' + (r.message || '订阅失败'));
      }
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '订阅失败';
      setPayMsg('✗ ' + msg);
    }
    setPayLoading('');
  };

  const handlePurchase = async (engineId: string) => {
    setPayLoading(`purchase:${engineId}`);
    setPayMsg('');
    try {
      const r = await apiPurchaseEngine(engineId);
      if (r.success) {
        await refreshAfterPayment(r.user);
        setPayMsg('✓ 购买成功，已解锁对应板块学习内容');
      } else {
        setPayMsg('✗ ' + (r.message || '购买失败'));
      }
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '购买失败';
      setPayMsg('✗ ' + msg);
    }
    setPayLoading('');
  };

  const handleChangePassword = async () => {
    setPwdLoading(true);
    setPwdMsg('');
    if (newPwd.length < 6) {
      setPwdMsg('✗ 新密码至少 6 个字符');
      setPwdLoading(false);
      return;
    }
    if (newPwd !== confirmPwd) {
      setPwdMsg('✗ 两次密码不一致');
      setPwdLoading(false);
      return;
    }
    try {
      await apiChangePassword(oldPwd, newPwd);
      setPwdMsg('✓ 密码修改成功');
      setOldPwd('');
      setNewPwd('');
      setConfirmPwd('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '修改失败';
      setPwdMsg('✗ ' + msg);
    }
    setPwdLoading(false);
  };

  const inputStyle: CSSProperties = {
    width: '100%',
    padding: '10px 14px',
    borderRadius: 10,
    border: '1.5px solid var(--border-color)',
    fontSize: 14,
    outline: 'none',
    background: 'var(--bg)',
    color: 'var(--text)',
    boxSizing: 'border-box',
  };

  const permLevel = user.permission_level;
  const permRank = ['free', 'paid', 'master', 'admin', 'super_admin'].indexOf(permLevel);

  return (
    <div style={{ maxWidth: 720, margin: '0 auto', paddingBottom: 40 }}>
      {/* 头部卡片 */}
      <div
        style={{
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          borderRadius: 18,
          padding: '28px 24px',
          color: '#fff',
          marginBottom: 16,
          display: 'flex',
          alignItems: 'center',
          gap: 18,
        }}
      >
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.2)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: 32,
            fontWeight: 800,
            flexShrink: 0,
          }}
        >
          {user.username.charAt(0).toUpperCase()}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 20, fontWeight: 700 }}>{user.username}</div>
          <div style={{ fontSize: 13, opacity: 0.85, marginTop: 4 }}>
            {user.email || '未绑定邮箱'} · {user.phone || '未绑定手机'}
          </div>
          <span
            style={{
              display: 'inline-block',
              marginTop: 8,
              fontSize: 12,
              padding: '3px 12px',
              borderRadius: 12,
              background: 'rgba(232,193,112,0.9)',
              color: '#5C3A00',
              fontWeight: 700,
            }}
          >
            {PERM_LABELS[permLevel]}
          </span>
        </div>
      </div>

      {/* Tab 切换 */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
        {[
          { key: 'profile' as const, label: '👤 个人资料' },
          { key: 'security' as const, label: '🔒 账户安全' },
          { key: 'permissions' as const, label: '⚡ 我的权限' },
        ].map((t) => (
          <div
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              flex: 1,
              textAlign: 'center',
              padding: '10px 0',
              borderRadius: 12,
              cursor: 'pointer',
              fontSize: 14,
              fontWeight: tab === t.key ? 700 : 500,
              background: tab === t.key ? 'var(--card-bg)' : 'transparent',
              color: tab === t.key ? 'var(--purple-primary)' : 'var(--text-light)',
              boxShadow: tab === t.key ? 'var(--shadow)' : 'none',
              transition: 'all 0.2s',
            }}
          >
            {t.label}
          </div>
        ))}
      </div>

      {/* 个人资料 */}
      {tab === 'profile' && (
        <div
          style={{
            background: 'var(--card-bg)',
            borderRadius: 16,
            padding: 24,
            boxShadow: 'var(--shadow)',
          }}
        >
          <h3 style={{ margin: '0 0 16px', fontSize: 16, fontWeight: 700 }}>个人信息</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                用户名（不可修改）
              </label>
              <input style={{ ...inputStyle, opacity: 0.6 }} value={user.username} disabled />
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                邮箱
              </label>
              <input
                style={inputStyle}
                value={editEmail}
                onChange={(e) => setEditEmail(e.target.value)}
                placeholder="example@zhouyi.com"
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                手机号
              </label>
              <input
                style={inputStyle}
                value={editPhone}
                onChange={(e) => setEditPhone(e.target.value)}
                placeholder="13800138000"
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                权限等级
              </label>
              <input style={{ ...inputStyle, opacity: 0.6 }} value={PERM_LABELS[permLevel]} disabled />
            </div>
            {profileMsg && (
              <div
                style={{
                  fontSize: 13,
                  padding: '8px 12px',
                  borderRadius: 8,
                  background: profileMsg.startsWith('✓')
                    ? 'rgba(16,185,129,0.08)'
                    : 'rgba(239,68,68,0.08)',
                  color: profileMsg.startsWith('✓') ? 'var(--success)' : 'var(--danger)',
                }}
              >
                {profileMsg}
              </div>
            )}
            <button
              onClick={handleSaveProfile}
              disabled={profileLoading}
              style={{
                padding: '10px 0',
                borderRadius: 10,
                border: 'none',
                background: profileLoading
                  ? 'var(--text-light)'
                  : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                color: '#fff',
                fontSize: 14,
                fontWeight: 700,
                cursor: profileLoading ? 'not-allowed' : 'pointer',
              }}
            >
              {profileLoading ? '保存中…' : '保存修改'}
            </button>
          </div>
        </div>
      )}

      {/* 账户安全 */}
      {tab === 'security' && (
        <div
          style={{
            background: 'var(--card-bg)',
            borderRadius: 16,
            padding: 24,
            boxShadow: 'var(--shadow)',
          }}
        >
          <h3 style={{ margin: '0 0 16px', fontSize: 16, fontWeight: 700 }}>修改密码</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                当前密码
              </label>
              <input
                style={inputStyle}
                type="password"
                value={oldPwd}
                onChange={(e) => setOldPwd(e.target.value)}
                placeholder="输入当前密码"
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                新密码（至少 6 位）
              </label>
              <input
                style={inputStyle}
                type="password"
                value={newPwd}
                onChange={(e) => setNewPwd(e.target.value)}
                placeholder="输入新密码"
              />
            </div>
            <div>
              <label style={{ fontSize: 12, color: 'var(--text-light)', marginBottom: 4, display: 'block' }}>
                确认新密码
              </label>
              <input
                style={inputStyle}
                type="password"
                value={confirmPwd}
                onChange={(e) => setConfirmPwd(e.target.value)}
                placeholder="再次输入新密码"
              />
            </div>
            {pwdMsg && (
              <div
                style={{
                  fontSize: 13,
                  padding: '8px 12px',
                  borderRadius: 8,
                  background: pwdMsg.startsWith('✓')
                    ? 'rgba(16,185,129,0.08)'
                    : 'rgba(239,68,68,0.08)',
                  color: pwdMsg.startsWith('✓') ? 'var(--success)' : 'var(--danger)',
                }}
              >
                {pwdMsg}
              </div>
            )}
            <button
              onClick={handleChangePassword}
              disabled={pwdLoading}
              style={{
                padding: '10px 0',
                borderRadius: 10,
                border: 'none',
                background: pwdLoading
                  ? 'var(--text-light)'
                  : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                color: '#fff',
                fontSize: 14,
                fontWeight: 700,
                cursor: pwdLoading ? 'not-allowed' : 'pointer',
              }}
            >
              {pwdLoading ? '修改中…' : '修改密码'}
            </button>
          </div>

          <div
            style={{
              marginTop: 24,
              paddingTop: 20,
              borderTop: '1px solid var(--border-color)',
            }}
          >
            <h3 style={{ margin: '0 0 12px', fontSize: 15, fontWeight: 700, color: 'var(--danger)' }}>
              退出登录
            </h3>
            <button
              onClick={logout}
              style={{
                padding: '10px 24px',
                borderRadius: 10,
                border: '1.5px solid var(--danger)',
                background: 'transparent',
                color: 'var(--danger)',
                fontSize: 14,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              退出当前账户
            </button>
          </div>
        </div>
      )}

      {/* 我的权限 */}
      {tab === 'permissions' && (
        <div
          style={{
            background: 'var(--card-bg)',
            borderRadius: 16,
            padding: 24,
            boxShadow: 'var(--shadow)',
          }}
        >
          <h3 style={{ margin: '0 0 16px', fontSize: 16, fontWeight: 700 }}>
            权限矩阵 · {PERM_LABELS[permLevel]}
          </h3>

          {/* 权限等级进度条 */}
          <div style={{ marginBottom: 20 }}>
            <div style={{ display: 'flex', gap: 4, marginBottom: 8 }}>
              {['free', 'paid', 'master', 'admin', 'super_admin'].map((lv, i) => (
                <div
                  key={lv}
                  style={{
                    flex: 1,
                    height: 8,
                    borderRadius: 4,
                    background: i <= permRank ? 'linear-gradient(90deg, var(--purple-primary), var(--purple-secondary))' : 'var(--border-color)',
                  }}
                />
              ))}
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: 'var(--text-light)' }}>
              {['免费', '付费', '命理师', '管理员', '超管'].map((label, i) => (
                <span key={label} style={{ fontWeight: i === permRank ? 700 : 400, color: i === permRank ? 'var(--purple-primary)' : undefined }}>
                  {label}
                </span>
              ))}
            </div>
          </div>

          {/* 权限列表 */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            {permInfo &&
              Object.entries(permInfo.permissions).map(([key, enabled]) => (
                <div
                  key={key}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    padding: '10px 12px',
                    borderRadius: 10,
                    background: enabled ? 'rgba(16,185,129,0.06)' : 'rgba(0,0,0,0.02)',
                    border: `1px solid ${enabled ? 'rgba(16,185,129,0.2)' : 'var(--border-color)'}`,
                  }}
                >
                  <span style={{ fontSize: 18 }}>{PERM_ICONS[key] || '📋'}</span>
                  <span style={{ flex: 1, fontSize: 13, fontWeight: 500 }}>{PERM_NAMES[key] || key}</span>
                  <span style={{ fontSize: 16 }}>{enabled ? '✅' : '🔒'}</span>
                </div>
              ))}
          </div>

          {/* 订阅信息 */}
          {permInfo && (
            <div
              style={{
                marginTop: 20,
                padding: 16,
                borderRadius: 12,
                background: 'linear-gradient(135deg, rgba(139,92,246,0.06), rgba(236,72,153,0.05))',
                border: '1px solid var(--border-color)',
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>📋 订阅信息</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.8 }}>
                <div>解读层级：{permInfo.interpretation_level === 'professional' ? '专业术语' : permInfo.interpretation_level === 'popular' ? '通俗解读' : '教学详解'}</div>
                <div>订阅到期：{permInfo.subscription_expires || '未订阅'}</div>
                <div>
                  已购板块：{permInfo.purchased_engines.length > 0 ? permInfo.purchased_engines.join('、') : '无'}
                </div>
              </div>
            </div>
          )}

          {/* 升级与购买（模拟支付） */}
          <div style={{ marginTop: 20 }}>
            <h3 style={{ margin: '0 0 12px', fontSize: 15, fontWeight: 700 }}>
              💎 升级与购买（模拟支付）
            </h3>

            {/* 订阅方案 */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))',
                gap: 10,
                marginBottom: 18,
              }}
            >
              {(payPlans?.subscription_plans || []).map((plan) => (
                <div
                  key={plan.key}
                  style={{
                    padding: 12,
                    borderRadius: 12,
                    border: '1px solid var(--border-color)',
                    background: 'var(--card-bg)',
                    textAlign: 'center',
                  }}
                >
                  <div style={{ fontSize: 13, fontWeight: 700 }}>{plan.name}</div>
                  <div style={{ fontSize: 18, fontWeight: 800, color: 'var(--gold-dark)', margin: '6px 0' }}>
                    ¥{plan.price}
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-light)', marginBottom: 8 }}>
                    {plan.duration_days} 天
                  </div>
                  <button
                    onClick={() => handleSubscribe(plan.key)}
                    disabled={payLoading !== ''}
                    style={{
                      padding: '7px 14px',
                      borderRadius: 8,
                      border: 'none',
                      cursor: payLoading ? 'not-allowed' : 'pointer',
                      background: 'linear-gradient(135deg, var(--gold), var(--gold-dark))',
                      color: '#3A1F00',
                      fontWeight: 700,
                      fontSize: 12,
                      opacity: payLoading ? 0.6 : 1,
                    }}
                  >
                    {payLoading === `subscribe:${plan.key}` ? '处理中…' : '订阅'}
                  </button>
                </div>
              ))}
            </div>

            {/* 板块购买 */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
                gap: 10,
              }}
            >
              {(payPlans?.engine_prices || []).map((ep) => {
                const owned = permInfo?.purchased_engines?.includes(ep.engine_id) || false;
                return (
                  <div
                    key={ep.engine_id}
                    style={{
                      padding: 12,
                      borderRadius: 12,
                      border: '1px solid var(--border-color)',
                      background: 'var(--card-bg)',
                    }}
                  >
                    <div style={{ fontSize: 13, fontWeight: 600 }}>{ep.name}</div>
                    <div style={{ fontSize: 11, color: 'var(--text-light)', margin: '3px 0 8px' }}>
                      {owned ? '已解锁' : `¥${ep.price} 永久`}
                    </div>
                    <button
                      onClick={() => handlePurchase(ep.engine_id)}
                      disabled={owned || payLoading !== ''}
                      style={{
                        padding: '7px 14px',
                        borderRadius: 8,
                        border: '1px solid var(--purple-primary)',
                        background: owned ? 'rgba(16,185,129,0.08)' : 'transparent',
                        color: owned ? '#2EAA6F' : 'var(--purple-primary)',
                        cursor: owned || payLoading ? 'not-allowed' : 'pointer',
                        fontSize: 12,
                        fontWeight: 600,
                      }}
                    >
                      {owned
                        ? '✓ 已购买'
                        : payLoading === `purchase:${ep.engine_id}` ? '处理中…' : '购买'}
                    </button>
                  </div>
                );
              })}
            </div>

            {payMsg && (
              <div
                style={{
                  marginTop: 12,
                  fontSize: 13,
                  color: payMsg.startsWith('✓') ? '#2EAA6F' : 'var(--danger)',
                }}
              >
                {payMsg}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
