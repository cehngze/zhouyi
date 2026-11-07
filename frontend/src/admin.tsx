/* ============================================================
   独立管理后台（/admin.html）
   登录账号：后台管理员（admin / super_admin）
   ============================================================ */
import { useEffect, useState, type CSSProperties } from 'react';
import { createRoot } from 'react-dom/client';
import { apiLogin, saveTokens, saveUserState, clearTokens, getStoredUserState, apiGetMe } from './api/auth';
import { PERM_LABELS, type UserState } from './types/engine';
import {
  apiGetUserStats,
  apiGetEngineUsage,
  apiGetPaymentStats,
  apiGetPricing,
  apiUpdatePricing,
  apiListAnnouncements,
  apiCreateAnnouncement,
  apiUpdateAnnouncement,
  apiDeleteAnnouncement,
  apiListFamousAdmin,
  apiCreateFamous,
  apiUpdateFamous,
  apiDeleteFamous,
  apiListTopicsAdmin,
  apiUpdateTopic,
  apiUploadFile,
  apiListCoursesAdmin,
  apiCreateCourse,
  apiUpdateCourse,
  apiDeleteCourse,
  apiListUsers,
  apiSetUserRole,
  type PricingItem,
  type AdminAnnouncement,
  type AdminFamous,
  type AdminTopic,
  type MediaCourse,
  type MediaPart,
  type AdminUser,
  type AdminUserStats,
  type AdminPaymentStats,
} from './api/admin';

const PURPLE = '#6B3FA0';
const PURPLE2 = '#9B6FD0';
const GOLD = '#E8C170';
const DANGER = '#C94040';
const SUCCESS = '#2EAA6F';

const card: CSSProperties = {
  background: '#fff', borderRadius: 14, padding: 20,
  boxShadow: '0 2px 12px rgba(107,63,160,0.08)', border: '1px solid #E8E6EE',
};
const btn: CSSProperties = {
  padding: '7px 16px', borderRadius: 8, border: 'none', cursor: 'pointer',
  background: `linear-gradient(135deg, ${PURPLE}, ${PURPLE2})`, color: '#fff', fontWeight: 600, fontSize: 13,
};
const input: CSSProperties = {
  padding: '8px 12px', borderRadius: 8, border: '1px solid #E8E6EE', fontSize: 13, outline: 'none', width: '100%',
};
const th: CSSProperties = { textAlign: 'left', padding: '8px 10px', fontSize: 12, color: '#6B6B7A', fontWeight: 700 };
const td: CSSProperties = { padding: '8px 10px', fontSize: 13, borderTop: '1px solid #F0F0F4' };

function AdminApp() {
  const [user, setUser] = useState<UserState | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const stored = getStoredUserState();
    const token = localStorage.getItem('zhouyi_token');
    if (token && stored && (stored.permission_level === 'admin' || stored.permission_level === 'super_admin')) {
      setUser(stored);
      apiGetMe()
        .then((u) => setUser(u))
        .catch(() => { clearTokens(); setUser(null); });
    }
    setReady(true);
  }, []);

  if (!ready) {
    return <div style={{ textAlign: 'center', padding: 80, color: '#9E9EAD' }}>加载中…</div>;
  }
  if (!user) {
    return <LoginScreen onLogin={setUser} />;
  }
  return (
    <Console
      user={user}
      onLogout={() => { clearTokens(); setUser(null); }}
    />
  );
}

function LoginScreen({ onLogin }: { onLogin: (u: UserState) => void }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setErr('');
    setLoading(true);
    try {
      const r = await apiLogin(username.trim(), password);
      if (r.user.permission_level !== 'admin' && r.user.permission_level !== 'super_admin') {
        setErr('该账号不是后台管理员，无法登录管理后台');
        setLoading(false);
        return;
      }
      saveTokens(r.access_token, r.refresh_token);
      saveUserState(r.user);
      onLogin(r.user);
    } catch (e) {
      const m = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '登录失败';
      setErr(m);
    }
    setLoading(false);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: `linear-gradient(135deg, ${PURPLE}, #3d1e5e)` }}>
      <div style={{ ...card, width: 360, padding: 32 }}>
        <div style={{ textAlign: 'center', marginBottom: 18 }}>
          <div style={{ fontSize: 40 }}>🛡️</div>
          <div style={{ fontSize: 18, fontWeight: 800, color: PURPLE }}>周易综合术数平台 · 管理后台</div>
          <div style={{ fontSize: 12, color: '#9E9EAD', marginTop: 4 }}>请使用管理员账号登录</div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <input style={input} placeholder="账号" value={username} onChange={(e) => setUsername(e.target.value)} />
          <input style={input} type="password" placeholder="密码" value={password} onChange={(e) => setPassword(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && submit()} />
          {err && <div style={{ fontSize: 12, color: DANGER }}>{err}</div>}
          <button style={{ ...btn, padding: '10px 16px' }} disabled={loading} onClick={submit}>
            {loading ? '登录中…' : '登录'}
          </button>
        </div>
      </div>
    </div>
  );
}

