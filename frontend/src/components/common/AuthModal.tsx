/* ============================================================
   登录/注册弹窗 — 真实 API 调用
   ============================================================ */
import { useState, type CSSProperties } from 'react';
import { useAuth } from '@/hooks/useAuth';

export default function AuthModal({
  open,
  mode: initialMode,
  onClose,
}: {
  open: boolean;
  mode: 'login' | 'register';
  onClose: () => void;
}) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState(initialMode);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPwd, setConfirmPwd] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!open) return null;

  const handleSubmit = async () => {
    setError('');
    if (!username.trim()) {
      setError('请输入用户名');
      return;
    }
    if (password.length < 6) {
      setError('密码至少 6 个字符');
      return;
    }
    if (mode === 'register' && password !== confirmPwd) {
      setError('两次密码不一致');
      return;
    }

    setLoading(true);
    try {
      if (mode === 'login') {
        const r = await login(username.trim(), password);
        if (!r.success) {
          setError(r.error || '登录失败');
          setLoading(false);
          return;
        }
      } else {
        const r = await register(username.trim(), password, email || undefined, phone || undefined);
        if (!r.success) {
          setError(r.error || '注册失败');
          setLoading(false);
          return;
        }
      }
      // 成功 → 关闭弹窗
      setLoading(false);
      onClose();
    } catch {
      setError('网络错误，请稍后重试');
      setLoading(false);
    }
  };

  const switchMode = () => {
    setMode(mode === 'login' ? 'register' : 'login');
    setError('');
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

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'rgba(10, 10, 30, 0.6)',
        padding: 16,
      }}
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 380,
          maxWidth: '100%',
          background: 'var(--card-bg)',
          borderRadius: 18,
          boxShadow: '0 12px 40px rgba(0,0,0,0.3)',
          overflow: 'hidden',
        }}
      >
        {/* 头部 */}
        <div
          style={{
            padding: '24px 24px 16px',
            background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            color: '#fff',
            textAlign: 'center',
          }}
        >
          <div style={{ fontSize: 32, marginBottom: 6 }}>☯</div>
          <div style={{ fontSize: 18, fontWeight: 700 }}>
            {mode === 'login' ? '登录周易平台' : '注册新账户'}
          </div>
          <div style={{ fontSize: 12, opacity: 0.8, marginTop: 4 }}>
            {mode === 'login' ? '欢迎回来，继续探索术数之道' : '开启你的术数学习之旅'}
          </div>
        </div>

        {/* 表单 */}
        <div style={{ padding: '20px 24px 24px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <input
              style={inputStyle}
              placeholder="用户名"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
            />
            <input
              style={inputStyle}
              type="password"
              placeholder="密码（至少 6 位）"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
            />
            {mode === 'register' && (
              <>
                <input
                  style={inputStyle}
                  type="password"
                  placeholder="确认密码"
                  value={confirmPwd}
                  onChange={(e) => setConfirmPwd(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
                />
                <input
                  style={inputStyle}
                  placeholder="邮箱（选填）"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
                />
                <input
                  style={inputStyle}
                  placeholder="手机号（选填）"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
                />
              </>
            )}

            {error && (
              <div
                style={{
                  fontSize: 12,
                  color: 'var(--danger)',
                  padding: '6px 10px',
                  background: 'rgba(239,68,68,0.08)',
                  borderRadius: 8,
                }}
              >
                {error}
              </div>
            )}

            <button
              onClick={handleSubmit}
              disabled={loading}
              style={{
                width: '100%',
                padding: '12px 0',
                borderRadius: 10,
                border: 'none',
                background: loading
                  ? 'var(--text-light)'
                  : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                color: '#fff',
                fontSize: 15,
                fontWeight: 700,
                cursor: loading ? 'not-allowed' : 'pointer',
                transition: 'opacity 0.2s',
              }}
            >
              {loading ? '请稍候…' : mode === 'login' ? '登 录' : '注 册'}
            </button>

            <div style={{ textAlign: 'center', fontSize: 13, color: 'var(--text-light)' }}>
              {mode === 'login' ? '还没有账户？' : '已有账户？'}
              <span
                onClick={switchMode}
                style={{
                  color: 'var(--purple-primary)',
                  fontWeight: 600,
                  cursor: 'pointer',
                  marginLeft: 4,
                }}
              >
                {mode === 'login' ? '去注册' : '去登录'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
