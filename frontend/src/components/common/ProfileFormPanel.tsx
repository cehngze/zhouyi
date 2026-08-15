/* ============================================================
   档案编辑面板（浮层） — 添加/修改
   ============================================================ */
import { useState, useEffect } from 'react';
import { useAppStore } from '@/store/appStore';
import type { Profile } from '@/api/profiles';

interface Props {
  mode: 'create' | 'edit';
  initial?: Profile | null;
  onClose: () => void;
}

const TAG_OPTIONS = ['朋友', '客户', '家人', '已排盘', '待跟进'];
const GENDER_OPTIONS = ['', '男', '女'];

export default function ProfileFormPanel({ mode, initial, onClose }: Props) {
  const { addProfile, editProfile } = useAppStore();
  const [form, setForm] = useState<Profile>({
    name: '', gender: '', birth_date: '', birth_time: '',
    birth_place: '', contact: '', notes: '', tags: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (initial) setForm({ ...form, ...initial });
  }, []); // eslint-disable-line

  const update = (k: keyof Profile, v: string) => setForm((p) => ({ ...p, [k]: v }));

  const toggleTag = (tag: string) => {
    const cur = (form.tags || '').split(/[,，]/).filter(Boolean);
    const idx = cur.indexOf(tag);
    if (idx >= 0) cur.splice(idx, 1);
    else cur.push(tag);
    update('tags', cur.join(','));
  };

  const handleSave = async () => {
    if (!form.name.trim()) {
      setError('姓名不能为空');
      return;
    }
    setSaving(true);
    setError('');
    let ok = false;
    if (mode === 'create') {
      ok = await addProfile(form);
    } else if (initial?.id) {
      ok = await editProfile(initial.id, form);
    }
    setSaving(false);
    if (ok) onClose();
    else setError('保存失败，请检查后端服务');
  };

  const inputStyle: React.CSSProperties = {
    width: '100%', padding: '10px 14px', background: 'var(--card-bg)',
    border: '1px solid var(--border)', borderRadius: 10, fontSize: 14,
    color: 'var(--text)', outline: 'none', boxSizing: 'border-box',
  };
  const labelStyle: React.CSSProperties = {
    display: 'block', marginBottom: 5, fontSize: 13,
    color: 'var(--text)', fontWeight: 500,
  };

  return (
    <>
      <div onClick={onClose} style={{
        position: 'fixed', inset: 0, background: 'rgba(26,26,30,0.55)', zIndex: 2000,
      }} />
      <div style={{
        position: 'fixed', left: 0, right: 0, bottom: 0,
        background: 'var(--bg)', borderRadius: '20px 20px 0 0',
        padding: '0 0 30px', zIndex: 2001, maxHeight: '92vh', overflowY: 'auto',
        animation: 'slideUp 0.25s ease',
      }}>
        <div style={{
          display: 'flex', alignItems: 'center', padding: '14px 20px',
          position: 'sticky', top: 0, background: 'var(--bg)', zIndex: 5,
        }}>
          <button onClick={onClose} style={{
            background: 'none', border: 'none', fontSize: 22, color: 'var(--text-muted)',
            cursor: 'pointer', padding: '4px 8px', marginRight: 8,
          }}>✕</button>
          <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--purple-primary)', flex: 1 }}>
            {mode === 'create' ? '新建档案' : '编辑档案'}
          </div>
        </div>

        <div style={{ padding: '8px 20px' }}>
          {/* 姓名 */}
          <div style={{ marginBottom: 12 }}>
            <label style={labelStyle}>姓名 <span style={{ color: 'var(--danger)' }}>*</span></label>
            <input style={inputStyle} value={form.name}
                   onChange={(e) => update('name', e.target.value)}
                   placeholder="请输入姓名" />
          </div>

          {/* 性别 + 出生时间 */}
          <div style={{ display: 'flex', gap: 10, marginBottom: 12 }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>性别</label>
              <select style={inputStyle} value={form.gender || ''}
                      onChange={(e) => update('gender', e.target.value)}>
                {GENDER_OPTIONS.map((g) => <option key={g} value={g}>{g || '--'}</option>)}
              </select>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>出生时间</label>
              <input style={inputStyle} value={form.birth_time || ''}
                     onChange={(e) => update('birth_time', e.target.value)}
                     placeholder="如 08:30" />
            </div>
          </div>

          {/* 出生日期 + 出生地 */}
          <div style={{ display: 'flex', gap: 10, marginBottom: 12 }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>出生日期</label>
              <input style={inputStyle} value={form.birth_date || ''}
                     onChange={(e) => update('birth_date', e.target.value)}
                     placeholder="如 1990-05-15" />
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>出生地</label>
              <input style={inputStyle} value={form.birth_place || ''}
                     onChange={(e) => update('birth_place', e.target.value)}
                     placeholder="如 北京" />
            </div>
          </div>

          {/* 联系方式 */}
          <div style={{ marginBottom: 12 }}>
            <label style={labelStyle}>联系方式</label>
            <input style={inputStyle} value={form.contact || ''}
                   onChange={(e) => update('contact', e.target.value)}
                   placeholder="手机/微信" />
          </div>

          {/* 标签 */}
          <div style={{ marginBottom: 12 }}>
            <label style={labelStyle}>标签</label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {TAG_OPTIONS.map((t) => {
                const active = (form.tags || '').split(/[,，]/).includes(t);
                return (
                  <span key={t} onClick={() => toggleTag(t)} style={{
                    padding: '5px 12px', borderRadius: 16, cursor: 'pointer', fontSize: 12,
                    background: active ? 'var(--gold-light)' : 'var(--card-bg)',
                    color: active ? 'var(--gold-dark)' : 'var(--text-muted)',
                    border: active ? '1px solid rgba(232,193,112,0.3)' : '1px solid var(--border)',
                  }}>{t}</span>
                );
              })}
            </div>
          </div>

          {/* 备注 */}
          <div style={{ marginBottom: 16 }}>
            <label style={labelStyle}>备注</label>
            <textarea style={{ ...inputStyle, minHeight: 60, resize: 'vertical' }}
                      value={form.notes || ''}
                      onChange={(e) => update('notes', e.target.value)}
                      placeholder="补充信息..." />
          </div>

          {error && (
            <div style={{ color: 'var(--danger)', fontSize: 12, marginBottom: 10 }}>{error}</div>
          )}

          <button className="primary-btn" onClick={handleSave} disabled={saving}
                  style={{ width: '100%' }}>
            {saving ? '保存中...' : '保存'}
          </button>
        </div>
      </div>
    </>
  );
}