function Console({ user, onLogout }: { user: UserState; onLogout: () => void }) {
  const isSuper = user.permission_level === 'super_admin';
  const [tab, setTab] = useState<'overview' | 'pricing' | 'content' | 'courses' | 'users'>('overview');
  const tabs = [
    { key: 'overview' as const, label: '📊 数据概览' },
    { key: 'pricing' as const, label: '💰 课程定价' },
    { key: 'content' as const, label: '📦 内容管理' },
    { key: 'courses' as const, label: '🎓 课程管理' },
    ...(isSuper ? [{ key: 'users' as const, label: '👥 用户管理' }] : []),
  ];

  return (
    <div style={{ minHeight: '100vh', background: '#f5f5f7' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 24px', background: `linear-gradient(135deg, ${PURPLE}, ${PURPLE2})`, color: '#fff' }}>
        <span style={{ fontSize: 20 }}>🛡️</span>
        <span style={{ fontSize: 16, fontWeight: 800 }}>周易综合术数平台 · 管理后台</span>
        <span style={{ flex: 1 }} />
        <span style={{ fontSize: 12, opacity: 0.9 }}>{user.username} · {PERM_LABELS[user.permission_level]}</span>
        <button onClick={onLogout} style={{ padding: '5px 14px', borderRadius: 14, border: '1px solid rgba(255,255,255,0.6)', background: 'transparent', color: '#fff', cursor: 'pointer', fontSize: 12 }}>退出</button>
      </div>
      <div style={{ display: 'flex', gap: 8, padding: '14px 24px 0' }}>
        {tabs.map((t) => (
          <div key={t.key} onClick={() => setTab(t.key)} style={{
            padding: '8px 18px', borderRadius: 18, cursor: 'pointer', fontSize: 13, fontWeight: 600,
            background: tab === t.key ? PURPLE : '#fff', color: tab === t.key ? '#fff' : '#6B6B7A',
            boxShadow: '0 1px 4px rgba(107,63,160,0.08)',
          }}>{t.label}</div>
        ))}
      </div>
      <div style={{ padding: 18 }}>
        {tab === 'overview' && <Overview />}
        {tab === 'pricing' && <Pricing />}
        {tab === 'content' && <Content />}
        {tab === 'courses' && <CoursesManage />}
        {tab === 'users' && isSuper && <Users currentUserId={user.id} />}
      </div>
    </div>
  );
}

function Overview() {
  const [users, setUsers] = useState<AdminUserStats | null>(null);
  const [engines, setEngines] = useState<Record<string, number> | null>(null);
  const [pay, setPay] = useState<AdminPaymentStats | null>(null);
  useEffect(() => {
    apiGetUserStats().then(setUsers).catch(() => {});
    apiGetEngineUsage().then(setEngines).catch(() => {});
    apiGetPaymentStats().then(setPay).catch(() => {});
  }, []);
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 16 }}>
      <div style={card}>
        <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>👥 用户统计</div>
        <div style={{ fontSize: 28, fontWeight: 800, color: PURPLE }}>{users?.total_users ?? '—'}</div>
        <div style={{ fontSize: 12, color: '#9E9EAD', marginTop: 4 }}>
          今日新增 {users?.today_new_users ?? 0} · 近30天活跃 {users?.active_users_30d ?? 0}
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 }}>
          {Object.entries(users?.level_distribution || {}).map(([lv, n]) => (
            <span key={lv} style={{ fontSize: 11, padding: '2px 8px', borderRadius: 10, background: 'rgba(232,193,112,0.15)', color: '#8a6a20' }}>
              {PERM_LABELS[lv as keyof typeof PERM_LABELS] || lv} {n}
            </span>
          ))}
        </div>
      </div>
      <div style={card}>
        <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>💳 付费转化</div>
        <div style={{ fontSize: 28, fontWeight: 800, color: PURPLE }}>¥{(pay?.total_revenue ?? 0).toLocaleString()}</div>
        <div style={{ fontSize: 12, color: '#9E9EAD', marginTop: 4 }}>
          付费用户 {pay?.paid_users ?? 0} / {pay?.total_users ?? 0} · 转化率 {(pay?.conversion_rate ?? 0).toFixed(1)}%
        </div>
      </div>
      <div style={card}>
        <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>🔮 引擎使用排行</div>
        {engines && Object.keys(engines).length > 0 ? (
          Object.entries(engines).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([e, c], i) => (
            <div key={e} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '4px 0', borderBottom: '1px solid #F0F0F4' }}>
              <span>{i + 1}. {e}</span><span style={{ color: '#9E9EAD' }}>{c} 次</span>
            </div>
          ))
        ) : <div style={{ fontSize: 12, color: '#9E9EAD' }}>暂无排盘记录</div>}
      </div>
    </div>
  );
}

