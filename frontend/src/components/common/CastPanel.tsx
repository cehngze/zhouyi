/* ============================================================
   排盘面板（浮层） — 美化版
   - 顶部：标题 + 综合评分环形仪表盘 + 评分明细
   - 中部：权限分层 sections 卡片（free 显示 / paid·master 锁定）
   - 底部：输入表单（排盘后折叠）
   ============================================================ */
import { useState, useMemo, useEffect, type ChangeEvent } from 'react';
import { useAppStore } from '@/store/appStore';
import { castEngine } from '@/api/engines';
import { fetchProfile } from '@/api/profiles';
import type { CastResult, InputField, ReportSection } from '@/types/engine';
import type { DivinationRecord } from '@/api/records';
import BaziResultView from '@/components/bazi/BaziResultView';
import ZiweiWorkspace from '@/components/ziwei/ZiweiWorkspace';
import ZiweiResultView from '@/components/ziwei/ZiweiResultView';

/* 权限等级数字映射（用于判断是否可查看） */
const PERM_LEVEL: Record<string, number> = {
  free: 0,
  paid: 1,
  master: 2,
};

/* 评分等级 → 颜色/图标/文案 */
const LEVEL_STYLE: Record<string, { color: string; bg: string; icon: string }> = {
  '大吉': { color: '#C8983A', bg: 'rgba(232,193,112,0.15)', icon: '✦' },
  '吉':   { color: '#6B3FA0', bg: 'rgba(107,63,160,0.12)',  icon: '◆' },
  '中吉': { color: '#2EAA6F', bg: 'rgba(46,170,111,0.12)',  icon: '●' },
  '中平': { color: '#6B6B7A', bg: 'rgba(107,107,122,0.12)', icon: '○' },
  '偏凶': { color: '#C94040', bg: 'rgba(201,64,64,0.12)',   icon: '✕' },
};

/* 起卦方式 → 该方式下需要展示的字段（仅限带 method 字段的引擎）
   key 为引擎 id；value 为 method 取值 → 字段名列表。
   不在列表中的字段（如 method 自身）单独处理；question_type / day_ganzhi 始终展示。 */
const METHOD_FIELD_MAP: Record<string, Record<string, string[]>> = {
  meihua: {
    time:    ['year', 'month', 'day', 'hour', 'minute'],
    number:  ['num1', 'num2', 'num3'],
    baoshu:  ['num1', 'num2', 'num3'],
    fangwei: ['fangwei'],
    zishu:   ['text'],
    wuxiang: ['wuxiang'],
    random:  [],
  },
  zhouyi: {
    coins:  ['coins_result'],
    time:   ['year', 'month', 'day', 'hour', 'minute'],
    number: ['num1', 'num2'],
    manual: ['manual_yao', 'dong_yao'],
    random: [],
  },
  liuyao: {
    coins:  ['coins_result'],
    time:   ['year', 'month', 'day', 'hour', 'minute'],
    number: ['num1', 'num2'],
    manual: ['manual_yao', 'dong_yao'],
    random: [],
  },
  xiaoliuren: {
    time:   ['calendar_type', 'year', 'month', 'day', 'hour', 'minute'],
    number: ['num1', 'num2', 'num3'],
    random: [],
  },
};

/* 字段分组：把语义相关的字段合并为一个「专属输入块」 */
const FIELD_GROUPS: { key: string; names: string[]; kind: 'datetime' | 'numbers' | 'coins' | 'yao' }[] = [
  { key: 'datetime', names: ['year', 'month', 'day', 'hour', 'minute'], kind: 'datetime' },
  { key: 'numbers',  names: ['num1', 'num2', 'num3'],        kind: 'numbers' },
  { key: 'coins',    names: ['coins_result'],               kind: 'coins' },
  { key: 'yao',      names: ['manual_yao', 'dong_yao'],     kind: 'yao' },
];

/* 始终展示、不随起卦方式变化的字段 */
const ALWAYS_SHOW = new Set(['question_type', 'day_ganzhi']);

/* 方位 / 问事类型 快捷下拉（前端覆写，提升体验） */
const FANGWEI_OPTS = ['东', '南', '西', '北', '东南', '西南', '东北', '西北'];
const QUESTION_OPTS = ['运势', '财运', '婚姻', '事业', '健康', '学业', '官司', '出行', '失物', '其他'];

/* 分组内的短标签 */
const SHORT_LABEL: Record<string, string> = {
  year: '年', month: '月', day: '日', hour: '时', minute: '分',
  num1: '数字一', num2: '数字二', num3: '数字三',
};

/* 分段按钮样式（紫微/八字/数字能量共用） */
const segBtn = (active: boolean): Record<string, string | number> => ({
  padding: '9px 16px', fontSize: 13, borderRadius: 12, cursor: 'pointer',
  border: active ? '1px solid var(--purple-primary)' : '1px solid var(--border)',
  background: active ? 'var(--purple-primary)' : 'var(--card-bg)',
  color: active ? '#fff' : 'var(--text-muted)',
  fontWeight: active ? 600 : 400,
  boxShadow: active ? '0 2px 8px rgba(107,63,160,0.25)' : 'none',
  transition: 'all 0.15s',
});

/* 数字能量：数字类型 → 第二输入框动态提示 */
const NUMBER_TYPE_HINT: Record<string, { label: string; placeholder: string; maxLen?: number }> = {
  phone:          { label: '手机号',  placeholder: '请输入手机号（长度11位）', maxLen: 11 },
  id_card:        { label: '身份证号', placeholder: '请输入身份证号（长度18位）', maxLen: 18 },
  license_plate:  { label: '车牌号',  placeholder: '请输入车牌号' },
  house_number:   { label: '门牌号',  placeholder: '请输入门牌号' },
  other:          { label: '数字',    placeholder: '请输入数字串' },
};

/* 输入框基础样式 */
const FIELD_INPUT: Record<string, string | number> = {
  width: '100%', padding: '10px 14px', background: 'var(--card-bg)',
  border: '1px solid var(--border)', borderRadius: 10, fontSize: 14,
  color: 'var(--text)', outline: 'none',
};
const MINI_INPUT: Record<string, string | number> = {
  width: '100%', padding: '9px 8px', background: 'var(--card-bg)',
  border: '1px solid var(--border)', borderRadius: 10, fontSize: 14,
  color: 'var(--text)', outline: 'none', textAlign: 'center',
};

