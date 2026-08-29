/* ============================================================
   电子书库 — 独立页面（调公开接口 GET /api/v1/courses）
   展示 media_courses 中 course_type=ebook 的书籍
   点书卡片 → 阅读浮层，按 parts 顺序展示正文
   纯 UI 层，不改动课堂 / 占卜 / 广场逻辑
   ============================================================ */
import { useEffect, useState, type ReactNode, type CSSProperties } from 'react';
import { apiFetchMediaCourses, type MediaCourse, type MediaPart } from '@/api/admin';

/* ---------- 通用 Modal（纯 CSS，对齐项目其它页） ---------- */
function Modal({
  open,
  onClose,
  children,
  maxHeight,
}: {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  maxHeight?: string;
}) {
  if (!open) return null;
  const w = typeof window !== 'undefined' ? Math.min(window.innerWidth - 24, 820) : 820;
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
        padding: 12,
      }}
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: w,
          maxWidth: '100%',
          background: 'var(--card-bg)',
          borderRadius: 16,
          boxShadow: '0 12px 40px rgba(0,0,0,0.3)',
          overflow: 'hidden',
          maxHeight: maxHeight ?? '92vh',
          position: 'relative',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <button
          onClick={onClose}
          aria-label="关闭"
          style={{
            position: 'absolute',
            top: 10,
            right: 12,
            zIndex: 10,
            background: 'rgba(0,0,0,0.12)',
            border: 'none',
            borderRadius: 999,
            width: 30,
            height: 30,
            cursor: 'pointer',
            fontSize: 18,
            color: 'var(--text)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          ×
        </button>
        {children}
      </div>
    </div>
  );
}

/* 封面渐变占位（无 cover_url 时使用） */
function coverGradient(seed: number): string {
  const palettes = [
    'linear-gradient(135deg, #8B5CF6, #EC4899)',
    'linear-gradient(135deg, #6D28D9, #DB2777)',
    'linear-gradient(135deg, #7C3AED, #C026D3)',
    'linear-gradient(135deg, #5B21B6, #BE185D)',
    'linear-gradient(135deg, #9333EA, #F472B6)',
  ];
  return palettes[seed % palettes.length];
}

/* ---------- 阅读浮层 ---------- */
function ReaderModal({ book, onClose }: { book: MediaCourse; onClose: () => void }) {
  const parts: MediaPart[] = book.parts && book.parts.length ? book.parts : [];
  return (
    <Modal open onClose={onClose} maxHeight="92vh">
      <div style={{ display: 'flex', flexDirection: 'column', height: '92vh' }}>
        {/* 头部 */}
        <div
          style={{
            padding: '18px 22px 14px',
            background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            color: '#fff',
            flexShrink: 0,
          }}
        >
          <div style={{ fontSize: 11, opacity: 0.85, marginBottom: 4 }}>📚 电子书</div>
          <div style={{ fontSize: 19, fontWeight: 700, paddingRight: 30 }}>{book.title}</div>
          <div style={{ fontSize: 12, marginTop: 4, opacity: 0.9 }}>
            共 {parts.length} 段 · {book.is_free ? '免费' : `¥${book.price}`}
          </div>
        </div>

        {/* 正文区 */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '18px 22px' }}>
          {parts.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>本书暂无正文内容</div>
          ) : (
            parts.map((p, idx) => (
              <div key={idx} style={{ marginBottom: 18 }}>
                {p.title ? (
                  <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--text)', marginBottom: 6 }}>
                    {p.title}
                  </div>
                ) : null}
                {p.kind === 'text' || p.kind === 'html' || !p.kind ? (
                  <div
                    style={{
                      fontSize: 14,
                      lineHeight: 1.9,
                      color: 'var(--text)',
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word',
                    }}
                  >
                    {p.content}
                  </div>
                ) : p.kind === 'image' && p.url ? (
                  <img src={p.url} alt={p.title || '配图'} style={{ maxWidth: '100%', borderRadius: 10 }} />
                ) : p.kind === 'audio' && p.url ? (
                  <audio src={p.url} controls style={{ width: '100%' }} />
                ) : p.kind === 'video' && p.url ? (
                  <video src={p.url} controls style={{ width: '100%', borderRadius: 10 }} />
                ) : p.url ? (
                  <a href={p.url} target="_blank" rel="noreferrer" style={{ color: 'var(--purple-primary)' }}>
                    {p.title || '打开资源'}
                  </a>
                ) : null}
              </div>
            ))
          )}
        </div>

        {/* 底部 */}
        <div
          style={{
            padding: '10px 16px 14px',
            borderTop: '1px solid var(--border-color)',
            background: 'var(--bg)',
            textAlign: 'center',
          }}
        >
          <button
            onClick={onClose}
            style={{
              padding: '9px 26px',
              borderRadius: 999,
              border: 'none',
              cursor: 'pointer',
              fontSize: 13,
              fontWeight: 700,
              color: '#fff',
              background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            }}
          >
            关闭
          </button>
        </div>
      </div>
    </Modal>
  );
}

