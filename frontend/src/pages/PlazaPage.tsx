/* ============================================================
   广场 Tab — 社区交流
   三级导航：
     1) 主视图：Banner + 公告 + 话题Tab + 搜索/排序 + 帖子Feed + 右侧排行榜 + 发帖FAB
     2) CreatePostModal：发帖弹窗（标题/内容/话题/标签/游客昵称）
     3) PostDetailModal：帖子详情 + 评论列表 + 评论框
   ============================================================ */
import { useEffect, useState, useMemo, type ReactNode, useRef } from 'react';
import { useAppStore } from '@/store/appStore';
import type { PlazaPost, PlazaTopic, PlazaComment, PlazaAnnouncement } from '@/api/plaza';
import type { PlazaTopic as _T1, PlazaPost as _T2 } from '@/api/plaza'; // 避免未使用告警

/* ---------- 通用 Modal 组件（与 ClassroomPage 保持一致风格） ---------- */
function Modal({
  open,
  onClose,
  children,
  width,
  maxHeight,
}: {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  width?: number;
  maxHeight?: string;
}) {
  if (!open) return null;
  const w = width ?? (typeof window !== 'undefined' ? Math.min(window.innerWidth - 40, 760) : 760);
  return (
    <div
      style={{
        position: 'fixed', inset: 0, zIndex: 1000,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: 'rgba(10, 10, 30, 0.6)', padding: 16,
      }}
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: w, maxWidth: '100%',
          background: 'var(--card-bg)',
          borderRadius: 16,
          boxShadow: '0 12px 40px rgba(0,0,0,0.3)',
          overflow: 'hidden',
          maxHeight: maxHeight ?? '90vh',
          position: 'relative', display: 'flex', flexDirection: 'column',
        }}
      >
        <button
          onClick={onClose}
          aria-label="关闭"
          style={{
            position: 'absolute', top: 10, right: 14, zIndex: 10,
            background: 'rgba(0,0,0,0.12)', border: 'none',
            borderRadius: 999, width: 30, height: 30, cursor: 'pointer',
            fontSize: 18, color: 'var(--text)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}
        >×</button>
        {children}
      </div>
    </div>
  );
}