function Pricing() {
  const [items, setItems] = useState<PricingItem[]>([]);
  const [msg, setMsg] = useState('');
  const load = () => apiGetPricing().then((r) => setItems(r.pricing)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);

  const save = async (it: PricingItem) => {
    const r = await apiUpdatePricing(it.engine_id, it.price, !!it.is_free).catch(() => null);
    setMsg(r?.success ? `✓ 已保存 ${it.name}` : '✗ 保存失败');
    load();
  };

  return (
    <div style={card}>
      <div style={{ fontSize: 15, fontWeight: 800, marginBottom: 6 }}>💰 课程定价管理</div>
      <div style={{ fontSize: 12, color: '#9E9EAD', marginBottom: 12 }}>修改后前台课堂价格与购买权限实时生效。</div>
      {msg && <div style={{ fontSize: 13, marginBottom: 10, color: msg.startsWith('✓') ? SUCCESS : DANGER }}>{msg}</div>}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr><th style={th}>板块</th><th style={th}>状态</th><th style={th}>价格（元）</th><th style={th}>设为免费</th><th style={th}>操作</th></tr>
          </thead>
          <tbody>
            {items.map((it) => (
              <tr key={it.engine_id}>
                <td style={td}>{it.name}</td>
                <td style={td}>
                  <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 10, background: it.is_free ? 'rgba(46,170,111,0.12)' : 'rgba(232,193,112,0.15)', color: it.is_free ? SUCCESS : '#8a6a20' }}>
                    {it.is_free ? '免费' : '付费'}
                  </span>
                </td>
                <td style={td}>
                  <input
                    type="number" min={0} step={1} value={it.price}
                    onChange={(e) => setItems((prev) => prev.map((p) => p.engine_id === it.engine_id ? { ...p, price: Number(e.target.value) } : p))}
                    style={{ ...input, width: 120 }}
                  />
                </td>
                <td style={td}>
                  <input
                    type="checkbox" checked={!!it.is_free}
                    onChange={(e) => setItems((prev) => prev.map((p) => p.engine_id === it.engine_id ? { ...p, is_free: e.target.checked ? 1 : 0 } : p))}
                  />
                </td>
                <td style={td}><button style={btn} onClick={() => save(it)}>保存</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Content() {
  const [sub, setSub] = useState<'ann' | 'famous' | 'topic'>('ann');
  return (
    <div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 14 }}>
        {[['ann', '📢 广场公告'], ['famous', '🏛️ 名人库'], ['topic', '💬 广场话题']].map(([k, label]) => (
          <div key={k} onClick={() => setSub(k as typeof sub)} style={{
            padding: '7px 16px', borderRadius: 16, cursor: 'pointer', fontSize: 13, fontWeight: 600,
            background: sub === k ? PURPLE : '#fff', color: sub === k ? '#fff' : '#6B6B7A',
          }}>{label}</div>
        ))}
      </div>
      {sub === 'ann' && <Announcements />}
      {sub === 'famous' && <FamousManage />}
      {sub === 'topic' && <TopicsManage />}
    </div>
  );
}

function Announcements() {
  const [items, setItems] = useState<AdminAnnouncement[]>([]);
  const [form, setForm] = useState<Partial<AdminAnnouncement>>({ title: '', content: '', announce_type: 'notice', priority: 0, is_active: 1 });
  const [editId, setEditId] = useState<number | null>(null);
  const load = () => apiListAnnouncements().then((r) => setItems(r.announcements)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);

  const submit = async () => {
    if (!form.title?.trim()) { alert('标题必填'); return; }
    const payload = { ...form, title: form.title!, content: form.content || '', announce_type: form.announce_type || 'notice', priority: Number(form.priority || 0), is_active: form.is_active ? 1 : 0 };
    if (editId) await apiUpdateAnnouncement(editId, payload);
    else await apiCreateAnnouncement(payload);
    setEditId(null);
    setForm({ title: '', content: '', announce_type: 'notice', priority: 0, is_active: 1 });
    load();
  };

  return (
    <div style={card}>
      <div style={{ fontSize: 14, fontWeight: 800, marginBottom: 10 }}>📢 广场公告管理</div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
        <input style={input} placeholder="标题" value={form.title || ''} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        <input style={input} placeholder="内容" value={form.content || ''} onChange={(e) => setForm({ ...form, content: e.target.value })} />
        <select style={input} value={form.announce_type} onChange={(e) => setForm({ ...form, announce_type: e.target.value })}>
          <option value="notice">公告</option><option value="activity">活动</option><option value="update">更新</option>
        </select>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <input style={{ ...input, width: 90 }} type="number" placeholder="优先级" value={form.priority ?? 0} onChange={(e) => setForm({ ...form, priority: Number(e.target.value) })} />
          <label style={{ fontSize: 13, display: 'flex', gap: 4, alignItems: 'center' }}>
            <input type="checkbox" checked={!!form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked ? 1 : 0 })} />启用
          </label>
          <button style={btn} onClick={submit}>{editId ? '保存修改' : '新增公告'}</button>
        </div>
      </div>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th style={th}>ID</th><th style={th}>标题</th><th style={th}>类型</th><th style={th}>优先级</th><th style={th}>状态</th><th style={th}>操作</th></tr></thead>
        <tbody>
          {items.map((a) => (
            <tr key={a.id}>
              <td style={td}>{a.id}</td><td style={td}>{a.title}</td><td style={td}>{a.announce_type}</td>
              <td style={td}>{a.priority}</td>
              <td style={td}>{a.is_active ? '✅' : '⛔'}</td>
              <td style={td}>
                <button style={{ ...btn, background: '#F5F0FB', color: PURPLE }} onClick={() => { setEditId(a.id); setForm({ ...a }); }}>编辑</button>
                <button style={{ ...btn, background: '#fdecec', color: DANGER, marginLeft: 6 }} onClick={async () => { if (confirm('确认删除？')) { await apiDeleteAnnouncement(a.id); load(); } }}>删除</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FamousManage() {
  const [items, setItems] = useState<AdminFamous[]>([]);
  const [form, setForm] = useState<AdminFamous>({ name: '', gender: '男', birth_date: '', birth_place: '', school: '', notes: '' });
  const [editId, setEditId] = useState<number | null>(null);
  const load = () => apiListFamousAdmin().then((r) => setItems(r.famous)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);

  const submit = async () => {
    if (!form.name.trim()) { alert('姓名必填'); return; }
    if (editId) await apiUpdateFamous(editId, form);
    else await apiCreateFamous(form);
    setEditId(null);
    setForm({ name: '', gender: '男', birth_date: '', birth_place: '', school: '', notes: '' });
    load();
  };

  return (
    <div style={card}>
      <div style={{ fontSize: 14, fontWeight: 800, marginBottom: 10 }}>🏛️ 名人库管理</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 8, marginBottom: 12 }}>
        <input style={input} placeholder="姓名" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <select style={input} value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
          <option value="男">男</option><option value="女">女</option>
        </select>
        <input style={input} placeholder="出生日期" value={form.birth_date} onChange={(e) => setForm({ ...form, birth_date: e.target.value })} />
        <input style={input} placeholder="出生地" value={form.birth_place} onChange={(e) => setForm({ ...form, birth_place: e.target.value })} />
        <input style={input} placeholder="流派" value={form.school} onChange={(e) => setForm({ ...form, school: e.target.value })} />
        <button style={btn} onClick={submit}>{editId ? '保存修改' : '新增名人'}</button>
        <input style={{ ...input, gridColumn: '1 / -1' }} placeholder="简介" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
      </div>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th style={th}>ID</th><th style={th}>姓名</th><th style={th}>性别</th><th style={th}>出生</th><th style={th}>出生地</th><th style={th}>流派</th><th style={th}>操作</th></tr></thead>
        <tbody>
          {items.map((f) => (
            <tr key={f.id}>
              <td style={td}>{f.id}</td><td style={td}>{f.name}</td><td style={td}>{f.gender}</td>
              <td style={td}>{f.birth_date}</td><td style={td}>{f.birth_place}</td><td style={td}>{f.school}</td>
              <td style={td}>
                <button style={{ ...btn, background: '#F5F0FB', color: PURPLE }} onClick={() => { setEditId(f.id!); setForm({ ...f }); }}>编辑</button>
                <button style={{ ...btn, background: '#fdecec', color: DANGER, marginLeft: 6 }} onClick={async () => { if (confirm('确认删除？')) { await apiDeleteFamous(f.id!); load(); } }}>删除</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TopicsManage() {
  const [items, setItems] = useState<AdminTopic[]>([]);
  const load = () => apiListTopicsAdmin().then((r) => setItems(r.topics)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);
  const save = async (t: AdminTopic) => {
    await apiUpdateTopic(t.topic_code, {
      name: t.topic_name, icon: t.topic_icon, description: t.description,
      sort_order: t.sort_order, is_active: t.is_active,
    });
    load();
  };
  return (
    <div style={card}>
      <div style={{ fontSize: 14, fontWeight: 800, marginBottom: 10 }}>💬 广场话题管理</div>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th style={th}>代码</th><th style={th}>名称</th><th style={th}>图标</th><th style={th}>排序</th><th style={th}>启用</th><th style={th}>操作</th></tr></thead>
        <tbody>
          {items.map((t) => (
            <tr key={t.topic_code}>
              <td style={td}>{t.topic_code}</td>
              <td style={td}><input style={input} value={t.topic_name} onChange={(e) => setItems((prev) => prev.map((p) => p.topic_code === t.topic_code ? { ...p, topic_name: e.target.value } : p))} /></td>
              <td style={td}><input style={{ ...input, width: 60 }} value={t.topic_icon} onChange={(e) => setItems((prev) => prev.map((p) => p.topic_code === t.topic_code ? { ...p, topic_icon: e.target.value } : p))} /></td>
              <td style={td}><input style={{ ...input, width: 70 }} type="number" value={t.sort_order} onChange={(e) => setItems((prev) => prev.map((p) => p.topic_code === t.topic_code ? { ...p, sort_order: Number(e.target.value) } : p))} /></td>
              <td style={td}><input type="checkbox" checked={!!t.is_active} onChange={(e) => setItems((prev) => prev.map((p) => p.topic_code === t.topic_code ? { ...p, is_active: e.target.checked ? 1 : 0 } : p))} /></td>
              <td style={td}><button style={btn} onClick={() => save(t)}>保存</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CoursesManage() {
  const [items, setItems] = useState<MediaCourse[]>([]);
  const [form, setForm] = useState<Omit<MediaCourse, 'course_type'> & { course_type: MediaCourse['course_type'] | '' }>({
    title: '', description: '', course_type: '', file_url: '', cover_url: '', price: 0, is_free: 1, sort_order: 0, parts: [],
  });
  const [editId, setEditId] = useState<number | null>(null);
  const [uploading, setUploading] = useState('');
  const [msg, setMsg] = useState('');
  const [coverMeta, setCoverMeta] = useState<{ name: string; size: number } | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);

  const load = () => apiListCoursesAdmin().then((r) => setItems(r.courses)).catch(() => setItems([]));
  useEffect(() => { load(); }, []);

  const typeParts: Record<string, { kind: MediaPart['kind']; label: string }[]> = {
    video: [
      { kind: 'video', label: '＋视频' },
      { kind: 'audio', label: '＋音频' },
      { kind: 'image', label: '＋图片' },
      { kind: 'text', label: '＋文字' },
    ],
    audio: [
      { kind: 'audio', label: '＋音频' },
      { kind: 'image', label: '＋图片' },
      { kind: 'text', label: '＋文字' },
    ],
    ebook: [
      { kind: 'image', label: '＋图片' },
      { kind: 'text', label: '＋文字' },
    ],
  };

  const typeLabel = (t: MediaCourse['course_type']) =>
    t === 'video' ? '视频课' : t === 'audio' ? '音频课' : '电子书';

  const partLabel = (k: MediaPart['kind']) =>
    ({ video: '视频', audio: '音频', image: '图片', text: '文字', html: 'HTML' })[k];

  const addPart = (kind: MediaPart['kind']) => {
    if (!form.course_type) { setMsg('✗ 请先选择课程类型'); return; }
    setForm((prev) => ({
      ...prev,
      parts: [...(prev.parts || []), kind === 'text' ? { kind, content: '' } : { kind, url: '' }],
    }));
  };

  const updatePart = (idx: number, patch: Partial<MediaPart>) => {
    setForm((prev) => ({
      ...prev,
      parts: (prev.parts || []).map((p, i) => (i === idx ? { ...p, ...patch } : p)),
    }));
  };

  const removePart = (idx: number) => {
    setForm((prev) => ({ ...prev, parts: (prev.parts || []).filter((_, i) => i !== idx) }));
  };

  const uploadPart = async (idx: number, file: File | undefined) => {
    if (!file) return;
    const ext = (file.name.split('.').pop() || '').toLowerCase();
    const kind: MediaPart['kind'] =
      ['mp4', 'webm', 'mov', 'mkv', 'avi'].includes(ext) ? 'video'
        : ['mp3', 'wav', 'm4a', 'flac', 'aac'].includes(ext) ? 'audio'
          : ['html', 'htm', 'zip'].includes(ext) ? 'html'
            : 'image';
    setUploading(`part:${idx}`);
    const r = await apiUploadFile(file, kind).catch(() => null);
    setUploading('');
    if (!r?.success) {
      setMsg('✗ 上传失败：' + (r?.message || '未知错误'));
      return;
    }
    updatePart(idx, { kind, url: r.url! });
    setMsg('✓ 内容上传成功');
  };

  const uploadCover = async (file: File | undefined) => {
    if (!file) return;
    setUploading('cover');
    const r = await apiUploadFile(file, 'file').catch(() => null);
    setUploading('');
    if (!r?.success) { setMsg('✗ 封面上传失败'); return; }
    setForm((prev) => ({ ...prev, cover_url: r.url! }));
    setCoverMeta({ name: file.name, size: file.size });
    setMsg('✓ 封面上传成功');
  };

  const submit = async () => {
    if (!form.title.trim()) { setMsg('✗ 请填写课程标题'); return; }
    if (!form.course_type) { setMsg('✗ 请选择课程类型'); return; }
    const parts = (form.parts || []).map((p) =>
      p.kind === 'text' ? { kind: 'text', content: p.content } : { kind: p.kind, url: p.url });
    if (parts.length === 0) { setMsg('✗ 请至少添加一个内容块'); return; }
    if (parts.some((p) => p.kind !== 'text' && !(p as { url?: string }).url)) { setMsg('✗ 有内容块尚未上传文件'); return; }
    if (parts.some((p) => p.kind === 'text' && !((p as { content?: string }).content || '').trim())) { setMsg('✗ 有文字块内容为空'); return; }
    const payload = { ...form, course_type: form.course_type, parts: parts as NonNullable<MediaCourse['parts']>, is_free: form.is_free ? 1 : 0 };
    if (editId) await apiUpdateCourse(editId, payload);
    else await apiCreateCourse(payload);
    setEditId(null);
    setForm({ title: '', description: '', course_type: '', file_url: '', cover_url: '', price: 0, is_free: 1, sort_order: 0, parts: [] });
    setCoverMeta(null);
    load();
  };

  const previewCourse: MediaCourse = {
    title: form.title || '课程标题',
    description: form.description,
    course_type: (form.course_type || 'ebook') as MediaCourse['course_type'],
    file_url: '',
    cover_url: form.cover_url || null,
    price: form.price,
    is_free: form.is_free,
    parts: form.parts || [],
  };

  return (
    <div style={card}>
      <div style={{ fontSize: 15, fontWeight: 800, marginBottom: 6 }}>🎓 课程管理（视频课 / 音频课 / 电子书）</div>
      <div style={{ fontSize: 12, color: '#9E9EAD', marginBottom: 12 }}>
        视频课 = 视频 + 音频 + 文字 + 图片 · 音频课 = 音频 + 文字 + 图片 · 电子书 = 文字 + 图片（可按需自由组合）
      </div>
      {msg && <div style={{ fontSize: 13, marginBottom: 10, color: msg.startsWith('✓') ? SUCCESS : DANGER }}>{msg}</div>}

      <div style={{ background: '#F5F0FB', borderRadius: 12, padding: 14, marginBottom: 14 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10 }}>
          <input style={input} placeholder="课程标题" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <select style={input} value={form.course_type} onChange={(e) => setForm({ ...form, course_type: e.target.value as MediaCourse['course_type'], parts: [] })}>
            <option value="">选择课程类型</option>
            <option value="video">视频课</option>
            <option value="audio">音频课</option>
            <option value="ebook">电子书</option>
          </select>
          <input style={input} type="number" min={0} step={0.01} placeholder="默认 0 元（免费）" value={form.price || ''} onChange={(e) => setForm({ ...form, price: e.target.value === '' ? 0 : Number(e.target.value) })} />
          <label style={{ fontSize: 13, display: 'flex', gap: 6, alignItems: 'center', color: '#6B6B7A' }}>
            <input type="checkbox" checked={!!form.is_free} onChange={(e) => setForm({ ...form, is_free: e.target.checked ? 1 : 0 })} /> 免费
          </label>
          <input style={{ ...input, gridColumn: '1 / -1' }} placeholder="课程简介" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', margin: '10px 0' }}>
          {(typeParts[form.course_type] || []).map((t) => (
            <button key={t.kind} style={{ ...btn, background: '#F5F0FB', color: PURPLE }} onClick={() => addPart(t.kind)}>{t.label}</button>
          ))}
          <label style={{ ...btn, background: '#F5F0FB', color: PURPLE, display: 'inline-block', cursor: 'pointer' }}>
            {uploading === 'cover' ? '上传中…' : '🖼 上传封面（可选）'}
            <input type="file" style={{ display: 'none' }} onChange={(e) => uploadCover(e.target.files?.[0])} />
          </label>
        </div>

        {(form.parts || []).map((p, idx) => (
          <div key={idx} style={{ display: 'flex', gap: 10, alignItems: 'center', marginBottom: 8 }}>
            <span style={{ minWidth: 46, fontSize: 12, fontWeight: 700, color: PURPLE }}>{partLabel(p.kind)}</span>
            {p.kind === 'text' ? (
              <textarea rows={3} style={{ ...input, flex: 1 }} placeholder="文字内容" value={p.content || ''} onChange={(e) => updatePart(idx, { content: e.target.value })} />
            ) : (
              <>
                <span style={{ flex: 1, fontSize: 12, color: '#9E9EAD', wordBreak: 'break-all' }}>{p.url || '未上传'}</span>
                <label style={{ ...btn, display: 'inline-block' }}>
                  {uploading === `part:${idx}` ? '上传中…' : '上传文件'}
                  <input
                    type="file"
                    accept={p.kind === 'video' ? 'video/*' : p.kind === 'audio' ? 'audio/*' : p.kind === 'html' ? '.html,.htm,.zip' : 'image/*'}
                    style={{ display: 'none' }}
                    onChange={(e) => uploadPart(idx, e.target.files?.[0])}
                  />
                </label>
              </>
            )}
            <button style={{ ...btn, background: '#fdecec', color: DANGER }} onClick={() => removePart(idx)}>删除</button>
          </div>
        ))}

        <div style={{ display: 'flex', gap: 10, alignItems: 'center', marginTop: 8 }}>
          {form.cover_url && (
            <div style={{ fontSize: 12, color: '#9E9EAD' }}>
              封面：{coverMeta ? `${coverMeta.name}（${(coverMeta.size / 1024).toFixed(1)} KB）` : '已上传'}
            </div>
          )}
          <button style={btn} onClick={submit}>{editId ? '保存修改' : '保存课程'}</button>
          <button
            style={{ ...btn, background: '#fff', color: PURPLE, border: '1px solid #E8E6EE' }}
            onClick={() => setPreviewOpen(true)}
          >👁 预览前端页面</button>
        </div>
      </div>

      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr><th style={th}>ID</th><th style={th}>标题</th><th style={th}>类型</th><th style={th}>内容块</th><th style={th}>价格</th><th style={th}>状态</th><th style={th}>操作</th></tr></thead>
        <tbody>
          {items.map((c) => (
            <tr key={c.id}>
              <td style={td}>{c.id}</td><td style={td}>{c.title}</td>
              <td style={td}>{typeLabel(c.course_type)}</td>
              <td style={td}>{(c.parts || []).map((p) => partLabel(p.kind)).join(' + ') || '—'}</td>
              <td style={td}>{c.is_free ? '免费' : `¥${c.price}`}</td>
              <td style={td}>{c.is_active ? '✅ 上架' : '⛔ 下架'}</td>
              <td style={td}>
                <button style={{ ...btn, background: '#F5F0FB', color: PURPLE }} onClick={() => { setEditId(c.id!); setCoverMeta(null); setForm({ ...c, parts: c.parts || [] }); }}>编辑</button>
                <button style={{ ...btn, background: '#fdecec', color: DANGER, marginLeft: 6 }} onClick={async () => { if (confirm('确认删除？')) { await apiDeleteCourse(c.id!); load(); } }}>删除</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {previewOpen && <CoursePreview course={previewCourse} onClose={() => setPreviewOpen(false)} />}
    </div>
  );
}

function CoursePreview({ course, onClose }: { course: MediaCourse; onClose: () => void }) {
  const isImage = (u?: string | null) => (u ? /\.(jpg|jpeg|png|webp|gif)$/i.test(u) : false);
  const htmlPart = (course.parts || []).find((p) => p.kind === 'html');
  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0, zIndex: 2000, background: 'rgba(10,10,30,0.5)',
        display: 'flex', justifyContent: 'flex-end',
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 'min(500px, 94vw)', height: '100%', background: '#f5f5f7',
          overflowY: 'auto', boxShadow: '-8px 0 24px rgba(107,63,160,0.18)',
        }}
      >
        <div style={{
          position: 'sticky', top: 0, zIndex: 2,
          display: 'flex', alignItems: 'center', gap: 10,
          padding: '14px 18px', background: `linear-gradient(135deg, ${PURPLE}, ${PURPLE2})`, color: '#fff',
        }}>
          <span style={{ flex: 1, fontSize: 15, fontWeight: 800 }}>👁 前端课程详情页预览</span>
          <button onClick={onClose} style={{ width: 28, height: 28, borderRadius: '50%', border: 'none', background: 'rgba(255,255,255,0.18)', color: '#fff', cursor: 'pointer' }}>✕</button>
        </div>
        <div style={{ padding: 16 }}>
          <div style={{ background: '#fff', borderRadius: 14, overflow: 'hidden', boxShadow: '0 2px 12px rgba(107,63,160,0.08)' }}>
            {course.cover_url && (isImage(course.cover_url) ? (
              <img src={course.cover_url} alt="" style={{ width: '100%', display: 'block', maxHeight: 220, objectFit: 'cover' }} />
            ) : (
              <a href={course.cover_url} target="_blank" rel="noreferrer" style={{ display: 'block', padding: '10px 14px', fontSize: 13, color: PURPLE }}>
                📎 查看封面文件
              </a>
            ))}
            {(course.parts || []).map((p, i) => (
              <div key={i}>
                {p.kind === 'video' && <video controls preload="metadata" src={p.url} style={{ width: '100%', maxHeight: 260, background: '#000', display: 'block' }} />}
                {p.kind === 'audio' && <div style={{ padding: 10 }}><audio controls preload="metadata" src={p.url} style={{ width: '100%' }} /></div>}
                {p.kind === 'image' && <img src={p.url} alt="" style={{ width: '100%', display: 'block' }} />}
                {p.kind === 'html' && <iframe src={p.url} title={course.title} sandbox="allow-scripts" referrerPolicy="no-referrer" style={{ width: '100%', height: 520, border: 'none', display: 'block', background: '#fff' }} />}
                {p.kind === 'text' && <div style={{ padding: '12px 16px', fontSize: 14, lineHeight: 1.8, color: '#1A1A2E', whiteSpace: 'pre-wrap' }}>{p.content}</div>}
              </div>
            ))}
            <div style={{ padding: '14px 16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ fontSize: 16, fontWeight: 800, flex: 1 }}>{course.title}</div>
                <span style={{ fontSize: 12, padding: '3px 10px', borderRadius: 999, background: course.is_free ? 'rgba(46,170,111,0.12)' : 'rgba(232,193,112,0.15)', color: course.is_free ? SUCCESS : '#8a6a20' }}>
                  {course.is_free ? '免费' : `¥${course.price}`}
                </span>
              </div>
              {course.description && <div style={{ fontSize: 13, color: '#6B6B7A', lineHeight: 1.7, marginTop: 8 }}>{course.description}</div>}
              {htmlPart && (
                <a href={htmlPart.url} target="_blank" rel="noreferrer" style={{ display: 'inline-block', marginTop: 10, padding: '8px 16px', borderRadius: 999, background: `linear-gradient(135deg, ${PURPLE}, ${PURPLE2})`, color: '#fff', fontSize: 13, fontWeight: 600, textDecoration: 'none' }}>
                  ↗ 全屏打开
                </a>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Users({ currentUserId }: { currentUserId: number }) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [keyword, setKeyword] = useState('');
  const [msg, setMsg] = useState('');
  const load = (p = 0) => apiListUsers({ keyword: keyword || undefined, limit: 20, offset: p * 20 }).then((r) => { setUsers(r.users); setTotal(r.total); }).catch(() => {});
  useEffect(() => { load(); }, []); // eslint-disable-line

  const changeRole = async (u: AdminUser, level: string) => {
    const r = await apiSetUserRole(u.id, level).catch(() => null);
    setMsg(r?.success ? `✓ 已调整 ${u.username}` : '✗ 调整失败');
    load(page);
  };

  return (
    <div style={card}>
      <div style={{ display: 'flex', gap: 10, marginBottom: 12 }}>
        <input style={input} placeholder="搜索用户名/邮箱/手机号" value={keyword} onChange={(e) => setKeyword(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load(0)} />
        <button style={btn} onClick={() => load(0)}>搜索</button>
      </div>
      {msg && <div style={{ fontSize: 13, marginBottom: 8, color: msg.startsWith('✓') ? SUCCESS : DANGER }}>{msg}</div>}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr><th style={th}>ID</th><th style={th}>用户名</th><th style={th}>邮箱</th><th style={th}>等级</th><th style={th}>操作</th></tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td style={td}>{u.id}</td>
                <td style={td}>{u.username}{u.id === currentUserId ? '（我）' : ''}</td>
                <td style={td}>{u.email || '—'}</td>
                <td style={td}>{PERM_LABELS[u.permission_level]}</td>
                <td style={td}>
                  <select
                    value={u.permission_level}
                    disabled={u.id === currentUserId}
                    onChange={(e) => changeRole(u, e.target.value)}
                    style={{ padding: '5px 8px', borderRadius: 6, border: '1px solid #E8E6EE', fontSize: 12 }}
                  >
                    {['free', 'paid', 'master', 'admin', 'super_admin'].map((lv) => (
                      <option key={lv} value={lv}>{PERM_LABELS[lv as keyof typeof PERM_LABELS]}</option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 12, fontSize: 12, color: '#9E9EAD' }}>
        <span>共 {total} 位用户 · 第 {page + 1} 页</span>
        <div style={{ display: 'flex', gap: 8 }}>
          <button style={{ ...btn, background: '#F0F0F4', color: '#6B6B7A' }} disabled={page === 0} onClick={() => { setPage(page - 1); load(page - 1); }}>上一页</button>
          <button style={{ ...btn, background: '#F0F0F4', color: '#6B6B7A' }} disabled={(page + 1) * 20 >= total} onClick={() => { setPage(page + 1); load(page + 1); }}>下一页</button>
        </div>
      </div>
    </div>
  );
}

createRoot(document.getElementById('root')!).render(<AdminApp />);
