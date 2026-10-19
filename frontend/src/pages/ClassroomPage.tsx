/* ============================================================
   课堂 Tab — 无心课堂
   顶层栏目：精品课程 / 我的课程（默认 精品课程）
   精品课程：顶部「类型」导航（全部/视频/音频/电子书）+ 分类级联（大类板块→小类引擎）+ 引擎卡片网格
   我的课程：最近学习（最多 10 条）+ 进度筛选 + 我的课程网格（所有产生过学习进度的体系）
   点击引擎方案 A（精品课程跟随「类型」）：电子书→课时列表，视频/音频→占位；
   我的课程内点击引擎直接进入电子书课时列表
   ============================================================ */
import Icon from '@/components/common/Icon';
import { useEffect, useState, type ReactNode, type CSSProperties } from 'react';
import { useAppStore } from '@/store/appStore';
import type { LearningEngine, Course, Lesson } from '@/api/learning';
import { getLesson as apiGetLesson, getGlossary } from '@/api/learning';
import { apiFetchMediaCourses, type MediaCourse, type MediaPart } from '@/api/admin';

/* ---------- 通用 Modal 组件（纯 CSS，替代 antd Modal） ---------- */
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
  const w = width ?? (typeof window !== 'undefined' ? Math.min(window.innerWidth - 40, 720) : 720);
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
          width: w,
          maxWidth: '100%',
          background: 'var(--card-bg)',
          borderRadius: 16,
          boxShadow: '0 12px 40px rgba(0,0,0,0.3)',
          overflow: 'hidden',
          maxHeight: maxHeight ?? '90vh',
          position: 'relative',
        }}
      >
        {/* 关闭按钮 */}
        <button
          onClick={onClose}
          aria-label="关闭"
          style={{
            position: 'absolute',
            top: 8,
            right: 12,
            zIndex: 10,
            background: 'rgba(0,0,0,0.12)',
            border: 'none',
            borderRadius: 999,
            width: 30,
            height: 30,
            cursor: 'pointer',
            fontSize: 16,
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

/* ---------- 常量 ---------- */
const COURSE_ICON: Record<string, string> = {
  basic: 'book',
  casting: 'compass',
  interpretation: 'sparkles',
  cases: 'list',
  practice: 'edit',
};

/* 电子书封面渐变占位（无 cover_url 时使用） */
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

const MEDIA_TYPES: Array<{ key: 'all' | 'video' | 'audio' | 'ebook'; label: string; icon: string }> = [
  { key: 'all', label: '全部', icon: 'grid' },
  { key: 'video', label: '视频', icon: 'video' },
  { key: 'audio', label: '音频', icon: 'audio' },
  { key: 'ebook', label: '电子书', icon: 'book' },
];

const CATEGORY_FILTERS: Array<{ key: 'all' | 'learning' | 'completed' | 'notstarted'; label: string }> = [
  { key: 'all', label: '全部' },
  { key: 'learning', label: '学习中' },
  { key: 'completed', label: '已学完' },
  { key: 'notstarted', label: '未开始' },
];

// 顶层栏目：精品课程 / 我的课程
const TAB_ITEMS: Array<{ key: 'featured' | 'mine'; label: string; icon: string }> = [
  { key: 'featured', label: '精品课程', icon: 'trophy' },
  { key: 'mine', label: '我的课程', icon: 'bookmark' },
];

/** 筛选胶囊按钮统一样式（选中=紫色渐变，未选=卡片底色描边） */
function pillStyle(active: boolean): CSSProperties {
  return {
    flexShrink: 0,
    padding: '8px 16px',
    borderRadius: 999,
    fontSize: 13,
    fontWeight: active ? 700 : 500,
    cursor: 'pointer',
    transition: 'all 0.2s',
    background: active
      ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
      : 'var(--card-bg)',
    color: active ? '#fff' : 'var(--text-muted)',
    boxShadow: 'var(--shadow)',
    border: active ? 'none' : '1px solid var(--border-color)',
  };
}

/* ---------- 小工具：进度条样式 ---------- */
function ProgressBar({
  value,
  height = 6,
  showLabel = true,
}: {
  value: number;
  height?: number;
  showLabel?: boolean;
}) {
  const pct = Math.max(0, Math.min(100, Math.round(value * 100)));
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div
        style={{
          flex: 1,
          background: 'var(--border-color)',
          borderRadius: 999,
          height,
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${pct}%`,
            background:
              'linear-gradient(90deg, var(--purple-primary), var(--purple-secondary))',
            borderRadius: 999,
            transition: 'width 0.3s',
          }}
        />
      </div>
      {showLabel && (
        <span style={{ fontSize: 11, color: 'var(--text-light)', minWidth: 32, textAlign: 'right' }}>
          {pct}%
        </span>
      )}
    </div>
  );
}

/* ---------- 引擎卡片 ---------- */
function EngineCard({ engine, onClick }: { engine: LearningEngine; onClick: () => void }) {
  const prog = engine.progress?.progress ?? 0;
  const completed = engine.progress?.completed_lessons ?? 0;
  const total = engine.progress?.total_lessons ?? engine.total_lessons;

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
      <div
        style={{
          height: 84,
          background: engine.cover || 'linear-gradient(135deg, var(--purple-light), var(--purple-secondary))',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 16px',
        }}
      >
        <div style={{ fontSize: 36, color: 'var(--text)', lineHeight: 1 }}>{engine.emoji}</div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, opacity: 0.85, fontWeight: 600, background: 'rgba(0,0,0,0.2)', padding: '2px 8px', borderRadius: 999, color: '#fff' }}>
            {engine.level}
          </div>
        </div>
      </div>
      <div style={{ padding: '10px 12px 12px' }}>
        <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 2 }}>{engine.name}</div>
        <div style={{ fontSize: 11, color: 'var(--text-light)', marginBottom: 6 }}>
          {engine.teacher} · {engine.total_lessons}课时 · {engine.total_minutes}分钟
        </div>
        <ProgressBar value={prog} height={5} />
        <div style={{ marginTop: 6, fontSize: 10, color: 'var(--text-light)', display: 'flex', justifyContent: 'space-between' }}>
          <span>
            已学 {completed}/{total}
          </span>
          <span
            style={{
              fontWeight: 700,
              color: engine.price === '免费' ? 'var(--success)' : 'var(--gold-dark)',
            }}
          >
            {engine.price}
          </span>
        </div>
      </div>
    </div>
  );
}

/* ============================================================
   电子书卡片 / 阅读子页面 / 书库区（调 GET /api/v1/courses）
   ============================================================ */
function EbookCard({ book, index, onClick }: { book: MediaCourse; index: number; onClick: () => void }) {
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
        <div style={{ color: 'var(--purple-primary)', opacity: book.cover_url ? 1 : 0.8 }}>
          <Icon name="book" size={38} strokeWidth={1.3} />
        </div>
        {book.is_free && (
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
        )}
      </div>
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

function EbookReaderPage({ book, onBack }: { book: MediaCourse; onBack: () => void }) {
  const parts: MediaPart[] = book.parts || [];
  return (
    <div
      style={{
        position: 'fixed',
        top: 'var(--nav-height)',
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 90,
        background: 'var(--bg)',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* 子页面顶部：返回 + 书名 */}
      <div
        style={{
          padding: '12px 16px',
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          color: '#fff',
          flexShrink: 0,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          boxShadow: '0 2px 10px rgba(107,63,160,0.22)',
        }}
      >
        <button
          type="button"
          title="返回"
          aria-label="返回"
          onClick={onBack}
          style={{
            background: 'rgba(255,255,255,0.18)',
            border: 'none',
            color: '#fff',
            borderRadius: 999,
            width: 34,
            height: 34,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            fontSize: 18,
            flexShrink: 0,
          }}
        >
          ←
        </button>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              fontSize: 16,
              fontWeight: 700,
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {book.title}
          </div>
          <div style={{ fontSize: 12, opacity: 0.9, marginTop: 2 }}>
            共 {parts.length} 段 · {book.is_free ? '免费' : `¥${book.price}`}
          </div>
        </div>
      </div>

      {/* 正文滚动区 */}
      <div style={{ flex: 1, overflowY: 'auto' }}>
        <div
          style={{
            maxWidth: 'var(--content-max-width)',
            margin: '0 auto',
            padding: '18px var(--content-padding) 40px',
          }}
        >
          {parts.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>本书暂无正文内容</div>
          ) : (
            parts.map((p, idx) => (
              <div key={idx} style={{ marginBottom: 20 }}>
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
      </div>
    </div>
  );
}

function EbookSection() {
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

  if (loading) {
    return <div style={{ textAlign: 'center', padding: 50, color: 'var(--text-light)' }}>加载电子书…</div>;
  }
  if (error) {
    return <div style={{ textAlign: 'center', padding: 50, color: 'var(--text-light)' }}>{error}</div>;
  }
  if (books.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: '40px 14px', color: 'var(--text-light)' }}>
        <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
          <Icon name="book" size={32} strokeWidth={1.4} />
        </div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>暂无电子书，去管理后台上传吧</div>
      </div>
    );
  }
  return (
    <>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
        {books.map((b, i) => (
          <EbookCard key={b.id ?? i} book={b} index={i} onClick={() => setReader(b)} />
        ))}
      </div>
      {reader && <EbookReaderPage book={reader} onBack={() => setReader(null)} />}
    </>
  );
}

/* ============================================================
   学时列表（电子书课时）
   ============================================================ */
function LessonList({
  engineId,
  courseId,
  courseTitle,
  description,
  lessons,
  onOpen,
}: {
  engineId: string;
  courseId: string;
  courseTitle: string;
  description: string;
  lessons: Lesson[];
  onOpen: (l: Lesson) => void;
}) {
  return (
    <div>
      <div
        style={{
          margin: '4px 4px 10px',
          padding: '10px 12px',
          borderRadius: 10,
          background: 'linear-gradient(135deg, rgba(139,92,246,0.06), rgba(236,72,153,0.05))',
          border: '1px solid var(--border-color)',
        }}
      >
        <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text)', marginBottom: 4 }}>
          <Icon name={COURSE_ICON[courseId]} size={15} /> {courseTitle}
        </div>
        <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.6 }}>{description}</div>
        <div style={{ fontSize: 11, color: 'var(--text-light)', marginTop: 4 }}>
          共 {lessons.length} 课时 · 约 {lessons.reduce((s, l) => s + (l.duration_min || 0), 0)} 分钟
        </div>
      </div>

      {lessons.map((l, idx) => (
        <div
          key={l.id}
          onClick={() => onOpen(l)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            padding: '12px 12px',
            marginBottom: 6,
            borderRadius: 10,
            background: 'var(--card-bg)',
            cursor: 'pointer',
            boxShadow: 'var(--shadow)',
            transition: 'transform 0.15s',
            border: l.completed ? '1px solid var(--success)' : '1px solid transparent',
          }}
        >
          <div
            style={{
              width: 28,
              height: 28,
              borderRadius: l.completed ? '50%' : 8,
              background: l.completed
                ? 'linear-gradient(135deg, #10b981, #059669)'
                : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
              color: '#fff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: l.completed ? 14 : 12,
              fontWeight: 700,
              flexShrink: 0,
            }}
          >
            {l.completed ? <Icon name="check" size={13} /> : idx + 1}
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div
              style={{
                fontSize: 13,
                fontWeight: 600,
                color: l.completed ? 'var(--text-muted)' : 'var(--text)',
                textDecoration: l.completed ? 'line-through' : 'none',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {l.title}
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-light)', marginTop: 2 }}>
              预计 {l.duration_min} 分钟 · {l.completed ? '已完成' : l.progress && l.progress > 0 ? '进行中' : '未开始'}
            </div>
            {(!l.completed) && l.progress && l.progress > 0 && (
              <div style={{ marginTop: 4 }}>
                <ProgressBar value={l.progress} height={3} showLabel={false} />
              </div>
            )}
          </div>
          <div style={{ fontSize: 18, color: 'var(--text-light)', flexShrink: 0 }}>›</div>
        </div>
      ))}
    </div>
  );
}

/* ============================================================
   浮层：单体系课程（直接进入电子书课时列表）
   ============================================================ */
/* ============================================================
   引擎详情子页面（替代原浮层）：点击引擎后进入，带返回按钮
   电子书 / 视频 / 音频 各有详情页（内部媒体 tab 切换）
   ============================================================ */
function BackBar({ onBack, title }: { onBack: () => void; title?: string }) {
  return (
    <div
      onClick={onBack}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 6,
        padding: '6px 2px 12px',
        cursor: 'pointer',
        color: 'var(--text-muted)',
        fontSize: 14,
        fontWeight: 600,
      }}
    >
      <span style={{ fontSize: 18 }}>‹</span>
      返回{title ? ` · ${title}` : ''}
    </div>
  );
}

function EngineDetailView({
  mediaType,
  onBack,
}: {
  mediaType: 'all' | 'video' | 'audio' | 'ebook';
  onBack: () => void;
}) {
  const engine = useAppStore((s) => s.selectedClassroomEngine);
  const courses = useAppStore((s) => s.selectedEngineCourses);
  const loading = useAppStore((s) => s.engineCoursesLoading);
  const error = useAppStore((s) => s.engineCoursesError);
  const openLesson = useAppStore((s) => s.openLessonDetail);
  const openAuthModal = useAppStore((s) => s.openAuthModal);
  const setActiveTab = useAppStore((s) => s.setActiveTab);
  const retry = useAppStore((s) => s.openClassroomEngine);

  const [activeMedia, setActiveMedia] = useState<'ebook' | 'video' | 'audio'>(
    mediaType === 'all' || mediaType === undefined ? 'ebook' : mediaType,
  );

  if (!engine) return null;

  if (error) {
    return (
      <div>
        <BackBar onBack={onBack} />
        <div style={{ textAlign: 'center', padding: '40px 24px' }}>
          <div style={{ color: 'var(--text-light)' }}>
            <Icon name={error === 'login' || error === 'paid' ? 'lock' : 'alert'} size={40} strokeWidth={1.4} />
          </div>
          <div style={{ fontSize: 16, fontWeight: 700, margin: '12px 0 6px' }}>
            {error === 'login' ? '请先登录' : error === 'paid' ? '该板块为付费课程' : '课程加载失败'}
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 18 }}>
            {error === 'login'
              ? '登录后即可学习付费课程'
              : error === 'paid'
                ? '购买后可永久解锁该板块全部学习内容'
                : '网络异常，请稍后重试'}
          </div>
          <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
            {error === 'login' && (
              <button onClick={() => { onBack(); openAuthModal('login'); }} style={errorCta}>去登录</button>
            )}
            {error === 'paid' && (
              <button onClick={() => { onBack(); setActiveTab('usercenter'); }} style={errorCta}>去开通</button>
            )}
            {error === 'error' && (
              <button onClick={() => retry(engine)} style={errorCta}>重试</button>
            )}
            <button onClick={onBack} style={{ ...errorCta, background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text)' }}>关闭</button>
          </div>
        </div>
      </div>
    );
  }

  const overallPct = engine.progress?.progress ?? 0;
  const total = engine.progress?.total_lessons ?? engine.total_lessons;
  const completed = engine.progress?.completed_lessons ?? 0;

  // 当前媒体类型下的课程 + 课时（扁平）
  const mediaCourses = courses.map((c) => ({
    ...c,
    lessons: c.lessons.filter((l) => (l.media_type || 'ebook') === activeMedia),
  }));
  const mediaAll = mediaCourses.flatMap((c) => c.lessons);
  const mediaTotal = mediaAll.length;
  const mediaCompleted = mediaAll.filter((l) => l.completed).length;
  const firstIncomplete = mediaAll.find((l) => !l.completed);
  const startLesson = firstIncomplete || mediaAll[0] || null;
  const startCourse = startLesson
    ? mediaCourses.find((c) => c.lessons.some((l) => l.id === startLesson.id))
    : null;

  const handleStart = () => {
    if (startLesson && startCourse) {
      openLesson(engine.engine_id, startCourse.course_id, startLesson.id);
    }
  };

  const intro =
    courses[0]?.description ||
    `${engine.name}课程由${engine.teacher}（${engine.teacher_title}）精心打造，系统讲解理论体系与现代实践方法。`;

  // 媒体类型 tab：若用户在三级标题栏选择了具体类型（视频/电子书/音频），
  // 详情页只展示该类型，不再出现其他类型的内容；选「全部」时才展示三种
  const mediaTabs: Array<{ key: 'ebook' | 'video' | 'audio'; label: string; icon: string }> =
    mediaType === 'all'
      ? [
          { key: 'ebook', label: '电子书', icon: 'book' },
          { key: 'video', label: '视频', icon: 'video' },
          { key: 'audio', label: '音频', icon: 'audio' },
        ]
      : [{ key: mediaType, label: mediaType === 'video' ? '视频' : mediaType === 'audio' ? '音频' : '电子书', icon: mediaType === 'video' ? 'video' : mediaType === 'audio' ? 'audio' : 'book' }];

  const placeholderText =
    activeMedia === 'ebook' ? '电子书内容正在筹备中，敬请期待'
      : activeMedia === 'video' ? '视频课程正在筹备中，敬请期待'
        : '音频课程正在筹备中，敬请期待';

  return (
    <div>
      <BackBar onBack={onBack} title={engine.name} />

      {/* 头部信息卡 */}
      <div
        style={{
          background: engine.cover || 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          borderRadius: 16,
          padding: '20px 22px',
          color: '#fff',
          marginBottom: 14,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div style={{ fontSize: 48 }}>{engine.emoji}</div>
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 20, fontWeight: 700 }}>{engine.name}</div>
            <div style={{ fontSize: 12, opacity: 0.9, marginTop: 3 }}>
              讲师：{engine.teacher}（{engine.teacher_title}） · 从业 {engine.teacher_years} 年
            </div>
            <div style={{ marginTop: 10 }}>
              <ProgressBar value={overallPct} height={7} />
            </div>
            <div style={{ fontSize: 11, marginTop: 4, opacity: 0.85 }}>
              整体进度 {Math.round(overallPct * 100)}% · 已完成 {completed} / {total} 课时
            </div>
          </div>
        </div>
      </div>

      {/* 统计 + 开始学习 */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 14,
          background: 'var(--card-bg)',
          borderRadius: 14,
          boxShadow: 'var(--shadow)',
          padding: '12px 16px',
          marginBottom: 14,
        }}
      >
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 12, color: 'var(--text-light)' }}>当前类型总课时</div>
          <div style={{ fontSize: 18, fontWeight: 700, marginTop: 2 }}>{mediaTotal} 课时 · 已学 {mediaCompleted}</div>
        </div>
        <button
          onClick={handleStart}
          disabled={!startLesson}
          style={{
            ...errorCta,
            opacity: startLesson ? 1 : 0.5,
            cursor: startLesson ? 'pointer' : 'not-allowed',
          }}
        >
          {mediaTotal === 0 ? '敬请期待' : firstIncomplete ? '开始学习' : '复习本课程'}
        </button>
      </div>

      {/* 课程简介 */}
      <div
        style={{
          background: 'var(--card-bg)',
          borderRadius: 14,
          boxShadow: 'var(--shadow)',
          padding: '14px 16px',
          marginBottom: 14,
        }}
      >
        <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 6 }}>课程简介</div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)', lineHeight: 1.8 }}>{intro}</div>
      </div>

      {/* 媒体类型 tab + 目录 */}
      <div
        style={{
          background: 'var(--card-bg)',
          borderRadius: 14,
          boxShadow: 'var(--shadow)',
          padding: 14,
        }}
      >
        <div style={{ display: 'flex', gap: 6, marginBottom: 12, overflowX: 'auto' }}>
          {mediaTabs.map((t) => (
            <div
              key={t.key}
              onClick={() => setActiveMedia(t.key)}
              style={pillStyle(activeMedia === t.key)}
            >
              <Icon name={t.icon} size={14} /> {t.label}
            </div>
          ))}
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>加载中…</div>
        ) : mediaTotal === 0 ? (
          <div style={{ textAlign: 'center', padding: '32px 14px', color: 'var(--text-light)' }}>
            <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
              <Icon name="gear" size={32} strokeWidth={1.4} />
            </div>
            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-muted)' }}>{placeholderText}</div>
          </div>
        ) : (
          mediaCourses.map((c) => (
            <LessonList
              key={c.course_id}
              engineId={engine.engine_id}
              courseId={c.course_id}
              courseTitle={c.title}
              description={c.description}
              lessons={c.lessons}
              onOpen={(l) => openLesson(engine.engine_id, c.course_id, l.id)}
            />
          ))
        )}
      </div>
    </div>
  );
}

const errorCta: CSSProperties = {
  padding: '9px 22px',
  borderRadius: 999,
  border: 'none',
  cursor: 'pointer',
  fontSize: 13,
  fontWeight: 700,
  color: '#fff',
  background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
};

/* ============================================================
   维护占位（视频 / 音频）
   ============================================================ */
function MaintainingPlaceholder({ mediaType }: { mediaType: 'video' | 'audio' }) {
  return (
    <div
      style={{
        textAlign: 'center',
        padding: '32px 14px',
        color: 'var(--text-light)',
        background: 'var(--bg)',
        borderRadius: 10,
        border: '1px dashed var(--border-color)',
      }}
    >
      <div style={{ marginBottom: 10, color: 'var(--text-light)' }}>
        <Icon name="gear" size={32} strokeWidth={1.4} />
      </div>
      <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-muted)' }}>内容正在维护中，敬请期待</div>
      <div style={{ fontSize: 11, marginTop: 4 }}>
        {mediaType === 'video' ? '视频课程即将上线' : '音频课程即将上线'}
      </div>
    </div>
  );
}

function PlaceholderView({ mediaType }: { mediaType: 'video' | 'audio' }) {
  return (
    <div
      style={{
        background: 'var(--card-bg)',
        borderRadius: 14,
        boxShadow: 'var(--shadow)',
        padding: 12,
      }}
    >
      <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
        <Icon name={mediaType === 'video' ? 'video' : 'audio'} size={18} />
        {mediaType === 'video' ? '视频课' : '音频课'}
      </div>
      <MaintainingPlaceholder mediaType={mediaType} />
    </div>
  );
}

/* 点击引擎（视频/音频类型）弹出的占位面板（方案 A：点击跟随类型） */
function MediaPlaceholderModal({
  mediaType,
  engineName,
  onClose,
}: {
  mediaType: 'video' | 'audio';
  engineName: string;
  onClose: () => void;
}) {
  return (
    <Modal open onClose={onClose} width={minWidth()} maxHeight="85vh">
      <div style={{ padding: '44px 24px', textAlign: 'center' }}>
        <div style={{ color: 'var(--text-light)' }}>
          <Icon name={mediaType === 'video' ? 'video' : 'audio'} size={44} strokeWidth={1.3} />
        </div>
        <div style={{ fontSize: 17, fontWeight: 700, margin: '14px 0 6px', color: 'var(--text)' }}>
          {engineName} · {mediaType === 'video' ? '视频课' : '音频课'}
        </div>
        <div style={{ fontSize: 13, color: 'var(--text-muted)', lineHeight: 1.6 }}>
          {mediaType === 'video' ? '视频课程正在筹备中，敬请期待' : '音频课程正在筹备中，敬请期待'}
        </div>
        <button onClick={onClose} style={{ ...errorCta, marginTop: 22 }}>关闭</button>
      </div>
    </Modal>
  );
}

/* ============================================================
   视图 3：单课时学习（浮层）
   ============================================================ */
function LessonViewer() {
  const openLesson = useAppStore((s) => s.openLesson);
  const close = useAppStore((s) => s.closeLessonDetail);
  const markComplete = useAppStore((s) => s.markLessonComplete);
  const markIncomplete = useAppStore((s) => s.markLessonIncomplete);
  const engine = useAppStore((s) => s.selectedClassroomEngine);
  const courses = useAppStore((s) => s.selectedEngineCourses);

  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!openLesson) {
      setLesson(null);
      return;
    }
    setLoading(true);
    apiGetLesson(openLesson.engine_id, openLesson.course_id, openLesson.lesson_id)
      .then((d) => setLesson(d))
      .catch(() => setLesson(null))
      .finally(() => setLoading(false));
  }, [openLesson?.engine_id, openLesson?.course_id, openLesson?.lesson_id]);

  if (!openLesson) return null;

  /* 导航：上下课切换 */
  const courseIdx = courses.findIndex((c) => c.course_id === openLesson.course_id);
  const course = courses[courseIdx];
  const lessonIdx = course?.lessons.findIndex((l) => l.id === openLesson.lesson_id) ?? -1;
  const prevLesson =
    lessonIdx > 0 ? course!.lessons[lessonIdx - 1] :
      courseIdx > 0 ? (() => {
        const prev = courses[courseIdx - 1];
        return prev.lessons[prev.lessons.length - 1];
      })() : null;
  const nextLesson =
    course && lessonIdx < course.lessons.length - 1 ? course.lessons[lessonIdx + 1] :
      courseIdx < courses.length - 1 ? courses[courseIdx + 1].lessons[0] : null;

  const goto = (l: Lesson) => useAppStore.getState().openLessonDetail(openLesson.engine_id, l.course_id || openLesson.course_id, l.id);

  const handleToggle = async () => {
    if (!lesson) return;
    setSubmitting(true);
    if (lesson.completed) {
      await markIncomplete(lesson.engine_id!, lesson.id);
    } else {
      await markComplete(lesson.engine_id!, lesson.id);
    }
    // 刷新 lesson 状态
    const refreshed = await apiGetLesson(openLesson.engine_id, openLesson.course_id, openLesson.lesson_id);
    setLesson(refreshed);
    setSubmitting(false);
  };

  return (
    <Modal
      open
      onClose={close}
      width={lessonWidth()}
      maxHeight="90vh"
    >
      <div style={{ display: 'flex', flexDirection: 'column', height: '90vh' }}>
        {/* 头部 */}
        <div
          style={{
            padding: '14px 20px 12px',
            background:
              'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            color: '#fff',
          }}
        >
          <div style={{ fontSize: 11, opacity: 0.85, marginBottom: 4 }}>
            {engine?.emoji} {engine?.name} › {lesson?.course_title || course?.title}
          </div>
          <div style={{ fontSize: 18, fontWeight: 700 }}>
            {loading ? '加载中…' : lesson?.title || '课时内容'}
          </div>
          {!loading && lesson && (
            <div style={{ fontSize: 12, marginTop: 4, opacity: 0.9 }}>
              预计学习 {lesson.duration_min} 分钟 ·{' '}
              {lesson.completed ? (
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  <Icon name="check" size={12} />已完成
                </span>
              ) : (
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  <Icon name="clock" size={12} />未完成
                </span>
              )}
            </div>
          )}
        </div>

        {/* 学习内容区 */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '18px 22px' }}>
          {loading ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>加载课时内容中…</div>
          ) : !lesson ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>课时不存在</div>
          ) : (
            <div
              style={{
                fontSize: 14,
                lineHeight: 1.9,
                color: 'var(--text)',
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-word',
              }}
            >
              {lesson.content}
            </div>
          )}
        </div>

        {/* 底部操作栏 */}
        <div
          style={{
            padding: '10px 16px 14px',
            borderTop: '1px solid var(--border-color)',
            background: 'var(--bg)',
            display: 'flex',
            alignItems: 'center',
            gap: 8,
          }}
        >
          <button
            onClick={() => prevLesson && goto(prevLesson)}
            disabled={!prevLesson}
            style={navBtn(!prevLesson)}
          >
            ← 上一课
          </button>
          <div style={{ flex: 1 }} />
          <button
            onClick={handleToggle}
            disabled={submitting || !lesson}
            style={{
              padding: '10px 18px',
              borderRadius: 999,
              border: 'none',
              fontWeight: 700,
              cursor: submitting || !lesson ? 'not-allowed' : 'pointer',
              fontSize: 13,
              background: lesson?.completed
                ? 'linear-gradient(135deg, #f59e0b, #d97706)'
                : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
              color: '#fff',
              boxShadow: '0 4px 12px rgba(139, 92, 246, 0.3)',
            }}
          >
            {submitting ? '提交中…' : lesson?.completed ? (
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <Icon name="refresh" size={14} />重新学习
              </span>
            ) : (
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                <Icon name="check" size={14} />标记为已完成
              </span>
            )}
          </button>
          <div style={{ flex: 1 }} />
          <button
            onClick={() => nextLesson && goto(nextLesson)}
            disabled={!nextLesson}
            style={navBtn(!nextLesson)}
          >
            下一课 →
          </button>
        </div>
      </div>
    </Modal>
  );
}

/* ============================================================
   样式小工具
   ============================================================ */
function minWidth() {
  if (typeof window === 'undefined') return 680;
  const w = window.innerWidth;
  return w < 520 ? w - 20 : w < 820 ? w - 40 : 720;
}
function lessonWidth() {
  if (typeof window === 'undefined') return 760;
  const w = window.innerWidth;
  return w < 520 ? w - 20 : w < 900 ? w - 40 : 820;
}
function navBtn(disabled: boolean): React.CSSProperties {
  return {
    padding: '8px 14px',
    borderRadius: 10,
    border: '1px solid var(--border-color)',
    background: 'var(--card-bg)',
    color: disabled ? 'var(--text-light)' : 'var(--text)',
    cursor: disabled ? 'not-allowed' : 'pointer',
    fontSize: 12,
    fontWeight: 600,
  };
}

/* ============================================================
   课堂主页（类型导航 + 分类级联 + 网格 + 底部最近学习）
   ============================================================ */
/* ============================================================
   精品课程视图 — 类型导航 + 分类级联 + 引擎卡片网格
   ============================================================ */
function FeaturedView() {
  const mediaType = useAppStore((s) => s.classroomMediaType);
  const setMediaType = useAppStore((s) => s.setClassroomMediaType);
  const categoryBig = useAppStore((s) => s.classroomCategoryBig);
  const categorySmall = useAppStore((s) => s.classroomCategorySmall);
  const setCategoryBig = useAppStore((s) => s.setClassroomCategoryBig);
  const setCategorySmall = useAppStore((s) => s.setClassroomCategorySmall);
  const classroomEngines = useAppStore((s) => s.classroomEngines);
  const classroomEnginesLoading = useAppStore((s) => s.classroomEnginesLoading);
  const openClassroomEngine = useAppStore((s) => s.openClassroomEngine);
  const setClassroomDetailMedia = useAppStore((s) => s.setClassroomDetailMedia);
  const getClassroomGridEngines = useAppStore((s) => s.getClassroomGridEngines);

  // 大类（板块）列表，来自引擎数据去重，保持后端返回顺序
  const sections = Array.from(new Set(classroomEngines.map((e) => e.section)));
  const smallEngines = categoryBig === 'all' ? [] : classroomEngines.filter((e) => e.section === categoryBig);

  const gridEngines = classroomEnginesLoading ? [] : getClassroomGridEngines();

  // 点击引擎：加载课程并进入详情子页面（媒体类型跟随顶部「类型」导航）
  const handleEngineClick = (engine: LearningEngine) => {
    openClassroomEngine(engine);
    setClassroomDetailMedia(mediaType);
  };

  return (
    <div>
      {/* 顶部「类型」导航 */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 14, overflowX: 'auto' }}>
        {MEDIA_TYPES.map((m) => (
          <div key={m.key} onClick={() => setMediaType(m.key)} style={pillStyle(mediaType === m.key)}>
            <Icon name={m.icon} size={14} /> {m.label}
          </div>
        ))}
      </div>

      {mediaType === 'ebook' ? (
        /* 电子书类型：直接展示已上传的电子书库 */
        <EbookSection />
      ) : (
        <>
          {/* 分类级联：大类（板块） */}
          <div style={{ display: 'flex', gap: 6, marginBottom: 6, overflowX: 'auto' }}>
            <div onClick={() => setCategoryBig('all')} style={pillStyle(categoryBig === 'all')}>全部分类</div>
            {sections.map((sec) => (
              <div key={sec} onClick={() => setCategoryBig(sec)} style={pillStyle(categoryBig === sec)}>{sec}</div>
            ))}
          </div>

          {/* 分类级联：小类（引擎），仅在大类选中后展开 */}
          {categoryBig !== 'all' && (
            <div style={{ display: 'flex', gap: 6, marginBottom: 14, overflowX: 'auto' }}>
              <div onClick={() => setCategorySmall('all')} style={pillStyle(categorySmall === 'all')}>全部</div>
              {smallEngines.map((e) => (
                <div key={e.engine_id} onClick={() => setCategorySmall(e.engine_id)} style={pillStyle(categorySmall === e.engine_id)}>{e.name}</div>
              ))}
            </div>
          )}

          {/* 主区：引擎卡片网格（按类型 + 分类过滤） */}
          {classroomEnginesLoading ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>加载中…</div>
          ) : gridEngines.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>暂无符合条件的课程</div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
              {gridEngines.map((e) => (
                <EngineCard key={e.engine_id} engine={e} onClick={() => handleEngineClick(e)} />
              ))}
            </div>
          )}

          {/* 学习路径建议 */}
          <div
            style={{
              margin: '16px 0 12px',
              background: 'var(--card-bg)',
              borderRadius: 14,
              boxShadow: 'var(--shadow)',
              padding: '14px 16px',
              display: 'flex',
              alignItems: 'center',
              gap: 12,
            }}
          >
            <div style={{ color: 'var(--gold-dark)' }}>
              <Icon name="classroom" size={30} strokeWidth={1.5} />
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 2 }}>学习路径建议</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.6 }}>
                新手入门：<b>小六壬 → 周易占卜 → 梅花易数</b><br />
                命理进阶：<b>四柱八字 → 紫微斗数 → 面相手相</b><br />
                高层术数：<b>奇门遁甲 → 大六壬</b>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

/* ============================================================
   我的课程视图 — 最近学习（10条）+ 进度筛选 + 我的课程网格
   ============================================================ */
function MineView() {
  const recentEngines = useAppStore((s) => s.recentEngines);
  const recentEnginesLoading = useAppStore((s) => s.recentEnginesLoading);
  const myEngines = useAppStore((s) => s.myEngines);
  const myEnginesLoading = useAppStore((s) => s.myEnginesLoading);
  const progressFilter = useAppStore((s) => s.classroomProgressFilter);
  const setProgressFilter = useAppStore((s) => s.setClassroomProgressFilter);
  const openClassroomEngine = useAppStore((s) => s.openClassroomEngine);
  const setClassroomDetailMedia = useAppStore((s) => s.setClassroomDetailMedia);
  const getFilteredRecentEngines = useAppStore((s) => s.getFilteredRecentEngines);
  const getFilteredMyEngines = useAppStore((s) => s.getFilteredMyEngines);

  const recentList = recentEnginesLoading ? [] : getFilteredRecentEngines();
  const myList = myEnginesLoading ? [] : getFilteredMyEngines();

  return (
    <div>
      {/* 最近学习（最多 10 条） */}
      <div style={{ background: 'var(--card-bg)', borderRadius: 14, boxShadow: 'var(--shadow)', padding: 14, marginBottom: 14 }}>
        <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
          <Icon name="clock" size={16} /> 最近学习
          <span style={{ fontSize: 11, color: 'var(--text-light)', fontWeight: 500 }}>（最多 10 条）</span>
        </div>

        {/* 进度筛选（位于最近学习标题下方，作用于最近学习与我的课程） */}
        <div style={{ display: 'flex', gap: 6, marginBottom: 12, overflowX: 'auto' }}>
          {CATEGORY_FILTERS.map((f) => (
            <div key={f.key} onClick={() => setProgressFilter(f.key)} style={pillStyle(progressFilter === f.key)}>{f.label}</div>
          ))}
        </div>

        {recentEnginesLoading ? (
          <div style={{ textAlign: 'center', padding: 24, color: 'var(--text-light)' }}>加载中…</div>
        ) : recentList.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '24px 12px', color: 'var(--text-light)', fontSize: 13 }}>
            暂无最近学习记录，去「精品课程」挑选感兴趣的体系开始学习吧
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 10 }}>
            {recentList.map((e) => (
              <EngineCard key={e.engine_id} engine={e} onClick={() => { openClassroomEngine(e); setClassroomDetailMedia('ebook'); }} />
            ))}
          </div>
        )}

      </div>

      {/* 我的课程（所有产生过学习进度的体系，按进度筛选） */}
      <div style={{ background: 'var(--card-bg)', borderRadius: 14, boxShadow: 'var(--shadow)', padding: 14 }}>
        <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 10, display: 'flex', alignItems: 'center', gap: 6 }}>
          <Icon name="bookmark" size={16} /> 我的课程
          <span style={{ fontSize: 11, color: 'var(--text-light)', fontWeight: 500 }}>（产生过学习进度的体系）</span>
        </div>

        {myEnginesLoading ? (
          <div style={{ textAlign: 'center', padding: 24, color: 'var(--text-light)' }}>加载中…</div>
        ) : myList.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '24px 12px', color: 'var(--text-light)', fontSize: 13 }}>
            还没有产生学习进度的课程，去学习任意课时即可加入我的课程
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 10 }}>
            {myList.map((e) => (
              <EngineCard key={e.engine_id} engine={e} onClick={() => { openClassroomEngine(e); setClassroomDetailMedia('ebook'); }} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/* ============================================================
   主页（无心课堂）
   ============================================================ */
export default function ClassroomPage() {
  const loadClassroomEngines = useAppStore((s) => s.loadClassroomEngines);
  const loadRecentEngines = useAppStore((s) => s.loadRecentEngines);
  const loadMyEngines = useAppStore((s) => s.loadMyEngines);
  const classroomTab = useAppStore((s) => s.classroomTab);
  const setClassroomTab = useAppStore((s) => s.setClassroomTab);
  const detailMedia = useAppStore((s) => s.classroomDetailMedia);
  const setClassroomDetailMedia = useAppStore((s) => s.setClassroomDetailMedia);
  const closeClassroomEngine = useAppStore((s) => s.closeClassroomEngine);
  const handleExitDetail = () => { setClassroomDetailMedia(null); closeClassroomEngine(); };
  const [showGlossary, setShowGlossary] = useState(false);

  useEffect(() => {
    if (useAppStore.getState().classroomEngines.length === 0) {
      loadClassroomEngines();
    }
    // 最近学习常驻，进入即加载
    loadRecentEngines();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 切到「我的课程」时按需加载我的课程列表
  useEffect(() => {
    if (classroomTab === 'mine') {
      loadMyEngines();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classroomTab]);

  return (
    <div>
      {/* Banner */}
      <div
        style={{
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          color: '#fff',
          padding: '22px 20px',
          marginBottom: 12,
          position: 'relative',
          overflow: 'hidden',
          borderRadius: '0 0 18px 18px',
        }}
      >
        <h2 style={{ fontSize: 20, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 7 }}>
          <Icon name="classroom" size={19} />无心课堂
        </h2>
        <p style={{ fontSize: 13, marginTop: 6, opacity: 0.9, margin: 0 }}>老师真传 · 现代实践派 · 13 术数体系全覆盖</p>
        <div
          onClick={() => setShowGlossary(true)}
          style={{
            position: 'absolute',
            right: 16,
            top: '50%',
            transform: 'translateY(-50%)',
            background: 'rgba(255,255,255,0.18)',
            padding: '6px 14px',
            borderRadius: 999,
            fontSize: 12,
            fontWeight: 600,
            cursor: 'pointer',
            backdropFilter: 'blur(4px)',
          }}
        >
          <Icon name="book" size={14} /> 术语词典
        </div>
      </div>

      {/* 顶层栏目：精品课程 / 我的课程 */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 14, overflowX: 'auto' }}>
        {TAB_ITEMS.map((t) => (
          <div
            key={t.key}
            onClick={() => setClassroomTab(t.key)}
            style={pillStyle(classroomTab === t.key)}
          >
            <Icon name={t.icon} size={14} /> {t.label}
          </div>
        ))}
      </div>

      {/* 内容区：详情子页面 或 列表视图 */}
      {detailMedia ? (
        <EngineDetailView mediaType={detailMedia} onBack={handleExitDetail} />
      ) : classroomTab === 'featured' ? (
        <FeaturedView />
      ) : (
        <MineView />
      )}

      {/* 课时学习浮层（视图 3） */}
      <LessonViewer />

      {/* 术语词典浮层 */}
      {showGlossary && <GlossaryModal onClose={() => setShowGlossary(false)} />}
    </div>
  );
}

/* ---------- 术语词典 ---------- */
function GlossaryModal({ onClose }: { onClose: () => void }) {
  const [items, setItems] = useState<any[]>([]);
  const [kw, setKw] = useState('');
  const [cat, setCat] = useState<string>('全部');

  useEffect(() => {
    getGlossary().then((r: any) => setItems(r.glossary || [])).catch(() => setItems([]));
  }, []);

  const cats = ['全部', ...Array.from(new Set(items.map((i) => i.cat)))];
  const filtered = items.filter(
    (i) =>
      (cat === '全部' || i.cat === cat) &&
      (!kw || i.term.includes(kw) || i.def.includes(kw) || (i.pinyin || '').includes(kw)),
  );

  return (
    <Modal open onClose={onClose} width={lessonWidth()} maxHeight="85vh">
      <div style={{ display: 'flex', flexDirection: 'column', height: '85vh' }}>
        <div
          style={{
            padding: '16px 20px 10px',
            background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            color: '#fff',
          }}
        >
          <div style={{ fontSize: 18, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 7 }}>
            <Icon name="book" size={17} />术数术语词典（{items.length}）
          </div>
          <input
            value={kw}
            onChange={(e) => setKw(e.target.value)}
            placeholder="搜索术语、拼音或释义…"
            style={{
              marginTop: 10,
              width: '100%',
              padding: '8px 12px',
              borderRadius: 10,
              border: 'none',
              outline: 'none',
              fontSize: 13,
              background: 'rgba(255,255,255,0.92)',
              color: 'var(--text)',
            }}
          />
        </div>
        <div style={{ display: 'flex', gap: 6, padding: '8px 12px', overflowX: 'auto', borderBottom: '1px solid var(--border-color)' }}>
          {cats.map((c) => (
            <div
              key={c}
              onClick={() => setCat(c)}
              style={{
                flexShrink: 0,
                padding: '5px 12px',
                borderRadius: 999,
                fontSize: 12,
                fontWeight: cat === c ? 700 : 500,
                cursor: 'pointer',
                background: cat === c ? 'var(--purple-primary)' : 'var(--card-bg)',
                color: cat === c ? '#fff' : 'var(--text-muted)',
                boxShadow: cat === c ? 'none' : 'var(--shadow)',
              }}
            >
              {c}
            </div>
          ))}
        </div>
        <div style={{ flex: 1, overflowY: 'auto', padding: '8px 14px 16px' }}>
          {filtered.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>无匹配术语</div>
          ) : (
            filtered.map((g, idx) => (
              <div
                key={idx}
                style={{
                  padding: '12px 14px',
                  marginBottom: 6,
                  borderRadius: 10,
                  background: 'var(--card-bg)',
                  boxShadow: 'var(--shadow)',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
                  <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--text)' }}>{g.term}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-light)' }}>{g.pinyin}</div>
                  <div style={{ fontSize: 10, padding: '2px 6px', borderRadius: 6, background: 'var(--purple-bg)', color: 'var(--purple-primary)', fontWeight: 600 }}>
                    {g.cat}
                  </div>
                </div>
                <div style={{ fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.75, marginTop: 6 }}>
                  {g.def}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </Modal>
  );
}