/* 零散字段渲染（enum→下拉；方位/问事类型→快捷下拉；其余→文本框/数字框） */
function ScalarField({ f, value, onChange, inputData, onSiblingChange }: {
  f: InputField; value: unknown; onChange: (v: unknown) => void;
  inputData?: Record<string, unknown>; onSiblingChange?: (n: string, v: unknown) => void;
}) {
  const labelStyle: Record<string, string | number> = { display: 'block', marginBottom: 5, fontSize: 13, color: 'var(--text)', fontWeight: 500 };
  const wrapStyle: Record<string, string | number> = { marginBottom: 12, padding: '0 20px' };
  const req = f.required ? <span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span> : null;

  if (f.name === 'fangwei' || f.name === 'question_type') {
    const opts = f.name === 'fangwei' ? FANGWEI_OPTS : QUESTION_OPTS;
    const qtValue = String(value ?? '');
    const showCustom = f.name === 'question_type' && qtValue === '其他';
    const customText = String(inputData?.['question_text'] ?? '');
    return (
      <div style={wrapStyle}>
        <label style={labelStyle}>{f.label || f.name}{req}</label>
        <select
          value={qtValue}
          onChange={(e) => {
            onChange(e.target.value);
            // 切走「其他」时清空已填的自定义问题，避免脏数据残留
            if (e.target.value !== '其他' && onSiblingChange) onSiblingChange('question_text', '');
          }}
          style={FIELD_INPUT}
        >
          <option value="">-- 请选择 --</option>
          {opts.map((o) => <option key={o} value={o}>{o}</option>)}
        </select>
        {showCustom && (
          <input
            type="text"
            value={customText}
            placeholder="请输入您的问题"
            onChange={(e) => onSiblingChange && onSiblingChange('question_text', e.target.value)}
            style={{ ...FIELD_INPUT, marginTop: 10 }}
          />
        )}
      </div>
    );
  }

  if (f.type === 'enum') {
    return (
      <div style={wrapStyle}>
        <label style={labelStyle}>{f.label || f.name}{req}</label>
        <select value={String(value ?? f.default ?? '')} onChange={(e) => onChange(e.target.value)} style={FIELD_INPUT}>
          <option value="">-- 请选择 --</option>
          {(f.options || []).map((o) => <option key={o} value={o}>{f.options_labels?.[o] || o}</option>)}
        </select>
      </div>
    );
  }

  return (
    <div style={wrapStyle}>
      <label style={labelStyle}>{f.label || f.description || f.name}{req}</label>
      <input
        type={f.type === 'int' ? 'number' : 'text'}
        min={f.type === 'int' ? rangeOf(f.name).min : undefined}
        max={f.type === 'int' ? rangeOf(f.name).max : undefined}
        value={String(value ?? f.default ?? '')}
        onChange={(e) => onChange(f.type === 'int' ? clampInt(f.name, e.target.value) : e.target.value)}
        onBlur={() => { if (f.type === 'int') clampToMinOnBlur(f.name, value, (v) => onChange(v)); }}
        placeholder={f.description || f.label || ''}
        style={FIELD_INPUT}
      />
    </div>
  );
}