/* ---------- 书卡片 ---------- */
function BookCard({ book, index, onClick }: { book: MediaCourse; index: number; onClick: () => void }) {
  const lessonCount = book.parts?.length || 0;
  return (
    <div
      onClick={onClick}
      style={{
        background: 'var(--card-bg)',
        borderRadius: 14,
        boxShadow: 'var(--shadow)',
        overflow: 'hidden',
        cursor: 'pointer',
        transition: 'transform 0.2s',
      }}
    >
      {/* 封面 */}
      <div
        style={{
          height: 110,
          background: book.cover_url || coverGradient(index),
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          position: 'relative',
        }}
      >
        <div style={{ fontSize: 42, opacity: book.cover_url ? 1 : 0.9 }}>📖</div>
        {book.is_free ? (
          <span
            style={{
              position: 'absolute',
              top: 8,
              left: 8,
              fontSize: 11,
              fontWeight: 700,
              padding: '2px 10px',
              borderRadius: 999,
              background: 'rgba(16,185,129,0.92)',
              color: '#fff',
            }}
          >
            免费
          </span>
        ) : null}
      </div>

      {/* 信息 */}
      <div style={{ padding: '10px 12px 12px' }}>
        <div
          style={{
            fontSize: 14,
            fontWeight: 700,
            marginBottom: 6,
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            lineHeight: 1.35,
            minHeight: 38,
          }}
        >
          {book.title}
        </div>
        <div style={{ fontSize: 11, color: 'var(--text-light)' }}>
          {lessonCount > 0 ? `共 ${lessonCount} 段正文` : '暂无正文'} ·{' '}
          {book.is_free ? '免费阅读' : `¥${book.price}`}
        </div>
      </div>
    </div>
  );
}

/* ============================================================
   电子书库主页
   ============================================================ */
export default function EbookLibraryPage() {
  const [books, setBooks] = useState<MediaCourse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [reader, setReader] = useState<MediaCourse | null>(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    apiFetchMediaCourses()
      .then((d) => {
        if (!alive) return;
        const list = (d.courses || []).filter((c) => c.course_type === 'ebook');
        setBooks(list);
      })
      .catch(() => {
        if (!alive) return;
        setError('加载失败，请稍后重试');
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, []);

  return (
    <div>
      {/* Banner */}
      <div
        style={{
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          color: '#fff',
          padding: '20px 18px',
          marginBottom: 14,
          borderRadius: '0 0 18px 18px',
        }}
      >
        <h2 style={{ fontSize: 20, fontWeight: 700, margin: 0 }}>📚 电子书库</h2>
        <p style={{ fontSize: 13, marginTop: 6, opacity: 0.9, margin: 0 }}>
          术数经典电子书 · 已 OCR 入库 · 免费阅读
        </p>
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: 50, color: 'var(--text-light)' }}>加载中…</div>
      ) : error ? (
        <div style={{ textAlign: 'center', padding: 50, color: 'var(--text-light)' }}>{error}</div>
      ) : books.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 50, color: 'var(--text-light)' }}>
          <div style={{ fontSize: 34, marginBottom: 8 }}>📭</div>
          <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>书库暂无电子书，去管理后台上传吧</div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
          {books.map((b, i) => (
            <BookCard key={b.id ?? i} book={b} index={i} onClick={() => setReader(b)} />
          ))}
        </div>
      )}

      {reader && <ReaderModal book={reader} onClose={() => setReader(null)} />}
    </div>
  );
}
