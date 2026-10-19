/* ============================================================
   首页 Tab — 档案管理中心（真数据 + CRUD）
   子Tab: 档案列表 / 名人库 / 云案例
   ============================================================ */
import { useState, useEffect } from 'react';
import { useAppStore } from '@/store/appStore';
import { fetchFamousProfiles, type Profile } from '@/api/profiles';
import { fetchPublicCases, setRecordPublic, type DivinationRecord } from '@/api/records';
import { useAuth } from '@/hooks/useAuth';
import Icon from '@/components/common/Icon';
import ProfileFormPanel from '@/components/common/ProfileFormPanel';

const SUB_TABS = ['档案列表', '名人库', '云案例'] as const;
const FILTERS = ['全部', '朋友', '客户', '家人', '已排盘', '待跟进'];
const FAMOUS_SCHOOLS = ['全部', '帝王', '名臣', '文人', '女性', '革命家'];

export default function HomePage() {
  const {
    profiles, profilesLoading, selectedProfileId,
    loadProfiles, searchProfilesAction, removeProfile, selectProfile,
    setActiveTab, setPendingCastCustomer,
    records, recordsLoading, loadRecords, engines, loadEngines,
  } = useAppStore();
  const { user } = useAuth();

  const [activeSub, setActiveSub] = useState<typeof SUB_TABS[number]>('档案列表');
  const [activeFilter, setActiveFilter] = useState('全部');
  const [searchKeyword, setSearchKeyword] = useState('');
  const [formOpen, setFormOpen] = useState<null | { mode: 'create' | 'edit'; data?: Profile | null }>(null);
  const [famous, setFamous] = useState<Profile[]>([]);
  const [famousLoading, setFamousLoading] = useState(false);
  const [famousSchool, setFamousSchool] = useState('全部');
  const [famousKeyword, setFamousKeyword] = useState('');
  const [famousSelected, setFamousSelected] = useState<Profile | null>(null);
  const [cases, setCases] = useState<DivinationRecord[]>([]);
  const [casesLoading, setCasesLoading] = useState(false);
  const [caseEngine, setCaseEngine] = useState('全部');
  const [caseKeyword, setCaseKeyword] = useState('');
  const [caseDetail, setCaseDetail] = useState<DivinationRecord | null>(null);

  /* 进入首页自动加载档案 */
  useEffect(() => {
    if (activeSub === '档案列表') {
      loadProfiles(activeFilter);
    }
  }, [activeSub, activeFilter]); // eslint-disable-line

  /* 选中档案变化时，加载该档案的关联排盘记录 */
  useEffect(() => {
    if (selectedProfileId) {
      loadRecords(selectedProfileId);
    }
  }, [selectedProfileId]); // eslint-disable-line

  /* 进入名人库时加载共享名人档案 */
  useEffect(() => {
    if (activeSub !== '名人库') return;
    setFamousLoading(true);
    fetchFamousProfiles({
      keyword: famousKeyword.trim() || undefined,
      school: famousSchool === '全部' ? undefined : famousSchool,
    })
      .then((r) => {
        setFamous(r.profiles || []);
        setFamousSelected((prev) => prev && (r.profiles || []).find((p) => p.id === prev.id) || null);
      })
      .catch(() => setFamous([]))
      .finally(() => setFamousLoading(false));
  }, [activeSub, famousSchool, famousKeyword]);

  /* 云案例：加载引擎名册 + 公开案例 */
  useEffect(() => {
    if (engines.length === 0) loadEngines().catch(() => {});
  }, [engines.length, loadEngines]);

  useEffect(() => {
    if (activeSub !== '云案例') return;
    setCasesLoading(true);
    fetchPublicCases({
      engine_type: caseEngine === '全部' ? undefined : caseEngine,
      keyword: caseKeyword.trim() || undefined,
    })
      .then((r) => setCases(r.records || []))
      .catch(() => setCases([]))
      .finally(() => setCasesLoading(false));
  }, [activeSub, caseEngine, caseKeyword]);

  const handleSearch = () => {
    if (activeSub === '档案列表') {
      searchProfilesAction(searchKeyword);
    }
  };

  const handleDelete = async () => {
    if (!selectedProfileId) {
      alert('请先选择要删除的档案');
      return;
    }
    if (!confirm('确认删除该档案？删除后不可恢复。')) return;
    const ok = await removeProfile(selectedProfileId);
    if (!ok) alert('删除失败，请检查后端服务');
    else selectProfile(null);
  };

  const handleCast = () => {
    if (!selectedProfileId) {
      alert('请先选择一个档案，再进行排盘');
      return;
    }
    /* 暂存待绑定档案，跳转到术数 Tab，用户选引擎时自动关联 */
    setPendingCastCustomer(selectedProfileId);
    setActiveTab('divination');
  };

  const handleFamousCast = () => {
    if (!famousSelected?.id) return;
    setPendingCastCustomer(famousSelected.id);
    setActiveTab('divination');
  };

  const handleUnshare = async (id: number) => {
    try {
      await setRecordPublic(id, false);
      setCases((prev) => prev.filter((c) => c.id !== id));
      setCaseDetail(null);
    } catch {
      alert('取消分享失败，请确认你是该案例的作者');
    }
  };

  const selectedProfile = profiles.find((p) => p.id === selectedProfileId);

  return (
    <div>
      {/* Sub tabs */}
      <div style={{
        display: 'flex', background: 'var(--card-bg)', margin: '12px 0 8px',
        borderRadius: 10, padding: 4, boxShadow: 'var(--shadow)',
      }}>
        {SUB_TABS.map((tab) => (
          <div key={tab} onClick={() => setActiveSub(tab)} style={{
            flex: 1, textAlign: 'center', padding: '10px 0', fontSize: 14,
            fontWeight: activeSub === tab ? 600 : 500, borderRadius: 8,
            cursor: 'pointer', transition: 'all 0.2s',
            color: activeSub === tab ? '#fff' : 'var(--text-muted)',
            background: activeSub === tab
              ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
              : 'transparent',
          }}>{tab}</div>
        ))}
      </div>

      {/* 名人库 */}
      {activeSub === '名人库' ? (
        <div>
          <div style={{ fontSize: 12, color: 'var(--text-light)', margin: '4px 2px 8px' }}>
            收录明代及以后历史名人命盘资料；生辰为史料记载、时辰不详，仅供学习参考。
          </div>

          <div style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
            <input
              type="text"
              value={famousKeyword}
              onChange={(e) => setFamousKeyword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && setFamousKeyword(famousKeyword)}
              placeholder="搜索姓名 / 简介 / 流派..."
              style={{
                flex: 1, padding: '8px 12px', background: 'var(--card-bg)',
                border: '1px solid var(--border)', borderRadius: 10, fontSize: 13,
                color: 'var(--text)', outline: 'none',
              }}
            />
            <button onClick={() => setFamousKeyword(famousKeyword)} style={{
              padding: '0 16px', borderRadius: 10, border: 'none',
              background: 'var(--purple-bg)', color: 'var(--purple-primary)',
              fontSize: 13, fontWeight: 600, cursor: 'pointer',
            }}>搜索</button>
          </div>

          <div style={{ display: 'flex', gap: 6, padding: '0 0 8px', overflowX: 'auto' }}>
            {FAMOUS_SCHOOLS.map((s) => (
              <span key={s} onClick={() => setFamousSchool(s)} style={{
                padding: '5px 12px', borderRadius: 16,
                background: famousSchool === s ? 'var(--gold-light)' : 'var(--card-bg)',
                fontSize: 12,
                color: famousSchool === s ? 'var(--gold-dark)' : 'var(--text-muted)',
                whiteSpace: 'nowrap', cursor: 'pointer',
                border: famousSchool === s ? '1px solid rgba(232,193,112,0.3)' : '1px solid transparent',
              }}>{s}</span>
            ))}
          </div>

          {famousLoading ? (
            <div style={{ padding: '30px 14px', textAlign: 'center', color: 'var(--text-light)', fontSize: 13 }}>加载中...</div>
          ) : famous.length === 0 ? (
            <div style={{ padding: '40px 14px', textAlign: 'center', color: 'var(--text-light)' }}>
              <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
                <Icon name="users" size={34} strokeWidth={1.4} />
              </div>
              <div style={{ fontSize: 13 }}>暂无匹配的名人档案</div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 10 }}>
              {famous.map((p) => {
                const school = (p.tags || '').split(/[,，]/).map((t) => t.trim()).find((t) => t && t !== '名人库') || '';
                const active = famousSelected?.id === p.id;
                return (
                  <div
                    key={p.id}
                    onClick={() => setFamousSelected(active ? null : p)}
                    style={{
                      background: active ? 'var(--purple-bg)' : 'var(--card-bg)',
                      borderRadius: 12,
                      padding: 12,
                      cursor: 'pointer',
                      boxShadow: 'var(--shadow)',
                      border: active ? '1.5px solid var(--purple-primary)' : '1px solid transparent',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: 14, fontWeight: 700 }}>{p.name}</span>
                      {school && (
                        <span style={{ padding: '2px 8px', borderRadius: 10, fontSize: 10, background: 'var(--gold-light)', color: 'var(--gold-dark)' }}>
                          {school}
                        </span>
                      )}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', margin: '6px 0 2px', display: 'flex', alignItems: 'center', gap: 5 }}>
                      <Icon name="calendar" size={13} />{p.birth_date || '—'}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 4, display: 'flex', alignItems: 'center', gap: 5 }}>
                      <Icon name="pin" size={13} />{p.birth_place || '—'}
                    </div>
                    <div style={{
                      fontSize: 11, color: 'var(--text-light)', lineHeight: 1.55,
                      display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden',
                    }}>
                      {p.notes || ''}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {famousSelected && (
            <div style={{
              marginTop: 12, background: 'var(--card-bg)', borderRadius: 'var(--radius)',
              boxShadow: 'var(--shadow)', padding: '14px 16px',
              borderLeft: '3px solid var(--purple-primary)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ fontSize: 15, fontWeight: 600, flex: 1 }}>
                  {famousSelected.name}
                  <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 8 }}>{famousSelected.gender}</span>
                </div>
                <button onClick={handleFamousCast} style={{
                  padding: '7px 16px', borderRadius: 999, border: 'none', cursor: 'pointer',
                  background: 'var(--gold-light)', color: 'var(--gold-dark)', fontWeight: 700, fontSize: 13,
                }}>用此生辰排盘</button>
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.7 }}>
                {famousSelected.birth_date && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="calendar" size={13} />出生：{famousSelected.birth_date}
                  </div>
                )}
                {famousSelected.birth_place && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="pin" size={13} />出生地：{famousSelected.birth_place}
                  </div>
                )}
                {famousSelected.notes && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="edit" size={13} />{famousSelected.notes}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ) : activeSub === '云案例' ? (
        <div>
          <div style={{ fontSize: 12, color: 'var(--text-light)', margin: '4px 2px 8px' }}>
            易友主动分享的真实排盘案例；在排盘结果页勾选「分享到云案例」即可投稿。
          </div>

          <div style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
            <input
              type="text"
              value={caseKeyword}
              onChange={(e) => setCaseKeyword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && setCaseKeyword(caseKeyword)}
              placeholder="搜索问事 / 标签..."
              style={{
                flex: 1, padding: '8px 12px', background: 'var(--card-bg)',
                border: '1px solid var(--border)', borderRadius: 10, fontSize: 13,
                color: 'var(--text)', outline: 'none',
              }}
            />
            <button onClick={() => setCaseKeyword(caseKeyword)} style={{
              padding: '0 16px', borderRadius: 10, border: 'none',
              background: 'var(--purple-bg)', color: 'var(--purple-primary)',
              fontSize: 13, fontWeight: 600, cursor: 'pointer',
            }}>搜索</button>
          </div>

          <div style={{ display: 'flex', gap: 6, padding: '0 0 8px', overflowX: 'auto' }}>
            {['全部', ...engines.map((e) => e.id)].map((eid) => (
              <span key={eid} onClick={() => setCaseEngine(eid)} style={{
                padding: '5px 12px', borderRadius: 16,
                background: caseEngine === eid ? 'var(--gold-light)' : 'var(--card-bg)',
                fontSize: 12,
                color: caseEngine === eid ? 'var(--gold-dark)' : 'var(--text-muted)',
                whiteSpace: 'nowrap', cursor: 'pointer',
                border: caseEngine === eid ? '1px solid rgba(232,193,112,0.3)' : '1px solid transparent',
              }}>
                {eid === '全部' ? '全部' : (engines.find((e) => e.id === eid)?.name || eid)}
              </span>
            ))}
          </div>

          {casesLoading ? (
            <div style={{ padding: '30px 14px', textAlign: 'center', color: 'var(--text-light)', fontSize: 13 }}>加载中...</div>
          ) : cases.length === 0 ? (
            <div style={{ padding: '40px 14px', textAlign: 'center', color: 'var(--text-light)' }}>
              <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
                <Icon name="message" size={34} strokeWidth={1.4} />
              </div>
              <div style={{ fontSize: 13 }}>暂无公开案例，快去排盘并分享第一篇吧</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {cases.map((c) => {
                const eng = engines.find((e) => e.id === c.engine_type);
                return (
                  <div
                    key={c.id}
                    onClick={() => setCaseDetail(c)}
                    style={{
                      background: 'var(--card-bg)', borderRadius: 12, padding: '12px 14px',
                      cursor: 'pointer', boxShadow: 'var(--shadow)',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Icon name={eng?.icon || 'compass'} size={18} color="var(--purple-primary)" />
                      <span style={{ fontSize: 14, fontWeight: 700, flex: 1 }}>
                        {c.question || '未命名案例'}
                      </span>
                      <span style={{ fontSize: 11, color: 'var(--text-light)' }}>
                        {c.created_at?.substring(0, 10) || ''}
                      </span>
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 6 }}>
                      {eng?.name || c.engine_type} · 作者：{c.author_name || '—'}
                      {c.tags ? ` · ${c.tags}` : ''}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {caseDetail && (
            <div style={{
              position: 'fixed', inset: 0, zIndex: 1200, background: 'rgba(10,10,30,0.6)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16,
            }} onClick={() => setCaseDetail(null)}>
              <div
                onClick={(e) => e.stopPropagation()}
                style={{
                  background: 'var(--card-bg)', borderRadius: 16, width: 'min(720px, 94vw)',
                  maxHeight: '86vh', overflowY: 'auto', padding: '20px 22px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', marginBottom: 10 }}>
                  <div style={{ fontSize: 17, fontWeight: 800, flex: 1 }}>
                    {caseDetail.question || '排盘案例'}
                  </div>
                  <button onClick={() => setCaseDetail(null)} style={{
                    width: 28, height: 28, borderRadius: '50%', border: 'none',
                    background: 'rgba(139,92,246,0.1)', color: 'var(--purple-primary)', cursor: 'pointer',
                  }}><Icon name="close" size={14} /></button>
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 12 }}>
                  {engines.find((e) => e.id === caseDetail.engine_type)?.name || caseDetail.engine_type}
                  {' · '}{caseDetail.author_name || '—'}
                  {' · '}{caseDetail.created_at?.substring(0, 16).replace('T', ' ') || ''}
                </div>
                <div style={{
                  whiteSpace: 'pre-wrap', lineHeight: 1.8, fontSize: 13, color: 'var(--text)',
                  fontFamily: 'var(--font-serif)',
                }}>
                  {(caseDetail.report_data as { content?: string } | null)?.content || '该案例暂无报告内容'}
                </div>
                {user && caseDetail.user_id === user.id && (
                  <div style={{ marginTop: 16, textAlign: 'right' }}>
                    <button
                      onClick={() => handleUnshare(caseDetail.id as number)}
                      style={{
                        padding: '8px 16px', borderRadius: 10, border: '1px solid var(--danger)',
                        background: 'transparent', color: 'var(--danger)', fontSize: 12, fontWeight: 600, cursor: 'pointer',
                      }}
                    >取消分享</button>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ) : (
        <>
          {/* 搜索框 */}
          <div style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
            <input
              type="text"
              value={searchKeyword}
              onChange={(e) => setSearchKeyword(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="搜索姓名/备注/标签..."
              style={{
                flex: 1, padding: '8px 12px', background: 'var(--card-bg)',
                border: '1px solid var(--border)', borderRadius: 10, fontSize: 13,
                color: 'var(--text)', outline: 'none',
              }}
            />
            <button onClick={handleSearch} style={{
              padding: '0 16px', borderRadius: 10, border: 'none',
              background: 'var(--purple-bg)', color: 'var(--purple-primary)',
              fontSize: 13, fontWeight: 600, cursor: 'pointer',
            }}>搜索</button>
          </div>

          {/* Filter chips */}
          <div style={{ display: 'flex', gap: 6, padding: '0 0 8px', overflowX: 'auto' }}>
            {FILTERS.map((f) => (
              <span key={f} onClick={() => setActiveFilter(f)} style={{
                padding: '5px 12px', borderRadius: 16,
                background: activeFilter === f ? 'var(--gold-light)' : 'var(--card-bg)',
                fontSize: 12,
                color: activeFilter === f ? 'var(--gold-dark)' : 'var(--text-muted)',
                whiteSpace: 'nowrap', cursor: 'pointer',
                border: activeFilter === f ? '1px solid rgba(232,193,112,0.3)' : '1px solid transparent',
              }}>{f}</span>
            ))}
          </div>

          {/* Records table */}
          <div style={{
            background: 'var(--card-bg)', borderRadius: 'var(--radius)',
            boxShadow: 'var(--shadow)', overflow: 'hidden', fontSize: 13,
          }}>
            {/* 表头 */}
            <div style={{
              display: 'grid', gridTemplateColumns: '0.4fr 1.2fr 0.6fr 1.6fr 1.2fr',
              padding: '12px 14px', background: 'rgba(107,63,160,0.05)',
              fontWeight: 600, color: 'var(--purple-primary)', fontSize: 12,
            }}>
              <div></div>
              <div>姓名</div><div>性别</div><div>生辰</div><div>标签</div>
            </div>

            {/* 加载中 */}
            {profilesLoading && (
              <div style={{ padding: '30px 14px', textAlign: 'center', color: 'var(--text-light)', fontSize: 13 }}>
                加载中...
              </div>
            )}

            {/* 空状态 */}
            {!profilesLoading && profiles.length === 0 && (
              <div style={{ padding: '40px 14px', textAlign: 'center' }}>
                <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
                  <Icon name="list" size={34} strokeWidth={1.4} />
                </div>
                <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 12 }}>
                  暂无档案，点击「添加」创建第一个
                </div>
              </div>
            )}

            {/* 档案列表 */}
            {profiles.map((p, i) => {
              const isSelected = p.id === selectedProfileId;
              return (
                <div key={p.id || i} onClick={() => selectProfile(p.id || null)} style={{
                  display: 'grid', gridTemplateColumns: '0.4fr 1.2fr 0.6fr 1.6fr 1.2fr',
                  padding: '12px 14px', cursor: 'pointer',
                  borderBottom: i < profiles.length - 1 ? '1px solid var(--border-light)' : 'none',
                  background: isSelected ? 'var(--purple-bg)' : 'transparent',
                  transition: 'background 0.15s',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center' }}>
                    {isSelected && (
                      <span style={{ color: 'var(--purple-primary)', display: 'inline-flex' }}>
                        <Icon name="check" size={14} />
                      </span>
                    )}
                  </div>
                  <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontWeight: 500 }}>
                    {p.name || '—'}
                  </div>
                  <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {p.gender || '—'}
                  </div>
                  <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: 'var(--text-muted)' }}>
                    {[p.birth_date, p.birth_time].filter(Boolean).join(' ') || '—'}
                  </div>
                  <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {(p.tags || '').split(/[,，]/).filter(Boolean).map((t) => (
                      <span key={t} style={{
                        display: 'inline-block', padding: '1px 6px', marginRight: 4,
                        fontSize: 10, borderRadius: 6,
                        background: 'var(--gold-light)', color: 'var(--gold-dark)',
                      }}>{t}</span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>

          {/* 选中档案的详情卡 */}
          {selectedProfile && (
            <div style={{
              marginTop: 12, background: 'var(--card-bg)', borderRadius: 'var(--radius)',
              boxShadow: 'var(--shadow)', padding: '14px 16px',
              borderLeft: '3px solid var(--purple-primary)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', marginBottom: 8 }}>
                <div style={{ fontSize: 15, fontWeight: 600, flex: 1 }}>
                  {selectedProfile.name}
                  <span style={{ fontSize: 12, color: 'var(--text-muted)', marginLeft: 8 }}>
                    {selectedProfile.gender}
                  </span>
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-light)' }}>
                  创建于 {selectedProfile.created_at?.substring(0, 10)}
                </div>
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.7 }}>
                {selectedProfile.birth_date && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="calendar" size={13} />出生：{selectedProfile.birth_date} {selectedProfile.birth_time}
                  </div>
                )}
                {selectedProfile.birth_place && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="pin" size={13} />出生地：{selectedProfile.birth_place}
                  </div>
                )}
                {selectedProfile.contact && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="phone" size={13} />联系：{selectedProfile.contact}
                  </div>
                )}
                {selectedProfile.notes && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                    <Icon name="edit" size={13} />备注：{selectedProfile.notes}
                  </div>
                )}
              </div>

              {/* 关联排盘历史 */}
              <div style={{
                marginTop: 12, paddingTop: 10, borderTop: '1px dashed var(--border-light)',
              }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--purple-primary)', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 5 }}>
                  <Icon name="clock" size={13} />排盘历史（{records.length} 条）
                </div>
                {recordsLoading ? (
                  <div style={{ fontSize: 12, color: 'var(--text-light)', padding: '6px 0' }}>加载中...</div>
                ) : records.length === 0 ? (
                  <div style={{ fontSize: 12, color: 'var(--text-light)', padding: '6px 0' }}>
                    暂无排盘记录，点击下方「排盘」开始
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 180, overflowY: 'auto' }}>
                    {records.map((r) => {
                      const eng = engines.find((e) => e.id === r.engine_type);
                      return (
                        <div key={r.id} style={{
                          display: 'flex', alignItems: 'center', gap: 8,
                          padding: '6px 8px', borderRadius: 6,
                          background: 'rgba(107,63,160,0.04)', fontSize: 12,
                        }}>
                          <span style={{ flexShrink: 0, color: 'var(--purple-primary)', display: 'flex' }}><Icon name={eng?.icon || 'compass'} size={15} /></span>
                          <span style={{ fontWeight: 600, color: 'var(--text)', flexShrink: 0 }}>
                            {eng?.name || r.engine_type}
                          </span>
                          <span style={{
                            flex: 1, overflow: 'hidden', textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap', color: 'var(--text-muted)',
                          }}>
                            {r.question || '—'}
                          </span>
                          <span style={{ flexShrink: 0, color: 'var(--text-light)', fontSize: 11 }}>
                            {r.created_at?.substring(0, 16).replace('T', ' ') || ''}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Action buttons */}
          <div style={{ display: 'flex', margin: '16px 0', gap: 10 }}>
            <button onClick={() => setFormOpen({ mode: 'create' })} style={{
              flex: 1, padding: '10px 0', borderRadius: 10, fontSize: 13, fontWeight: 600,
              cursor: 'pointer', border: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
              background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
              color: '#fff',
            }}><Icon name="plus" size={16} color="#fff" />添加</button>
            <button onClick={() => selectedProfileId
              ? setFormOpen({ mode: 'edit', data: selectedProfile })
              : alert('请先选择要修改的档案')} style={{
              flex: 1, padding: '10px 0', borderRadius: 10, fontSize: 13, fontWeight: 600,
              cursor: 'pointer', border: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
              background: 'rgba(107,63,160,0.08)', color: 'var(--purple-primary)',
            }}><Icon name="edit" size={15} />修改</button>
            <button onClick={handleDelete} style={{
              flex: 1, padding: '10px 0', borderRadius: 10, fontSize: 13, fontWeight: 600,
              cursor: 'pointer', border: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
              background: 'rgba(201,64,64,0.1)', color: 'var(--danger)',
            }}><Icon name="trash" size={15} />删除</button>
            <button onClick={handleCast} style={{
              flex: 1, padding: '10px 0', borderRadius: 10, fontSize: 13, fontWeight: 600,
              cursor: 'pointer', border: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
              background: 'var(--gold-light)', color: 'var(--gold-dark)',
            }}><Icon name="compass" size={15} />排盘</button>
          </div>
        </>
      )}

      {/* 档案编辑浮层 */}
      {formOpen && (
        <ProfileFormPanel
          mode={formOpen.mode}
          initial={formOpen.data}
          onClose={() => setFormOpen(null)}
        />
      )}
    </div>
  );
}