/* ---------- 辅助：时间格式化 ---------- */
function timeAgo(iso?: string): string {
  if (!iso) return '刚刚';
  const t = new Date(iso).getTime();
  if (isNaN(t)) return '刚刚';
  const diff = Date.now() - t;
  if (diff < 60_000) return '刚刚';
  if (diff < 3600_000) return `${Math.floor(diff / 60_000)} 分钟前`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3600_000)} 小时前`;
  if (diff < 7 * 86_400_000) return `${Math.floor(diff / 86_400_000)} 天前`;
  const d = new Date(t);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

/* ---------- 发帖弹窗 ---------- */
function CreatePostModal() {
  const open = useAppStore((s) => s.plazaCreatePostOpen);
  const onClose = useAppStore((s) => s.closeCreatePost);
  const topics = useAppStore((s) => s.plazaTopics);
  const selectedTopic = useAppStore((s) => s.plazaSelectedTopic);
  const createPost = useAppStore((s) => s.createPlazaPost);
  const user = useAppStore((s) => s.user);

  const [topicCode, setTopicCode] = useState<string>(selectedTopic && selectedTopic !== 'all' ? selectedTopic : 'general');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [tagsStr, setTagsStr] = useState('');
  const [guestName, setGuestName] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [err, setErr] = useState('');

  useEffect(() => {
    if (open) {
      setTopicCode(selectedTopic && selectedTopic !== 'all' ? selectedTopic : 'general');
      setTitle('');
      setContent('');
      setTagsStr('');
      setGuestName('');
      setErr('');
      setSubmitting(false);
    }
  }, [open, selectedTopic]);

  if (!open) return null;

  const usableTopics = topics.filter((t) => t.topic_code !== 'all');

  const handleSubmit = async () => {
    setErr('');
    if (title.trim().length < 2) { setErr('标题至少 2 个字'); return; }
    if (content.trim().length < 5) { setErr('正文至少 5 个字'); return; }
    const tags = tagsStr.split(/[,，\s]+/).map((s) => s.trim()).filter(Boolean);
    setSubmitting(true);
    const ok = await createPost({
      topic_code: topicCode,
      title: title.trim(),
      content: content.trim(),
      tags: tags.length > 0 ? tags : undefined,
      author_name_override: user ? undefined : (guestName.trim() || undefined),
    });
    setSubmitting(false);
    if (!ok) setErr('发布失败，请稍后重试');
  };

  return (
    <Modal open={open} onClose={onClose} width={640}>
      {/* Header */}
      <div style={{
        padding: '22px 24px 14px',
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        color: '#fff',
      }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>✍️ 发布新帖</div>
        <div style={{ fontSize: 12, opacity: 0.9, marginTop: 4 }}>分享你的排盘案例、学习心得与讨论</div>
      </div>
      {/* Body */}
      <div style={{ padding: 20, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* 话题分类 */}
        <div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600 }}>话题分类 *</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {usableTopics.map((t) => (
              <div
                key={t.topic_code}
                onClick={() => setTopicCode(t.topic_code)}
                style={{
                  padding: '6px 12px',
                  borderRadius: 999,
                  cursor: 'pointer',
                  fontSize: 13,
                  border: topicCode === t.topic_code
                    ? '1.5px solid var(--purple-primary)'
                    : '1.5px solid var(--border)',
                  background: topicCode === t.topic_code
                    ? 'linear-gradient(135deg, rgba(167,139,250,0.15), rgba(124,58,237,0.15))'
                    : 'transparent',
                  color: topicCode === t.topic_code ? 'var(--purple-primary)' : 'var(--text)',
                  fontWeight: 600,
                  transition: 'all 0.15s',
                }}
              >
                {t.topic_icon} {t.topic_name}
              </div>
            ))}
          </div>
        </div>
        {/* 标题 */}
        <div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600 }}>标题 *</div>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={128}
            placeholder="一句话概括你想分享的内容（2-128字）"
            style={{
              width: '100%', padding: '10px 14px',
              borderRadius: 10, border: '1.5px solid var(--border)',
              background: 'var(--input-bg, #fff)',
              color: 'var(--text)', fontSize: 14,
              outline: 'none',
              boxSizing: 'border-box',
            }}
          />
        </div>
        {/* 正文 */}
        <div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600 }}>正文 *</div>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="详细描述你的排盘过程、解读思路、或者问题思考……"
            rows={8}
            style={{
              width: '100%', padding: '10px 14px',
              borderRadius: 10, border: '1.5px solid var(--border)',
              background: 'var(--input-bg, #fff)',
              color: 'var(--text)', fontSize: 14,
              outline: 'none', resize: 'vertical',
              fontFamily: 'inherit', lineHeight: 1.6,
              boxSizing: 'border-box',
            }}
          />
        </div>
        {/* 标签 */}
        <div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600 }}>标签（逗号/空格分隔，选填）</div>
          <input
            value={tagsStr}
            onChange={(e) => setTagsStr(e.target.value)}
            placeholder="例：乾卦, 案例, 求财"
            style={{
              width: '100%', padding: '10px 14px',
              borderRadius: 10, border: '1.5px solid var(--border)',
              background: 'var(--input-bg, #fff)',
              color: 'var(--text)', fontSize: 14, outline: 'none', boxSizing: 'border-box',
            }}
          />
        </div>
        {/* 游客昵称 */}
        {!user && (
          <div>
            <div style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600 }}>
              🧑‍💻 游客昵称（未登录发帖显示，可自定义）
            </div>
            <input
              value={guestName}
              onChange={(e) => setGuestName(e.target.value)}
              placeholder="留空则显示「游客」"
              maxLength={32}
              style={{
                width: '100%', padding: '10px 14px',
                borderRadius: 10, border: '1.5px solid var(--border)',
                background: 'var(--input-bg, #fff)',
                color: 'var(--text)', fontSize: 14, outline: 'none', boxSizing: 'border-box',
              }}
            />
          </div>
        )}
        {/* Error */}
        {err && (
          <div style={{
            padding: '8px 12px', borderRadius: 8,
            background: 'rgba(239, 68, 68, 0.1)',
            color: '#ef4444', fontSize: 13, fontWeight: 600,
          }}>⚠️ {err}</div>
        )}
      </div>
      {/* Footer */}
      <div style={{
        padding: '12px 20px',
        borderTop: '1px solid var(--border)',
        display: 'flex', justifyContent: 'flex-end', gap: 10,
        background: 'var(--bg-secondary, rgba(0,0,0,0.02))',
      }}>
        <button
          onClick={onClose}
          style={{
            padding: '8px 18px', borderRadius: 10, cursor: 'pointer',
            background: 'transparent', border: '1.5px solid var(--border)',
            color: 'var(--text)', fontSize: 14, fontWeight: 600,
          }}
        >取消</button>
        <button
          onClick={handleSubmit}
          disabled={submitting}
          style={{
            padding: '8px 20px', borderRadius: 10, cursor: submitting ? 'not-allowed' : 'pointer',
            background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            border: 'none', color: '#fff', fontSize: 14, fontWeight: 700,
            opacity: submitting ? 0.6 : 1,
            boxShadow: '0 4px 12px rgba(124,58,237,0.3)',
          }}
        >
          {submitting ? '发布中…' : '🚀 发布帖子'}
        </button>
      </div>
    </Modal>
  );
}

/* ---------- 帖子详情弹窗 ---------- */
function PostDetailModal() {
  const post = useAppStore((s) => s.plazaPostDetail);
  const comments = useAppStore((s) => s.plazaPostDetailComments);
  const commentsLoading = useAppStore((s) => s.plazaPostDetailCommentsLoading);
  const closePostDetail = useAppStore((s) => s.closePostDetail);
  const createComment = useAppStore((s) => s.createPlazaComment);
  const toggleLike = useAppStore((s) => s.togglePlazaLike);
  const toggleFavorite = useAppStore((s) => s.togglePlazaFavorite);
  const deletePost = useAppStore((s) => s.deletePlazaPost);
  const user = useAppStore((s) => s.user);
  const topics = useAppStore((s) => s.plazaTopics);

  const [commentText, setCommentText] = useState('');
  const [guestName, setGuestName] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [replyTo, setReplyTo] = useState<{ id: number; name: string } | null>(null);

  useEffect(() => {
    if (post) {
      setCommentText(''); setGuestName(''); setReplyTo(null);
    }
  }, [post?.id]);

  // ========== 所有 Hooks 必须在条件 return 之前 ==========
  const topicMap = useMemo(() => {
    const m: Record<string, PlazaTopic> = {};
    topics.forEach((t) => { m[t.topic_code] = t; });
    return m;
  }, [topics]);

  // 将 comments 构建成树：顶层评论 + 其下的 children
  const childMap = useMemo(() => {
    const m: Record<number, PlazaComment[]> = {};
    comments.forEach((c) => {
      if (c.parent_id) {
        (m[c.parent_id] ||= []).push(c);
      }
    });
    return m;
  }, [comments]);

  // 所有 hooks 到此结束 — 条件 return 放在最后
  if (!post) return null;

  const topic = topicMap[post.topic_code];
  const isMyPost = user && user.id === post.user_id;

  const handleCommentSubmit = async () => {
    const text = commentText.trim();
    if (!text) return;
    setSubmitting(true);
    const ok = await createComment(post.id, {
      content: text,
      parent_id: replyTo?.id ? replyTo.id : undefined,
      reply_to_user_id: replyTo?.id ? undefined : undefined,
      reply_to_user_name: replyTo?.name || undefined,
      author_name_override: user ? undefined : (guestName.trim() || undefined),
    });
    setSubmitting(false);
    if (ok) {
      setCommentText('');
      setReplyTo(null);
    }
  };

  const topLevel = comments.filter((c) => !c.parent_id);

  const AvatarStyle = (bgSeed: string, size = 36): React.CSSProperties => {
    const colors = [
      'linear-gradient(135deg,#A78BFA,#7C3AED)',
      'linear-gradient(135deg,#F59E0B,#D97706)',
      'linear-gradient(135deg,#10B981,#059669)',
      'linear-gradient(135deg,#EF4444,#DC2626)',
      'linear-gradient(135deg,#3B82F6,#2563EB)',
      'linear-gradient(135deg,#EC4899,#DB2777)',
    ];
    const idx = Math.abs(Array.from(bgSeed).reduce((a, c) => a + c.charCodeAt(0), 0)) % colors.length;
    return {
      width: size, height: size, borderRadius: '50%',
      background: colors[idx], color: '#fff',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontWeight: 700, fontSize: size * 0.4, flexShrink: 0,
    };
  };

  return (
    <Modal open={!!post} onClose={closePostDetail} width={760} maxHeight="92vh">
      {/* Header: Banner */}
      <div style={{
        padding: '22px 24px 18px',
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        color: '#fff',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          {topic && (
            <span style={{
              padding: '3px 10px', borderRadius: 999,
              background: 'rgba(255,255,255,0.2)',
              fontSize: 12, fontWeight: 600,
            }}>{topic.topic_icon} {topic.topic_name}</span>
          )}
          {post.is_essence && (
            <span style={{ padding: '3px 10px', borderRadius: 999, background: '#F59E0B', fontSize: 12, fontWeight: 700 }}>⭐ 精华</span>
          )}
          {post.is_pinned && (
            <span style={{ padding: '3px 10px', borderRadius: 999, background: '#EF4444', fontSize: 12, fontWeight: 700 }}>📌 置顶</span>
          )}
          {post.tags.map((tag, i) => (
            <span key={i} style={{
              padding: '3px 10px', borderRadius: 999,
              background: 'rgba(255,255,255,0.12)', fontSize: 12,
            }}>#{tag}</span>
          ))}
        </div>
        <div style={{ fontSize: 22, fontWeight: 800, lineHeight: 1.35, marginBottom: 12 }}>{post.title}</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={AvatarStyle(post.author_name, 38)}>{post.author_avatar || post.author_name.slice(0, 1).toUpperCase()}</div>
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 700, fontSize: 15 }}>{post.author_name}</div>
            <div style={{ fontSize: 12, opacity: 0.85 }}>{timeAgo(post.created_at)} · {post.view_count} 浏览</div>
          </div>
          {isMyPost && (
            <button
              onClick={() => {
                if (confirm('确定删除这个帖子吗？')) deletePost(post.id);
              }}
              style={{
                padding: '6px 12px', borderRadius: 8, cursor: 'pointer',
                background: 'rgba(239,68,68,0.2)', border: '1px solid rgba(239,68,68,0.4)',
                color: '#fff', fontSize: 12, fontWeight: 600,
              }}
            >删除</button>
          )}
        </div>
      </div>

      {/* Body: 正文 + 统计 + 评论 */}
      <div style={{ padding: 20, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 18 }}>
        {/* 正文 */}
        <div style={{
          fontSize: 15, lineHeight: 1.8, color: 'var(--text)',
          whiteSpace: 'pre-wrap', wordBreak: 'break-word',
        }}>
          {post.content}
        </div>

        {/* 操作栏 */}
        <div style={{
          display: 'flex', gap: 6, padding: '12px 0',
          borderTop: '1px solid var(--border)', borderBottom: '1px solid var(--border)',
        }}>
          <button
            onClick={() => toggleLike('post', post.id)}
            style={{
              flex: 1, padding: '10px 12px', borderRadius: 10, cursor: 'pointer',
              background: post.is_liked ? 'rgba(239,68,68,0.1)' : 'transparent',
              border: 'none',
              color: post.is_liked ? '#EF4444' : 'var(--text-muted)',
              fontWeight: 700, fontSize: 14,
              display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
              transition: 'background 0.15s',
            }}
          >
            {post.is_liked ? '❤️' : '🤍'} {post.like_count} 点赞
          </button>
          <button
            onClick={() => toggleFavorite(post.id)}
            style={{
              flex: 1, padding: '10px 12px', borderRadius: 10, cursor: 'pointer',
              background: post.is_favorited ? 'rgba(245,158,11,0.1)' : 'transparent',
              border: 'none',
              color: post.is_favorited ? '#F59E0B' : 'var(--text-muted)',
              fontWeight: 700, fontSize: 14,
              display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
            }}
          >
            {post.is_favorited ? '⭐' : '☆'} {post.favorite_count} 收藏
          </button>
          <div style={{
            flex: 1, padding: '10px 12px', borderRadius: 10,
            color: 'var(--text-muted)', fontWeight: 700, fontSize: 14,
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
          }}>💬 {post.comment_count} 评论</div>
        </div>

        {/* 评论区 */}
        <div>
          <div style={{ fontSize: 16, fontWeight: 800, marginBottom: 12, color: 'var(--text)' }}>
            💬 评论（{post.comment_count}）
          </div>

          {/* 评论框 */}
          <div style={{
            border: '1.5px solid var(--border)', borderRadius: 12,
            padding: 12, marginBottom: 18, background: 'var(--bg-secondary, rgba(0,0,0,0.02))',
          }}>
            {replyTo && (
              <div style={{
                fontSize: 12, color: 'var(--purple-primary)', marginBottom: 8,
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              }}>
                <span>↩️ 回复 @{replyTo.name}</span>
                <span
                  style={{ cursor: 'pointer', color: 'var(--text-muted)' }}
                  onClick={() => setReplyTo(null)}
                >取消</span>
              </div>
            )}
            <textarea
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder={user ? '写下你的观点、讨论、补充……' : '（游客模式）请输入评论内容……'}
              rows={3}
              style={{
                width: '100%', boxSizing: 'border-box',
                padding: '10px 12px', borderRadius: 10,
                border: '1.5px solid var(--border)',
                background: 'var(--input-bg, #fff)',
                color: 'var(--text)', fontSize: 14,
                outline: 'none', resize: 'vertical',
                fontFamily: 'inherit', lineHeight: 1.6,
              }}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 10 }}>
              {!user && (
                <input
                  value={guestName}
                  onChange={(e) => setGuestName(e.target.value)}
                  placeholder="昵称（留空显示「游客」）"
                  maxLength={32}
                  style={{
                    padding: '7px 12px', borderRadius: 8,
                    border: '1.5px solid var(--border)',
                    background: 'var(--input-bg, #fff)',
                    color: 'var(--text)', fontSize: 13,
                    outline: 'none', width: 180,
                  }}
                />
              )}
              <div style={{ flex: 1 }} />
              <button
                onClick={handleCommentSubmit}
                disabled={submitting || !commentText.trim()}
                style={{
                  padding: '8px 18px', borderRadius: 10,
                  cursor: (submitting || !commentText.trim()) ? 'not-allowed' : 'pointer',
                  background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
                  border: 'none', color: '#fff', fontSize: 14, fontWeight: 700,
                  opacity: (submitting || !commentText.trim()) ? 0.55 : 1,
                  boxShadow: '0 4px 12px rgba(124,58,237,0.25)',
                }}
              >
                {submitting ? '发送中…' : '发表评论'}
              </button>
            </div>
          </div>

          {/* 评论列表 */}
          {commentsLoading ? (
            <div style={{ textAlign: 'center', padding: 20, color: 'var(--text-muted)' }}>加载评论中…</div>
          ) : topLevel.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)', fontSize: 14 }}>
              🌱 还没有评论，来抢沙发吧！
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {topLevel.map((c) => (
                <div key={c.id} style={{ display: 'flex', gap: 12 }}>
                  <div style={AvatarStyle(c.author_name, 36)}>{c.author_avatar || c.author_name.slice(0, 1).toUpperCase()}</div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                      <span style={{ fontWeight: 700, fontSize: 14, color: 'var(--text)' }}>{c.author_name}</span>
                      <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{timeAgo(c.created_at)}</span>
                    </div>
                    <div style={{ fontSize: 14, lineHeight: 1.7, color: 'var(--text)', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                      {c.content}
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginTop: 6, fontSize: 13 }}>
                      <span
                        onClick={() => toggleLike('comment', c.id)}
                        style={{ color: 'var(--text-muted)', cursor: 'pointer', userSelect: 'none' }}
                      >🤍 {c.like_count}</span>
                      <span
                        onClick={() => setReplyTo({ id: c.id, name: c.author_name })}
                        style={{ color: 'var(--text-muted)', cursor: 'pointer', userSelect: 'none' }}
                      >💬 回复</span>
                    </div>
                    {/* 子评论 */}
                    {childMap[c.id] && childMap[c.id].length > 0 && (
                      <div style={{
                        marginTop: 10, padding: '10px 14px',
                        borderRadius: 10, background: 'var(--bg-secondary, rgba(0,0,0,0.03))',
                        display: 'flex', flexDirection: 'column', gap: 10,
                      }}>
                        {childMap[c.id].map((ch) => (
                          <div key={ch.id} style={{ display: 'flex', gap: 10 }}>
                            <div style={AvatarStyle(ch.author_name, 28)}>{ch.author_avatar || ch.author_name.slice(0, 1).toUpperCase()}</div>
                            <div style={{ flex: 1, minWidth: 0 }}>
                              <div style={{ fontSize: 13, marginBottom: 2 }}>
                                <span style={{ fontWeight: 700, color: 'var(--text)' }}>{ch.author_name}</span>
                                {ch.reply_to_user_name && (
                                  <span style={{ color: 'var(--text-muted)' }}> 回复 @{ch.reply_to_user_name}</span>
                                )}
                                <span style={{ color: 'var(--text-muted)', marginLeft: 8, fontSize: 12 }}>{timeAgo(ch.created_at)}</span>
                              </div>
                              <div style={{ fontSize: 13, lineHeight: 1.6, color: 'var(--text)', whiteSpace: 'pre-wrap' }}>{ch.content}</div>
                              <span
                                onClick={() => setReplyTo({ id: c.id, name: ch.author_name })}
                                style={{ display: 'inline-block', marginTop: 4, fontSize: 12, color: 'var(--text-muted)', cursor: 'pointer' }}
                              >💬 回复</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}

/* ---------- 单个帖子卡片（Feed 流中） ---------- */
function PostCard({ post }: { post: PlazaPost }) {
  const openPost = useAppStore((s) => s.openPostDetail);
  const toggleLike = useAppStore((s) => s.togglePlazaLike);
  const toggleFavorite = useAppStore((s) => s.togglePlazaFavorite);
  const topics = useAppStore((s) => s.plazaTopics);
  const [loading, setLoading] = useState(false);

  const topic = topics.find((t) => t.topic_code === post.topic_code);

  const AvatarStyle: React.CSSProperties = (() => {
    const colors = [
      'linear-gradient(135deg,#A78BFA,#7C3AED)',
      'linear-gradient(135deg,#F59E0B,#D97706)',
      'linear-gradient(135deg,#10B981,#059669)',
      'linear-gradient(135deg,#3B82F6,#2563EB)',
      'linear-gradient(135deg,#EC4899,#DB2777)',
    ];
    const idx = Math.abs(Array.from(post.author_name).reduce((a, c) => a + c.charCodeAt(0), 0)) % colors.length;
    return {
      width: 40, height: 40, borderRadius: '50%',
      background: colors[idx], color: '#fff',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontWeight: 700, fontSize: 15, flexShrink: 0,
    };
  })();

  const handleOpen = async () => {
    if (loading) return;
    setLoading(true);
    try { await openPost(post.id); } finally { setLoading(false); }
  };

  const summary = post.content.length > 120 ? post.content.slice(0, 120) + '……' : post.content;

  return (
    <div style={{
      background: 'var(--card-bg)',
      borderRadius: 14,
      padding: 16,
      boxShadow: 'var(--shadow)',
      display: 'flex', flexDirection: 'column', gap: 12,
      cursor: loading ? 'progress' : 'pointer',
      transition: 'transform 0.15s, box-shadow 0.15s',
      border: '1px solid var(--border)',
    }}
    onClick={handleOpen}
    >
      {/* 头部：作者 + 信息 */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <div style={AvatarStyle}>{post.author_avatar || post.author_name.slice(0, 1).toUpperCase()}</div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span style={{ fontWeight: 700, color: 'var(--text)', fontSize: 14 }}>{post.author_name}</span>
            {topic && (
              <span style={{
                padding: '2px 8px', borderRadius: 999,
                background: 'rgba(167,139,250,0.12)',
                color: 'var(--purple-primary)', fontSize: 11, fontWeight: 700,
              }}>
                {topic.topic_icon} {topic.topic_name}
              </span>
            )}
            {post.is_pinned && <span style={{ fontSize: 12 }}>📌</span>}
            {post.is_essence && <span style={{ fontSize: 12 }}>⭐</span>}
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
            {timeAgo(post.created_at)} · {post.view_count} 浏览
          </div>
        </div>
      </div>

      {/* 标题 + 摘要 */}
      <div>
        <div style={{
          fontSize: 16, fontWeight: 800, lineHeight: 1.4,
          color: 'var(--text)', marginBottom: 6,
        }}>
          {post.title}
        </div>
        <div style={{
          fontSize: 13.5, lineHeight: 1.7,
          color: 'var(--text-secondary, #4b5563)',
          whiteSpace: 'pre-wrap', wordBreak: 'break-word',
        }}>
          {summary}
        </div>
        {post.tags.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>
            {post.tags.map((t, i) => (
              <span key={i} style={{
                padding: '2px 8px', borderRadius: 6,
                background: 'var(--bg-secondary, rgba(0,0,0,0.04))',
                color: 'var(--text-muted)', fontSize: 12,
              }}>#{t}</span>
            ))}
          </div>
        )}
      </div>

      {/* 操作栏（阻止冒泡，避免触发卡片点击） */}
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          display: 'flex', gap: 6, paddingTop: 10,
          borderTop: '1px solid var(--border)',
        }}
      >
        <button
          onClick={() => toggleLike('post', post.id)}
          style={{
            flex: 1, padding: '7px 0', borderRadius: 8,
            cursor: 'pointer', border: 'none', background: 'transparent',
            color: post.is_liked ? '#EF4444' : 'var(--text-muted)',
            fontWeight: 600, fontSize: 13,
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4,
          }}
        >
          {post.is_liked ? '❤️' : '🤍'} <span>{post.like_count}</span>
        </button>
        <div style={{
          flex: 1, padding: '7px 0', borderRadius: 8,
          color: 'var(--text-muted)', fontWeight: 600, fontSize: 13,
          display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4,
        }}>💬 {post.comment_count}</div>
        <button
          onClick={() => toggleFavorite(post.id)}
          style={{
            flex: 1, padding: '7px 0', borderRadius: 8,
            cursor: 'pointer', border: 'none', background: 'transparent',
            color: post.is_favorited ? '#F59E0B' : 'var(--text-muted)',
            fontWeight: 600, fontSize: 13,
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4,
          }}
        >
          {post.is_favorited ? '⭐' : '☆'} {post.favorite_count}
        </button>
      </div>
    </div>
  );
}

/* ---------- 广场主页 ---------- */
export default function PlazaPage() {
  const {
    plazaAnnouncements, plazaAnnouncementsLoading,
    plazaTopics, plazaTopicsLoading,
    plazaPosts, plazaPostsLoading, plazaPostsTotal,
    plazaSelectedTopic, plazaSortBy, plazaKeyword,
    plazaHotPosts, plazaActiveUsers, plazaRankingLoading,
  } = useAppStore();
  const loadTopics = useAppStore((s) => s.loadPlazaTopics);
  const loadAnnouncements = useAppStore((s) => s.loadPlazaAnnouncements);
  const loadPosts = useAppStore((s) => s.loadPlazaPosts);
  const setTopic = useAppStore((s) => s.setPlazaSelectedTopic);
  const setSortBy = useAppStore((s) => s.setPlazaSortBy);
  const setKeyword = useAppStore((s) => s.setPlazaKeyword);
  const setPostsPage = useAppStore((s) => s.setPlazaPostsPage);
  const loadRanking = useAppStore((s) => s.loadPlazaRanking);
  const openCreatePost = useAppStore((s) => s.openCreatePost);

  const [searchInput, setSearchInput] = useState('');
  const [annIdx, setAnnIdx] = useState(0);
  const searchTimer = useRef<number | null>(null);

  /* 首屏加载 */
  useEffect(() => {
    loadTopics();
    loadAnnouncements();
    loadPosts();
    loadRanking();
  }, []);

  /* 公告轮播 */
  useEffect(() => {
    if (!plazaAnnouncements.length) return;
    const t = window.setInterval(() => {
      setAnnIdx((i) => (i + 1) % plazaAnnouncements.length);
    }, 5000);
    return () => clearInterval(t);
  }, [plazaAnnouncements.length]);

  /* 搜索防抖 */
  const handleSearchInput = (val: string) => {
    setSearchInput(val);
    setKeyword(val);
    if (searchTimer.current) window.clearTimeout(searchTimer.current);
    searchTimer.current = window.setTimeout(() => {
      setPostsPage(1);
      loadPosts();
    }, 400);
  };

  const handleLoadMore = () => {
    const nextPage = (useAppStore.getState().plazaPostsPage || 1) + 1;
    setPostsPage(nextPage);
    loadPosts();
  };

  const hasMore = plazaPosts.length < plazaPostsTotal;

  const currentAnn: PlazaAnnouncement | undefined = plazaAnnouncements[annIdx];

  return (
    <div style={{ position: 'relative' }}>
      {/* ================= Banner + 公告 ================= */}
      <div style={{
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        color: '#fff', padding: '24px 20px 18px',
        marginBottom: 14, borderRadius: '0 0 18px 18px',
        position: 'relative', overflow: 'hidden',
      }}>
        <h2 style={{ fontSize: 22, fontWeight: 800, margin: 0 }}>🌐 社区广场</h2>
        <p style={{ fontSize: 13, marginTop: 6, opacity: 0.9, marginBottom: 14 }}>
          排盘分享 · 案例讨论 · 心得交流 · 易学成长
        </p>

        {/* 公告轮播 */}
        {currentAnn && !plazaAnnouncementsLoading && (
          <div style={{
            background: 'rgba(255,255,255,0.15)',
            borderRadius: 10, padding: '8px 14px',
            display: 'flex', alignItems: 'center', gap: 10,
            backdropFilter: 'blur(6px)',
          }}>
            <span style={{
              padding: '2px 8px', borderRadius: 999,
              background: currentAnn.announce_type === 'activity' ? '#F59E0B'
                : currentAnn.announce_type === 'update' ? '#10B981' : '#EF4444',
              fontSize: 11, fontWeight: 700, flexShrink: 0,
            }}>
              {currentAnn.announce_type === 'activity' ? '活动'
                : currentAnn.announce_type === 'update' ? '更新' : '公告'}
            </span>
            <span style={{ fontSize: 13, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {currentAnn.title}
            </span>
            <span style={{ fontSize: 12, opacity: 0.8 }}>{annIdx + 1}/{plazaAnnouncements.length}</span>
          </div>
        )}
      </div>

      {/* ================= 工具栏：搜索 + 排序 ================= */}
      <div style={{
        marginBottom: 12, padding: '0 16px',
        display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap',
      }}>
        <div style={{
          position: 'relative', flex: '1 1 220px', minWidth: 220,
        }}>
          <input
            value={searchInput}
            onChange={(e) => handleSearchInput(e.target.value)}
            placeholder="🔍 搜索帖子（标题/正文/标签）"
            style={{
              width: '100%', boxSizing: 'border-box',
              padding: '10px 14px 10px 38px',
              borderRadius: 12, border: '1.5px solid var(--border)',
              background: 'var(--card-bg)', color: 'var(--text)',
              fontSize: 14, outline: 'none',
              boxShadow: 'var(--shadow-sm, 0 1px 4px rgba(0,0,0,0.06))',
            }}
          />
          <span style={{
            position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
            color: 'var(--text-muted)', fontSize: 14, pointerEvents: 'none',
          }}>🔍</span>
        </div>
        {/* 排序下拉（用分段按钮模拟） */}
        <div style={{
          display: 'flex', borderRadius: 12, overflow: 'hidden',
          border: '1.5px solid var(--border)',
          background: 'var(--card-bg)',
        }}>
          {([
            { k: 'latest', label: '🆕 最新' },
            { k: 'hot', label: '🔥 热门' },
            { k: 'essence', label: '⭐ 精华' },
          ] as const).map((o) => (
            <div
              key={o.k}
              onClick={() => setSortBy(o.k)}
              style={{
                padding: '8px 14px', fontSize: 13, cursor: 'pointer',
                fontWeight: 700,
                background: plazaSortBy === o.k
                  ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
                  : 'transparent',
                color: plazaSortBy === o.k ? '#fff' : 'var(--text-muted)',
                transition: 'all 0.15s',
              }}
            >
              {o.label}
            </div>
          ))}
        </div>
      </div>

      {/* ================= 话题 Tab 横向滚动 ================= */}
      <div style={{
        padding: '0 16px 6px', marginBottom: 8,
        overflowX: 'auto',
        scrollbarWidth: 'none',
        msOverflowStyle: 'none',
      }}>
        <div style={{ display: 'flex', gap: 8, paddingBottom: 4, minWidth: 'max-content' }}>
          {plazaTopicsLoading ? (
            <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>加载话题中…</div>
          ) : plazaTopics.length === 0 ? (
            <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>暂无话题分类</div>
          ) : plazaTopics.map((t) => {
            const active = plazaSelectedTopic === t.topic_code;
            return (
              <div
                key={t.topic_code}
                onClick={() => setTopic(t.topic_code)}
                style={{
                  padding: '7px 14px',
                  borderRadius: 999, cursor: 'pointer',
                  fontSize: 13, fontWeight: 700,
                  background: active
                    ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
                    : 'var(--card-bg)',
                  color: active ? '#fff' : 'var(--text)',
                  border: active ? '1.5px solid transparent' : '1.5px solid var(--border)',
                  boxShadow: active ? '0 4px 12px rgba(124,58,237,0.3)' : 'none',
                  whiteSpace: 'nowrap',
                  transition: 'all 0.15s',
                }}
              >
                {t.topic_icon} {t.topic_name}
              </div>
            );
          })}
        </div>
      </div>

      {/* ================= 主内容：左 Feed + 右排行榜（响应式） ================= */}
      <div
        className="plaza-layout-grid"
        style={{
          display: 'grid', gap: 16, padding: '0 16px 20px',
          gridTemplateColumns: 'minmax(0, 1fr)',
        }}
      >
        {/* 移动/小屏：先显示排行榜（简化版 chip 流）再 Feed */}
        {plazaRankingLoading ? null : (
          <MobileRankingBar hotPosts={plazaHotPosts} activeUsers={plazaActiveUsers} />
        )}

        {/* Feed 列 */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, minWidth: 0 }}>
          {plazaPostsLoading && plazaPosts.length === 0 ? (
            <FeedSkeleton />
          ) : plazaPosts.length === 0 ? (
            <EmptyFeed onPost={openCreatePost} />
          ) : (
            <>
              {plazaPosts.map((p) => <PostCard key={p.id} post={p} />)}
              {/* 加载更多 */}
              <div style={{ display: 'flex', justifyContent: 'center', padding: '12px 0' }}>
                {plazaPostsLoading ? (
                  <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>加载中…</div>
                ) : hasMore ? (
                  <button
                    onClick={handleLoadMore}
                    style={{
                      padding: '10px 24px', borderRadius: 999,
                      border: '1.5px solid var(--purple-primary)',
                      background: 'transparent', color: 'var(--purple-primary)',
                      cursor: 'pointer', fontWeight: 700, fontSize: 14,
                    }}
                  >加载更多</button>
                ) : (
                  <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>— 已加载全部 —</div>
                )}
              </div>
            </>
          )}
        </div>

        {/* 右侧排行榜：仅 ≥ 1000px 显示 */}
        <DesktopRankingBar hotPosts={plazaHotPosts} activeUsers={plazaActiveUsers} />
      </div>

      {/* ================= 右下角发帖 FAB ================= */}
      <div
        onClick={openCreatePost}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') openCreatePost(); }}
        style={{
          position: 'fixed', right: 24, bottom: 90,
          width: 60, height: 60, borderRadius: '50%',
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          color: '#fff', fontSize: 28,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          cursor: 'pointer', zIndex: 500,
          boxShadow: '0 8px 24px rgba(124,58,237,0.45), inset 0 0 10px rgba(255,255,255,0.1)',
          transition: 'transform 0.15s, box-shadow 0.15s',
          userSelect: 'none',
        }}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLDivElement).style.transform = 'scale(1.08)';
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLDivElement).style.transform = 'scale(1)';
        }}
        title="发布新帖"
      >
        ✍️
      </div>

      {/* ================= 弹窗 ================= */}
      <CreatePostModal />
      <PostDetailModal />

      {/* 样式：隐藏横向滚动条（Webkit） */}
      <style>{`
        @media (min-width: 1000px) {
          .plaza-layout-grid {
            grid-template-columns: minmax(0, 1fr) 300px !important;
          }
        }
      `}</style>
    </div>
  );
}

/* ---------- 小屏：简化排行榜 chip 区 ---------- */
function MobileRankingBar({
  hotPosts, activeUsers,
}: { hotPosts: PlazaPost[]; activeUsers: ReturnType<typeof useAppStore.getState>['plazaActiveUsers'] }) {
  if (hotPosts.length === 0 && activeUsers.length === 0) return null;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {hotPosts.length > 0 && (
        <div style={{
          background: 'var(--card-bg)', borderRadius: 14, padding: 12,
          boxShadow: 'var(--shadow)', border: '1px solid var(--border)',
        }}>
          <div style={{ fontWeight: 800, marginBottom: 8, fontSize: 14, color: 'var(--text)' }}>🔥 热门帖子</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {hotPosts.slice(0, 3).map((p, i) => (
              <div key={p.id} style={{
                display: 'flex', gap: 8, alignItems: 'center',
                fontSize: 13, color: 'var(--text)',
              }}>
                <span style={{
                  width: 20, height: 20, borderRadius: 6,
                  background: i === 0 ? '#EF4444' : i === 1 ? '#F59E0B' : '#10B981',
                  color: '#fff', fontSize: 11, fontWeight: 800,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  flexShrink: 0,
                }}>{i + 1}</span>
                <span style={{
                  flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                }}>{p.title}</span>
                <span style={{ color: 'var(--text-muted)', fontSize: 12, flexShrink: 0 }}>
                  ❤️{p.like_count + p.comment_count}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/* ---------- 大屏：右侧排行榜栏 ---------- */
function DesktopRankingBar({
  hotPosts, activeUsers,
}: { hotPosts: PlazaPost[]; activeUsers: ReturnType<typeof useAppStore.getState>['plazaActiveUsers'] }) {
  const openPost = useAppStore((s) => s.openPostDetail);
  if (hotPosts.length === 0 && activeUsers.length === 0) return null;
  return (
    <div
      className="plaza-side-ranking"
      style={{
        display: 'none',
        flexDirection: 'column', gap: 16,
        position: 'sticky', top: 20, alignSelf: 'start',
      }}
    >
      {/* 热门帖子 */}
      <div style={{
        background: 'var(--card-bg)', borderRadius: 14,
        padding: 16, boxShadow: 'var(--shadow)',
        border: '1px solid var(--border)',
      }}>
        <div style={{ fontSize: 16, fontWeight: 800, marginBottom: 12, color: 'var(--text)' }}>🔥 热门帖子榜</div>
        {hotPosts.length === 0 ? (
          <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>暂无数据</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {hotPosts.map((p, i) => (
              <div
                key={p.id}
                onClick={() => openPost(p.id)}
                style={{
                  display: 'flex', gap: 10, alignItems: 'flex-start',
                  cursor: 'pointer', padding: '4px 2px', borderRadius: 6,
                  transition: 'background 0.15s',
                }}
                onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--bg-secondary, rgba(0,0,0,0.04))')}
                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
              >
                <span style={{
                  width: 22, height: 22, borderRadius: 6, flexShrink: 0,
                  background: i === 0 ? '#EF4444' : i === 1 ? '#F59E0B' : i === 2 ? '#10B981' : 'var(--bg-secondary, rgba(0,0,0,0.06))',
                  color: i < 3 ? '#fff' : 'var(--text-muted)',
                  fontSize: 12, fontWeight: 800,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                }}>{i + 1}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{
                    fontSize: 13, lineHeight: 1.45, color: 'var(--text)', fontWeight: 600,
                    display: '-webkit-box', WebkitBoxOrient: 'vertical',
                    WebkitLineClamp: 2, overflow: 'hidden',
                  }}>{p.title}</div>
                  <div style={{ marginTop: 3, fontSize: 11, color: 'var(--text-muted)' }}>
                    ❤️{p.like_count} 💬{p.comment_count} ⭐{p.favorite_count}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 活跃用户 */}
      <div style={{
        background: 'var(--card-bg)', borderRadius: 14,
        padding: 16, boxShadow: 'var(--shadow)',
        border: '1px solid var(--border)',
      }}>
        <div style={{ fontSize: 16, fontWeight: 800, marginBottom: 12, color: 'var(--text)' }}>🏆 活跃易友榜</div>
        {activeUsers.length === 0 ? (
          <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>暂无数据</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {activeUsers.map((u, i) => {
              const colors = ['#A78BFA', '#F59E0B', '#10B981', '#3B82F6', '#EC4899'];
              const bg = colors[i % colors.length];
              return (
                <div key={u.user_id + '-' + i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span style={{
                    width: 20, textAlign: 'center', fontSize: 12, fontWeight: 800,
                    color: i < 3 ? (i === 0 ? '#EF4444' : i === 1 ? '#F59E0B' : '#10B981') : 'var(--text-muted)',
                  }}>{i + 1}</span>
                  <div style={{
                    width: 32, height: 32, borderRadius: '50%',
                    background: `linear-gradient(135deg, ${bg}, ${bg}cc)`,
                    color: '#fff', fontSize: 13, fontWeight: 700,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    flexShrink: 0,
                  }}>{u.avatar}</div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {u.username}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                      📝{u.post_count} · 💬{u.comment_count} · 🏅{u.score}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

/* ---------- Feed 加载骨架屏 ---------- */
function FeedSkeleton() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {[0, 1, 2].map((i) => (
        <div key={i} style={{
          background: 'var(--card-bg)', borderRadius: 14, padding: 16,
          border: '1px solid var(--border)', opacity: 0.7,
        }}>
          <div style={{ height: 40, width: 180, background: 'var(--border)', borderRadius: 8, marginBottom: 12, opacity: 0.5 }} />
          <div style={{ height: 18, background: 'var(--border)', borderRadius: 6, marginBottom: 8, opacity: 0.4 }} />
          <div style={{ height: 14, width: '85%', background: 'var(--border)', borderRadius: 4, marginBottom: 6, opacity: 0.3 }} />
          <div style={{ height: 14, width: '60%', background: 'var(--border)', borderRadius: 4, opacity: 0.3 }} />
        </div>
      ))}
    </div>
  );
}

/* ---------- 空态 ---------- */
function EmptyFeed({ onPost }: { onPost: () => void }) {
  return (
    <div style={{
      background: 'var(--card-bg)', borderRadius: 14,
      padding: 48, textAlign: 'center',
      border: '1px solid var(--border)',
      boxShadow: 'var(--shadow)',
    }}>
      <div style={{ fontSize: 56, marginBottom: 12 }}>🌱</div>
      <div style={{ fontSize: 18, fontWeight: 800, color: 'var(--text)', marginBottom: 6 }}>广场还很安静</div>
      <div style={{ fontSize: 14, color: 'var(--text-muted)', lineHeight: 1.7, marginBottom: 18 }}>
        快来发布第一条帖子吧～<br />
        分享你的排盘案例、学习心得、提问讨论都可以！
      </div>
      <button
        onClick={onPost}
        style={{
          padding: '10px 24px', borderRadius: 999,
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          border: 'none', color: '#fff', fontSize: 14, fontWeight: 700,
          cursor: 'pointer',
          boxShadow: '0 6px 16px rgba(124,58,237,0.35)',
        }}
      >✍️ 立即发帖</button>
    </div>
  );
}