/* 分组「专属输入块」 */
function GroupBlock({ kind, members, fieldByName, inputData, updateField }: {
  kind: string; members: string[]; fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>; updateField: (n: string, v: unknown) => void;
}) {
  const groupWrap: Record<string, string | number> = { padding: '0 20px 4px' };
  const subLabel: Record<string, string | number> = { fontSize: 11, color: 'var(--text-light)', marginBottom: 3 };
  const titleStyle: Record<string, string | number> = { display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 };

  /* 当前引擎不存在该组任何字段时直接跳过，防止无 method 引擎渲染出占卜类输入块 */
  if (members.length === 0) return null;

  if (kind === 'datetime' || kind === 'numbers') {
    const items = members.map((n) => fieldByName[n]).filter(Boolean);
    const title = kind === 'datetime' ? '起卦时间（年 / 月 / 日 / 时 / 分）' : '起卦数字';
    return (
      <div style={groupWrap}>
        <label style={titleStyle}>{title}</label>
        <div style={{ display: 'flex', gap: 10 }}>
          {items.map((f) => {
            const r = rangeOf(f.name);
            return (
            <div style={{ flex: 1 }} key={f.name}>
              <div style={subLabel}>{SHORT_LABEL[f.name] || f.label}</div>
              <input type="number" min={r.min} max={r.max} value={String(inputData[f.name] ?? '')} onChange={(e) => updateField(f.name, clampInt(f.name, e.target.value))} onBlur={() => clampToMinOnBlur(f.name, inputData[f.name], (v) => updateField(f.name, v))} style={MINI_INPUT} placeholder={f.label} />
            </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (kind === 'coins') {
    const arr: (number | string)[] = Array.isArray(inputData.coins_result)
      ? (inputData.coins_result as (number | string)[])
      : Array(6).fill('');
    const setIdx = (i: number, v: string) => {
      const next = [...arr] as (number | string)[];
      next[i] = v === '' ? '' : Number(v);
      updateField('coins_result', next);
    };
    return (
      <div style={groupWrap}>
        <label style={titleStyle}>抛掷结果（6 次，取值 6-9）</label>
        <div style={{ display: 'flex', gap: 8 }}>
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <input key={i} type="number" min={6} max={9} value={arr[i] ?? ''} onChange={(e) => setIdx(i, e.target.value)} style={{ ...MINI_INPUT, flex: 1 }} placeholder={`第${i + 1}次`} />
          ))}
        </div>
      </div>
    );
  }

  if (kind === 'yao') {
    const hasManual = members.includes('manual_yao');
    const hasDong = members.includes('dong_yao');
    const my: (number | string)[] = Array.isArray(inputData.manual_yao)
      ? (inputData.manual_yao as (number | string)[])
      : Array(6).fill('');
    const setMy = (i: number, v: string) => {
      const n = [...my] as (number | string)[];
      n[i] = v === '' ? '' : Number(v);
      updateField('manual_yao', n);
    };
    return (
      <div style={groupWrap}>
        {hasManual && (
          <div style={{ marginBottom: hasDong ? 10 : 0 }}>
            <label style={titleStyle}>六爻阴阳（0 = 阴，1 = 阳）</label>
            <div style={{ display: 'flex', gap: 8 }}>
              {[0, 1, 2, 3, 4, 5].map((i) => (
                <input key={i} type="number" min={0} max={1} value={my[i] ?? ''} onChange={(e) => setMy(i, e.target.value)} style={{ ...MINI_INPUT, flex: 1 }} placeholder={`第${i + 1}爻`} />
              ))}
            </div>
          </div>
        )}
        {hasDong && (
          <div>
            <label style={titleStyle}>动爻索引（0-5，多个用逗号，如 3,5）</label>
            <input type="text" value={String(inputData.dong_yao ?? '')} onChange={(e) => updateField('dong_yao', e.target.value)} style={FIELD_INPUT} placeholder="如 3,5" />
          </div>
        )}
      </div>
    );
  }
  return null;
}

/* 四柱八字专属表单：姓名(置顶) + 性别 + 出生年月(历法+时间) + 出生地 */
function BaziForm({ fieldByName, inputData, updateField }: {
  fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>;
  updateField: (n: string, v: unknown) => void;
}) {
  const cal = fieldByName['calendar_type'];
  const gender = fieldByName['gender'];
  const calVal = (inputData['calendar_type'] as string) || (cal?.default as string) || 'solar';
  const genVal = (inputData['gender'] as string) || 'male';
  const timeFields = (['year', 'month', 'day', 'hour', 'minute'] as const)
    .map((n) => fieldByName[n])
    .filter(Boolean) as InputField[];

  return (
    <>
      {/* 姓名（选填，置顶） */}
      {fieldByName['name'] && (
        <ScalarField f={fieldByName['name']} value={inputData['name']} onChange={(v) => updateField('name', v)} />
      )}

      {/* 性别 */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          性别<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          {gender?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('gender', opt)} style={segBtn(genVal === opt)}>
              {gender.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
      </div>

      {/* 出生年月（历法 + 年/月/日/时） */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          出生日期历法
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
          {cal?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('calendar_type', opt)} style={segBtn(calVal === opt)}>
              {cal.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
        <label style={{ display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 }}>
          出生时间（年 / 月 / 日 / 时 / 分）<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', gap: 10 }}>
          {timeFields.map((f) => {
            const r = rangeOf(f.name);
            return (
            <div style={{ flex: 1 }} key={f.name}>
              <div style={{ fontSize: 11, color: 'var(--text-light)', marginBottom: 3 }}>{SHORT_LABEL[f.name] || f.label}</div>
              <input
                type="number"
                min={r.min}
                max={r.max}
                value={String(inputData[f.name] ?? '')}
                onChange={(e) => updateField(f.name, clampInt(f.name, e.target.value))}
                onBlur={() => clampToMinOnBlur(f.name, inputData[f.name], (v) => updateField(f.name, v))}
                style={MINI_INPUT}
                placeholder={f.label}
              />
            </div>
            );
          })}
        </div>
      </div>

      {/* 出生地（选填） */}
      {fieldByName['birth_place'] && (
        <ScalarField f={fieldByName['birth_place']} value={inputData['birth_place']} onChange={(v) => updateField('birth_place', v)} />
      )}
    </>
  );
}

/* 奇门遁甲专属表单：历法切换(公历/农历) + 年/月/日/时 小框（参考四柱八字样式） + 问事类型 */
function QimenForm({ fieldByName, inputData, updateField }: {
  fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>;
  updateField: (n: string, v: unknown) => void;
}) {
  const cal = fieldByName['calendar_type'];
  const gender = fieldByName['gender'];
  const calVal = (inputData['calendar_type'] as string) || (cal?.default as string) || 'solar';
  const genVal = (inputData['gender'] as string) || (gender?.default as string) || 'male';
  const timeFields = (['year', 'month', 'day', 'hour', 'minute'] as const)
    .map((n) => fieldByName[n])
    .filter(Boolean) as InputField[];

  return (
    <>
      {/* 姓名（选填，置顶） */}
      {fieldByName['name'] && (
        <ScalarField f={fieldByName['name']} value={inputData['name']} onChange={(v) => updateField('name', v)} />
      )}

      {/* 性别 */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          性别<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          {gender?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('gender', opt)} style={segBtn(genVal === opt)}>
              {gender.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
      </div>

      {/* 起局历法 + 起局时间 */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          起局历法
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 14 }}>
          {cal?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('calendar_type', opt)} style={segBtn(calVal === opt)}>
              {cal.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
        <label style={{ display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 }}>
          起局时间（年 / 月 / 日 / 时 / 分）<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', gap: 10 }}>
          {timeFields.map((f) => {
            const r = rangeOf(f.name);
            return (
            <div style={{ flex: 1 }} key={f.name}>
              <div style={{ fontSize: 11, color: 'var(--text-light)', marginBottom: 3 }}>{SHORT_LABEL[f.name] || f.label}</div>
              <input
                type="number"
                min={r.min}
                max={r.max}
                value={String(inputData[f.name] ?? '')}
                onChange={(e) => updateField(f.name, clampInt(f.name, e.target.value))}
                onBlur={() => clampToMinOnBlur(f.name, inputData[f.name], (v) => updateField(f.name, v))}
                style={MINI_INPUT}
                placeholder={f.label}
              />
            </div>
            );
          })}
        </div>
      </div>

      {/* 问事类型 */}
      {fieldByName['question_type'] && (
        <ScalarField
          f={fieldByName['question_type']}
          value={inputData['question_type']}
          onChange={(v) => updateField('question_type', v)}
          inputData={inputData}
          onSiblingChange={updateField}
        />
      )}
    </>
  );
}

/* 数字能量专属表单：数字类型（先选）→ 动态第二输入框 */
function NumberForm({ fieldByName, inputData, updateField }: {
  fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>;
  updateField: (n: string, v: unknown) => void;
}) {
  const typeField = fieldByName['number_type'];
  const strField = fieldByName['number_string'];
  const typeVal = (inputData['number_type'] as string) || (typeField?.default as string) || 'phone';
  const hint = NUMBER_TYPE_HINT[typeVal] || NUMBER_TYPE_HINT['other'];

  return (
    <>
      {/* 第一步：数字类型 */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          数字类型<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          {typeField?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('number_type', opt)} style={segBtn(typeVal === opt)}>
              {typeField.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
      </div>

      {/* 第二步：根据数字类型动态提示 */}
      {strField && (
        <div style={{ padding: '0 20px 8px' }}>
          <label style={{ display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 }}>
            {hint.label}<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
          </label>
          <input
            type="text"
            value={String(inputData['number_string'] ?? '')}
            onChange={(e) => updateField('number_string', e.target.value)}
            placeholder={hint.placeholder}
            maxLength={hint.maxLen}
            style={FIELD_INPUT}
          />
        </div>
      )}
    </>
  );
}

/* 面相手相专属表单：分析类型（面相/手相）→ 上传图片 */
function FacePalmForm({ fieldByName, inputData, updateField }: {
  fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>;
  updateField: (n: string, v: unknown) => void;
}) {
  const typeField = fieldByName['type'];
  const typeVal = (inputData['type'] as string) || typeField?.options?.[0] || 'face';
  const imageVal = (inputData['image'] as string) || '';

  /* 默认选中第一个分析类型，保证提交时携带 type */
  useEffect(() => {
    if (!inputData['type'] && typeField?.options?.length) {
      updateField('type', typeField.options[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [typeField]);

  const onPick = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => updateField('image', reader.result as string);
    reader.readAsDataURL(file);
  };

  return (
    <>
      {/* 分析类型 */}
      <div style={{ padding: '0 20px 16px' }}>
        <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
          分析类型<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
        </label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
          {typeField?.options?.map((opt: string) => (
            <button key={opt} onClick={() => updateField('type', opt)} style={segBtn(typeVal === opt)}>
              {typeField.options_labels?.[opt] || opt}
            </button>
          ))}
        </div>
      </div>

      {/* 上传图片 */}
      <div style={{ padding: '0 20px 8px' }}>
        <label style={{ display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 }}>
          上传图片
        </label>
        {imageVal ? (
          <div style={{ position: 'relative', width: '100%' }}>
            <img
              src={imageVal}
              alt="预览"
              style={{ width: '100%', maxHeight: 220, objectFit: 'contain', borderRadius: 12, border: '1px solid var(--border)', display: 'block' }}
            />
            <button
              onClick={() => updateField('image', '')}
              style={{ position: 'absolute', top: 8, right: 8, background: 'rgba(0,0,0,0.55)', color: '#fff', border: 'none', borderRadius: '50%', width: 26, height: 26, cursor: 'pointer', fontSize: 14, lineHeight: '24px' }}
            >✕</button>
          </div>
        ) : (
          <label style={{
            display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8,
            width: '100%', height: 140, border: '1px dashed var(--border)', borderRadius: 12,
            cursor: 'pointer', color: 'var(--text-light)', fontSize: 13,
          }}>
          📷 点击上传面相 / 手相照片
          <input type="file" accept="image/*" onChange={onPick} style={{ display: 'none' }} />
        </label>
        )}
      </div>
    </>
  );
}

function FengshuiForm({ fieldByName, inputData, updateField }: {
  fieldByName: Record<string, InputField>;
  inputData: Record<string, unknown>;
  updateField: (n: string, v: unknown) => void;
}) {
  const imageVal = (inputData['image'] as string) || '';

  const onPick = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => updateField('image', reader.result as string);
    reader.readAsDataURL(file);
  };

  return (
    <div style={{ padding: '0 20px 8px' }}>
      <label style={{ display: 'block', marginBottom: 6, fontSize: 13, color: 'var(--text)', fontWeight: 500 }}>
        上传户型 / 住宅图片<span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>
      </label>
      {imageVal ? (
        <div style={{ position: 'relative', width: '100%' }}>
          <img
            src={imageVal}
            alt="预览"
            style={{ width: '100%', maxHeight: 260, objectFit: 'contain', borderRadius: 12, border: '1px solid var(--border)', display: 'block' }}
          />
          <button
            onClick={() => updateField('image', '')}
            style={{ position: 'absolute', top: 8, right: 8, background: 'rgba(0,0,0,0.55)', color: '#fff', border: 'none', borderRadius: '50%', width: 26, height: 26, cursor: 'pointer', fontSize: 14, lineHeight: '24px' }}
          >✕</button>
        </div>
      ) : (
        <label style={{
          display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8,
          width: '100%', height: 150, border: '1px dashed var(--border)', borderRadius: 12,
          cursor: 'pointer', color: 'var(--text-light)', fontSize: 13,
        }}>
          🏠 点击上传户型图 / 住宅照片
          <span style={{ fontSize: 11, opacity: 0.8 }}>后台算法将依据图片分析房屋各个方位吉凶</span>
          <input type="file" accept="image/*" onChange={onPick} style={{ display: 'none' }} />
        </label>
      )}
    </div>
  );
}

/* 列表型字段规整：文本/数组 → number[]，提交后端前调用 */
function normalizeLists(data: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = { ...data };
  for (const k of ['coins_result', 'manual_yao', 'dong_yao']) {
    const v = out[k];
    if (v === undefined) continue;
    if (Array.isArray(v)) out[k] = (v as unknown[]).map((x) => Number(x));
    else if (typeof v === 'string') out[k] = v.split(',').map((s) => s.trim()).filter(Boolean).map(Number);
  }
  return out;
}

/* 环形进度条（SVG） */
function ScoreRing({ score, color }: { score: number; color: string }) {
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  return (
    <svg width="108" height="108" viewBox="0 0 108 108" style={{ transform: 'rotate(-90deg)' }}>
      <circle cx="54" cy="54" r={radius} fill="none" stroke="#E8E6EE" strokeWidth="8" />
      <circle
        cx="54" cy="54" r={radius} fill="none" stroke={color} strokeWidth="8"
        strokeLinecap="round" strokeDasharray={circumference} strokeDashoffset={offset}
        style={{ transition: 'stroke-dashoffset 1s ease' }}
      />
    </svg>
  );
}

/* —— 结果页美化 & 输入校验辅助 —— */
/* 数字输入字段的合法范围（防止用户填负数 / 越界） */
const INT_RANGE: Record<string, { min: number; max: number }> = {
  year:   { min: 1900, max: new Date().getFullYear() },
  month:  { min: 1,    max: 12 },
  day:    { min: 1,    max: 31 },
  hour:   { min: 0,    max: 23 },
  minute: { min: 0,    max: 59 },
};
const DEFAULT_RANGE = { min: 0, max: 999999 };
function rangeOf(name: string) {
  return INT_RANGE[name] || DEFAULT_RANGE;
}
function clampInt(name: string, raw: string): number | string {
  if (raw === '' || raw === null || raw === undefined) return '';
  const { min, max } = rangeOf(name);
  let n = Number(raw);
  if (!Number.isFinite(n)) return '';
  if (n < 0) return Math.max(min, 0); // 负数立即拦截，绝不显示
  if (n > max) return max;            // 超出上限立即拦截
  return n;                            // 允许 [0,max] 内自由输入；年份可暂低于下限，失焦时校正
}

/* 失焦时把低于下限的值校正为下限（如年份 88 → 1900，月份 0 → 1），保证最终无负数/越界 */
function clampToMinOnBlur(name: string, currentVal: unknown, setVal: (v: number | string) => void) {
  if (currentVal === '' || currentVal == null) return;
  const n = typeof currentVal === 'number' ? currentVal : Number(currentVal);
  if (!Number.isFinite(n)) return;
  const { min } = rangeOf(name);
  if (n < min) setVal(min);
}

/* 任意值 → 可读短文本（用于「排盘数据」卡片） */
function formatValue(v: unknown): string {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') return String(v);
  if (Array.isArray(v)) {
    if (v.length === 0) return '—';
    if (v.every((x) => typeof x !== 'object')) return v.join('、');
    return `共 ${v.length} 项`;
  }
  if (typeof v === 'object') {
    const parts = Object.entries(v as Record<string, unknown>).map(
      ([k, val]) => `${k}: ${formatValue(val)}`
    );
    const s = parts.join('，');
    return s.length > 60 ? s.slice(0, 60) + '…' : s;
  }
  return String(v);
}

/* 报告正文：按行渲染，标题/表格/正文分别处理，避免 ASCII 表错位 */
const CONTENT_HEADING = /^【.+】|^[一二三四五六七八九十]+、|^#{1,4}\s/;
const CONTENT_TABLE = /[─│┌┐└┘├┤┬┴┼]|^\s*\S+\s{2,}\S+/;
function ReportBody({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div style={{ fontSize: 13, lineHeight: 1.9, color: 'var(--text)' }}>
      {lines.map((line, i) => {
        const text = line.trimEnd();
        if (text === '') return <div key={i} style={{ height: 8 }} />;
        if (CONTENT_HEADING.test(text)) {
          return (
            <div key={i} style={{ fontSize: 14, fontWeight: 700, color: 'var(--purple-primary)', marginTop: 12, marginBottom: 4 }}>
              {text}
            </div>
          );
        }
        if (CONTENT_TABLE.test(text) && !/[\u4e00-\u9fff]/.test(text)) {
          return (
            <div key={i} style={{ fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', fontSize: 12, whiteSpace: 'pre', overflowX: 'auto', color: 'var(--text-muted)' }}>
              {text}
            </div>
          );
        }
        return <div key={i} style={{ whiteSpace: 'pre-wrap' }}>{text}</div>;
      })}
    </div>
  );
}

/* 「排盘数据」卡片：把后端 result 结构化数据渲染为网格（跳过元字段） */
const RESULT_SKIP = new Set(['method', 'question_type', 'calc_path', 'cast_meta', 'input_calendar']);
function ResultData({ result }: { result: Record<string, unknown> }) {
  const entries = Object.entries(result).filter(([k]) => !RESULT_SKIP.has(k) && k !== 'composite');
  if (entries.length === 0) return null;
  return (
    <div style={{ background: 'var(--card-bg)', borderRadius: 'var(--radius)', boxShadow: 'var(--shadow-sm)', padding: '14px 16px', marginBottom: 12 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
        <span style={{ fontSize: 14, fontWeight: 700, color: 'var(--text)' }}>排盘数据</span>
        <span style={{ fontSize: 11, color: 'var(--text-light)' }}>· 后端原始推算</span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 8 }}>
        {entries.map(([k, v]) => (
          <div key={k} style={{ background: 'var(--bg)', borderRadius: 10, padding: '8px 10px', border: '1px solid var(--border-light)' }}>
            <div style={{ fontSize: 11, color: 'var(--text-light)', marginBottom: 2, wordBreak: 'break-all' }}>{k}</div>
            <div style={{ fontSize: 13, color: 'var(--text)', fontWeight: 500, wordBreak: 'break-word' }}>{formatValue(v)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function CastPanel() {
  const { castPanelOpen, selectedEngine, closeCastPanel, castCustomerId, saveRecordAction, user } = useAppStore();
  const [inputData, setInputData] = useState<Record<string, unknown>>({});
  const [result, setResult] = useState<CastResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [showInput, setShowInput] = useState(true);
  /* 当前用户权限：已登录则从全局用户态读取，未登录默认 free；
     不再提供手动切换，直接绑定账号权限 */
  const userPerm = user?.permission_level || 'free';
  /* 保存记录状态 */
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [sharePublic, setSharePublic] = useState(false);

  const fields: InputField[] = useMemo(
    () => selectedEngine?.input_schema?.fields || [],
    [selectedEngine]
  );

  /* 起卦方式（method）分组：若该引擎带 method 字段且有对应映射，则按所选方式显隐字段 */
  const methodField = fields.find((f) => f.name === 'method' || f.label === '起卦方式');
  const engineMethodMap = selectedEngine ? METHOD_FIELD_MAP[selectedEngine.id] : undefined;
  const showMethodTabs = !!methodField && !!engineMethodMap;
  const currentMethod =
    (inputData.method as string) || methodField?.default || methodField?.options?.[0] || '';
  /* null 表示「全部展示」（无 method 分组的引擎）；否则为该方法对应可见字段集合 */
  const visibleNames = useMemo<Set<string> | null>(() => {
    if (!showMethodTabs) return null;
    const set = new Set<string>(engineMethodMap![currentMethod] || []);
    ALWAYS_SHOW.forEach((n) => set.add(n));
    return set;
  }, [showMethodTabs, engineMethodMap, currentMethod, fields]);

  /* 字段名 → 字段定义，供分组渲染取 label/type */
  const fieldByName = useMemo(() => {
    const m: Record<string, InputField> = {};
    fields.forEach((f) => { m[f.name] = f; });
    return m;
  }, [fields]);

  /* 四柱八字 / 紫微斗数：共用专属结构化表单（公历/农历切换 + 出生时间 + 性别 + 姓名 + 出生地） */
  const isBazi = selectedEngine?.id === 'bazi' || selectedEngine?.id === 'ziwei';
  /* 数字能量：数字类型（先选）→ 动态第二输入框 */
  const isNumber = selectedEngine?.id === 'number';
  /* 面相手相：分析类型（面相/手相）→ 上传图片 */
  const isFacePalm = selectedEngine?.id === 'face_palm';
  /* 风水预测：仅上传图片，后台算法据图分析房屋方位 */
  const isFengshui = selectedEngine?.id === 'fengshui';
  /* 奇门遁甲：历法切换 + 年/月/日/时 小框（参考四柱八字样式） */
  const isQimen = selectedEngine?.id === 'qimen';

  /* 方案一：每次「打开面板」即重置会话状态，杜绝跨引擎串味。
     依赖 castPanelOpen + selectedEngine：
     - 关闭时（castPanelOpen=false）不执行；
     - 打开任意引擎（含重开同一引擎）都清空本地结果/输入，进入干净排盘态。
     该 effect 必须声明在「起卦方式默认」与「档案预填」之前，保证重置先跑、预填后跑。 */
  useEffect(() => {
    if (!castPanelOpen) return;
    setInputData({});
    setResult(null);
    setShowInput(true);
    setSaved(false);
    setSharePublic(false);
  }, [castPanelOpen, selectedEngine]);

  /* 进入面板时若未选方式，默认取第一个，保证提交时携带 method */
  useEffect(() => {
    if (methodField && !inputData.method && methodField.options?.length) {
      updateField('method', methodField.options[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [methodField]);

  /* 从档案跳转排盘时，自动把档案生辰预填进表单 */
  useEffect(() => {
    if (!selectedEngine || castCustomerId == null) return;
    let cancelled = false;
    fetchProfile(castCustomerId)
      .then((p) => {
        if (cancelled) return;
        const pre: Record<string, unknown> = {};
        const has = (n: string) => fields.some((f) => f.name === n);
        const [y, m, d] = (p.birth_date || '').split('-').map((s) => Number(s));
        if (has('year') && y) pre.year = y;
        if (has('month') && m) pre.month = m;
        if (has('day') && d) pre.day = d;
        const [hh, mm] = (p.birth_time || '').split(':').map((s) => Number(s));
        if (has('hour') && hh) pre.hour = hh;
        if (has('minute') && mm != null) pre.minute = mm;
        if (has('gender')) {
          pre.gender = p.gender === '女' ? 'female' : p.gender === '男' ? 'male' : p.gender || '';
        }
        if (has('birth_place') && p.birth_place) pre.birth_place = p.birth_place;
        /* 合并而非覆盖：保留重置后自动选中的起卦方式等字段 */
        if (Object.keys(pre).length) setInputData((prev) => ({ ...prev, ...pre }));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [selectedEngine, castCustomerId]); // eslint-disable-line

  const handleCast = async () => {
    if (!selectedEngine) return;
    setLoading(true);
    setResult(null);
    setSaved(false);
    try {
      // 问题类型选「其他」时，用用户填写的自定义问题作为问事类型
      const rawQt = (inputData.question_type as string) || '';
      const resolvedQt = (rawQt === '其他' && inputData.question_text)
        ? (inputData.question_text as string)
        : (rawQt || '运势');
      const submitData: Record<string, unknown> = { ...inputData };
      /* 提交前最终净化：所有整型字段钳到合法区间，杜绝负数/越界进入后端 */
      for (const f of fields) {
        if (f.type === 'int') {
          const v = submitData[f.name];
          if (typeof v === 'number' && Number.isFinite(v)) {
            const r = rangeOf(f.name);
            submitData[f.name] = Math.min(r.max, Math.max(r.min, Math.round(v)));
          }
        }
      }
      if (rawQt === '其他' && inputData.question_text) {
        submitData.question_type = inputData.question_text;
        submitData.question_text = inputData.question_text;
      }
      const data = await castEngine(selectedEngine.id, {
        input_data: normalizeLists(submitData),
        question_type: resolvedQt,
        permission_level: userPerm,
      });
      setResult(data);
      setShowInput(false); /* 排盘后折叠输入区 */
    } catch {
      setResult({
        engine_id: selectedEngine.id,
        engine_name: selectedEngine.name,
        result: {},
        chart: {},
        report: {
          title: `${selectedEngine.name} — 排盘失败`,
          content: '请确认后端服务已启动（端口 8000）。',
          sections: [],
          permission_level: userPerm,
        },
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSaveRecord = async () => {
    if (!selectedEngine || !result) return;
    setSaving(true);
    const record: DivinationRecord = {
      engine_type: selectedEngine.id,
      input_data: inputData,
      result_data: result.result as Record<string, unknown>,
      analysis_data: result.analysis as Record<string, unknown> | undefined,
      report_data: result.report as unknown as Record<string, unknown> | undefined,
      question: ((inputData.question_type === '其他' && inputData.question_text)
        ? (inputData.question_text as string)
        : (inputData.question_type as string)) || '',
      tags: castCustomerId ? '已排盘' : '',
      customer_id: castCustomerId,
      is_public: sharePublic ? 1 : 0,
    };
    const ok = await saveRecordAction(record);
    setSaving(false);
    setSaved(ok);
  };

  const updateField = (name: string, value: unknown) => {
    setInputData((prev) => ({ ...prev, [name]: value }));
  };

  /* 从 result 中提取综合评分信息 */
  const composite = result?.result?.composite as
    | { score?: number; level?: string; comment?: string; breakdown?: Record<string, number> }
    | undefined;

  const score = composite?.score ?? 0;
  const level = composite?.level ?? '';
  const levelStyle = LEVEL_STYLE[level] || LEVEL_STYLE['中平'];
  const userPermNum = PERM_LEVEL[userPerm] ?? 0;

  if (!castPanelOpen || !selectedEngine) return null;
  if (selectedEngine.id === 'ziwei') return <ZiweiWorkspace key={castCustomerId ?? 'standalone'} customerId={castCustomerId} onClose={closeCastPanel} />;

  return (
    <>
      {/* 遮罩 */}
      <div onClick={closeCastPanel} style={{
        position: 'fixed', inset: 0, background: 'rgba(26,26,30,0.55)', zIndex: 2000,
      }} />

      {/* 面板 */}
      <div style={{
        position: 'fixed', left: 0, right: 0, bottom: 0, maxHeight: '92vh',
        maxWidth: '880px', marginLeft: 'auto', marginRight: 'auto',
        background: 'var(--bg)', borderRadius: '20px 20px 0 0',
        boxShadow: '0 -4px 28px rgba(0,0,0,0.18)',
        padding: '0 0 30px', overflowY: 'auto', zIndex: 2001,
        animation: 'slideUp 0.25s ease',
      }}>
        {/* 顶部 Header */}
        <div style={{
          display: 'flex', alignItems: 'center', padding: '14px 20px',
          position: 'sticky', top: 0, background: 'var(--bg)', zIndex: 5,
          borderBottom: result ? '1px solid var(--border-light)' : 'none',
        }}>
          <button onClick={closeCastPanel} style={{
            background: 'none', border: 'none', fontSize: 22, color: 'var(--text-muted)',
            cursor: 'pointer', padding: '4px 8px', marginRight: 8,
          }}>✕</button>
          <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--purple-primary)', flex: 1 }}>
            {selectedEngine.name} — 排盘
          </div>
          {result && (
            <button onClick={() => setShowInput(!showInput)} style={{
              background: 'var(--card-bg)', border: '1px solid var(--border)',
              borderRadius: 8, padding: '5px 12px', fontSize: 12, color: 'var(--text-muted)',
              cursor: 'pointer',
            }}>
              {showInput ? '收起输入' : '修改参数'}
            </button>
          )}
        </div>

        {/* 输入表单区（可折叠） */}
        {showInput && (
          <div style={{ padding: '14px 0 0' }}>
            {/* 起卦方式分段选择（按所选方式显隐下方字段） */}
            {showMethodTabs && methodField && (
              <div style={{ padding: '0 20px 16px' }}>
                <label style={{ fontSize: 13, color: 'var(--text)', fontWeight: 600, display: 'block', marginBottom: 10 }}>
                  起卦方式
                </label>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
                  {methodField.options?.map((opt) => {
                    const active = currentMethod === opt;
                    return (
                      <button
                        key={opt}
                        onClick={() => updateField('method', opt)}
                        style={{
                          padding: '9px 16px', fontSize: 13, borderRadius: 12, cursor: 'pointer',
                          border: active ? '1px solid var(--purple-primary)' : '1px solid var(--border)',
                          background: active ? 'var(--purple-primary)' : 'var(--card-bg)',
                          color: active ? '#fff' : 'var(--text-muted)',
                          fontWeight: active ? 600 : 400,
                          boxShadow: active ? '0 2px 8px rgba(107,63,160,0.25)' : 'none',
                          transition: 'all 0.15s',
                        }}
                      >
                        {methodField.options_labels?.[opt] || opt}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {fields.length === 0 ? (
              <div style={{ padding: '0 20px', marginBottom: 14 }}>
                <label style={{ fontSize: 13, color: 'var(--text-light)' }}>
                  该引擎暂未配置输入参数，将使用默认参数排盘
                </label>
              </div>
            ) : isBazi ? (
              <BaziForm fieldByName={fieldByName} inputData={inputData} updateField={updateField} />
            ) : isFacePalm ? (
              <FacePalmForm fieldByName={fieldByName} inputData={inputData} updateField={updateField} />
            ) : isFengshui ? (
              <FengshuiForm fieldByName={fieldByName} inputData={inputData} updateField={updateField} />
            ) : isQimen ? (
              <QimenForm fieldByName={fieldByName} inputData={inputData} updateField={updateField} />
            ) : isNumber ? (
              <NumberForm fieldByName={fieldByName} inputData={inputData} updateField={updateField} />
            ) : (
              <>
                {/* 分组「专属输入块」优先渲染 */}
                {FIELD_GROUPS.map((grp) => {
                  const visibleMembers = grp.names.filter(
                    (n) => fieldByName[n] && (visibleNames === null || visibleNames.has(n))
                  );
                  if (visibleMembers.length === 0) return null;
                  return (
                    <GroupBlock
                      key={grp.key}
                      kind={grp.kind}
                      members={visibleMembers}
                      fieldByName={fieldByName}
                      inputData={inputData}
                      updateField={updateField}
                    />
                  );
                })}

                {/* 剩余零散字段（非分组成员） */}
                {fields
                  .filter((f) => {
                    if (visibleNames === null) return true;        // 无 method 分组：全部展示
                    if (f.name === 'method') return false;          // 起卦方式已单独渲染
                    if (FIELD_GROUPS.some((g) => g.names.includes(f.name))) return false; // 分组已渲染
                    return visibleNames.has(f.name);
                  })
                  .map((f) => (
                    <ScalarField
                      key={f.name}
                      f={f}
                      value={inputData[f.name]}
                      onChange={(v) => updateField(f.name, v)}
                      inputData={inputData}
                      onSiblingChange={updateField}
                    />
                  ))}
              </>
            )}

            <div style={{ padding: '4px 20px 14px' }}>
              <button className="primary-btn" onClick={handleCast} disabled={loading} style={{ width: '100%' }}>
                {loading ? '排盘中...' : '开始排盘'}
              </button>
            </div>
          </div>
        )}

        {/* 排盘结果 */}
        {result && (
          result.engine_id === 'bazi' ? (
            <BaziResultView result={result} />
          ) : result.engine_id === 'ziwei' ? (
            <ZiweiResultView result={result} />
          ) : (
          <div style={{ padding: '0 16px' }}>
            {/* 综合评分卡（仅当有 composite.score 时显示） */}
            {composite?.score != null && (
              <div style={{
                background: 'linear-gradient(135deg, var(--card-bg), var(--purple-bg))', borderRadius: 'var(--radius-lg)',
                boxShadow: 'var(--shadow)', padding: '18px 16px', marginBottom: 12,
                border: '1px solid var(--border-light)',
                display: 'flex', alignItems: 'center', gap: 16,
              }}>
                {/* 环形进度 */}
                <div style={{ position: 'relative', flexShrink: 0 }}>
                  <ScoreRing score={score} color={levelStyle.color} />
                  <div style={{
                    position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
                    display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                  }}>
                    <div style={{ fontSize: 28, fontWeight: 700, color: levelStyle.color, lineHeight: 1 }}>
                      {score}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-light)', marginTop: 2 }}>分</div>
                  </div>
                </div>
                {/* 等级 + 评论 + 明细 */}
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{
                    display: 'inline-block', padding: '3px 12px', borderRadius: 12,
                    background: levelStyle.bg, color: levelStyle.color,
                    fontSize: 14, fontWeight: 700, marginBottom: 6,
                  }}>
                    {levelStyle.icon} {level}
                  </div>
                  {composite?.comment && (
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.6, marginBottom: 8 }}>
                      {composite.comment}
                    </div>
                  )}
                  {composite?.breakdown && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                      {Object.entries(composite.breakdown).map(([k, v]) => (
                        <span key={k} style={{
                          fontSize: 11, padding: '2px 8px', borderRadius: 8,
                          background: 'var(--purple-bg)', color: 'var(--purple-primary)',
                        }}>
                          {k} {v}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* 报告标题（当无 composite 时作为主标题） */}
            {result.report.title && !composite?.score && (
              <div style={{
                background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                color: '#fff', borderRadius: 'var(--radius)', padding: '14px 16px', marginBottom: 12,
                fontSize: 15, fontWeight: 600,
              }}>
                {result.report.title}
              </div>
            )}

            {/* 报告正文（content，标题/表格/正文分别渲染，避免 ASCII 表错位） */}
            {result.report.content && (
              <div style={{
                background: 'var(--card-bg)', borderRadius: 'var(--radius)', boxShadow: 'var(--shadow-sm)',
                padding: '14px 16px', marginBottom: 12,
              }}>
                <ReportBody content={result.report.content} />
              </div>
            )}

            {/* 排盘数据：后端 result 结构化数据（之前被丢弃，现渲染为卡片网格） */}
            {result.result && typeof result.result === 'object' && (
              <ResultData result={result.result as Record<string, unknown>} />
            )}

            {/* Sections 卡片列表（权限分层） */}
            {result.report.sections.length > 0 && (
              <div>
                {result.report.sections.map((section: ReportSection, idx: number) => {
                  const sPerm = (section as ReportSection & { permission_level?: string }).permission_level || 'free';
                  const sPermNum = PERM_LEVEL[sPerm] ?? 0;
                  const locked = sPermNum > userPermNum;

                  if (locked) {
                    /* 锁定占位卡 */
                    return (
                      <div key={idx} style={{
                        background: 'var(--card-bg)', borderRadius: 'var(--radius)',
                        border: '1px dashed var(--border)', padding: '14px 16px', marginBottom: 8,
                        display: 'flex', alignItems: 'center', gap: 12, opacity: 0.75,
                      }}>
                        <div style={{
                          width: 36, height: 36, borderRadius: '50%', flexShrink: 0,
                          background: 'var(--purple-bg)', display: 'flex', alignItems: 'center', justifyContent: 'center',
                          fontSize: 16,
                        }}>🔒</div>
                        <div style={{ flex: 1 }}>
                          <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-muted)' }}>
                            {section.title}
                          </div>
                          <div style={{ fontSize: 11, color: 'var(--text-light)', marginTop: 2 }}>
                            {sPerm === 'paid' ? '付费会员可查看' : '命理师级别可查看'} · 升级权限解锁
                          </div>
                        </div>
                        <button style={{
                          padding: '5px 12px', fontSize: 12, borderRadius: 12, cursor: 'pointer',
                          background: 'var(--gold-light)', color: 'var(--gold-dark)',
                          border: '1px solid rgba(232,193,112,0.4)', fontWeight: 600,
                        }}>升级</button>
                      </div>
                    );
                  }

                  /* 可查看的内容卡 */
                  return (
                    <div key={idx} style={{
                      background: 'var(--card-bg)', borderRadius: 'var(--radius)', boxShadow: 'var(--shadow-sm)',
                      padding: '14px 16px', marginBottom: 8,
                      borderLeft: sPerm === 'master' ? '3px solid var(--gold)'
                                : sPerm === 'paid' ? '3px solid var(--purple-secondary)'
                                : '3px solid var(--border-light)',
                    }}>
                      <div style={{
                        display: 'flex', alignItems: 'center', marginBottom: 8, gap: 8,
                      }}>
                        <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--text)', flex: 1 }}>
                          {section.title}
                        </div>
                        {sPerm !== 'free' && (
                          <span style={{
                            fontSize: 10, padding: '1px 6px', borderRadius: 6,
                            background: sPerm === 'master' ? 'var(--gold-light)' : 'var(--purple-bg)',
                            color: sPerm === 'master' ? 'var(--gold-dark)' : 'var(--purple-primary)',
                          }}>
                            {sPerm === 'master' ? '命理师' : '付费'}
                          </span>
                        )}
                      </div>
                      <div style={{
                        whiteSpace: 'pre-wrap', lineHeight: 1.75, fontSize: 13,
                        color: 'var(--text)', fontFamily: 'var(--font-serif)',
                      }}>
                        {section.content}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* 保存排盘记录 */}
            <div style={{ marginTop: 14, padding: '0 4px', display: 'flex', justifyContent: 'center' }}>
              <label style={{
                display: 'flex', alignItems: 'center', gap: 6,
                fontSize: 12, color: 'var(--text-muted)', cursor: 'pointer', marginRight: 14,
              }}>
                <input
                  type="checkbox"
                  checked={sharePublic}
                  onChange={(e) => setSharePublic(e.target.checked)}
                  style={{ cursor: 'pointer' }}
                />
                分享到云案例（公开可见）
              </label>
              {saved ? (
                <span style={{ color: '#2EAA6F', fontSize: 13, fontWeight: 600 }}>✓ 记录已保存</span>
              ) : (
                <button
                  onClick={handleSaveRecord}
                  disabled={saving}
                  style={{
                    padding: '9px 24px', background: 'var(--purple-primary)', color: '#fff',
                    border: 'none', borderRadius: 10, fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  }}
                >
                  {saving ? '保存中...' : '💾 保存排盘记录'}
                </button>
              )}
            </div>
          </div>
          )
        )}
      </div>
    </>
  );
}
