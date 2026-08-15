/* ============================================================
   课堂 Tab — 天玑课堂
   三级导航：
     1) 术数体系网格（按分类 Tab）
     2) 5 大板块课程 + 课时列表（浮层）
     3) 单课时学习（全屏阅读 + 标记完成）
   ============================================================ */
import { useEffect, useState, type ReactNode, type CSSProperties } from 'react';
import { useAppStore } from '@/store/appStore';
import type { LearningEngine, Course, Lesson } from '@/api/learning';
import { getLesson as apiGetLesson, getGlossary } from '@/api/learning';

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
const SECTIONS: Array<'全部' | '命理术数' | '风水阳宅' | '周易预测'> = [
  '全部',
  '命理术数',
  '周易预测',
  '风水阳宅',
];

const SECTION_EMOJI: Record<string, string> = {
  命理术数: '🎂',
  周易预测: '🔮',
  风水阳宅: '🏠',
};

const COURSE_ICON: Record<string, string> = {
  basic: '📘',
  casting: '🎯',
  interpretation: '🧠',
  cases: '📜',
  practice: '✍️',
};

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

/* ============================================================
   视图 1：术数体系网格（首页）
   ============================================================ */
function EngineGridView() {
  const classroomSection = useAppStore((s) => s.classroomSection);
  const setClassroomSection = useAppStore((s) => s.setClassroomSection);
  const classroomEngines = useAppStore((s) => s.getFilteredClassroomEngines());
  const classroomEnginesLoading = useAppStore((s) => s.classroomEnginesLoading);
  const openClassroomEngine = useAppStore((s) => s.openClassroomEngine);

  if (classroomEnginesLoading) {
    return <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>加载课程中…</div>;
  }

  return (
    <div>
      {/* 分类 Tab */}
      <div
        style={{
          display: 'flex',
          gap: 6,
          marginBottom: 14,
          overflowX: 'auto',
        }}
      >
        {SECTIONS.map((s) => (
          <div
            key={s}
            onClick={() => setClassroomSection(s)}
            style={{
              flexShrink: 0,
              padding: '8px 16px',
              borderRadius: 999,
              fontSize: 13,
              fontWeight: classroomSection === s ? 700 : 500,
              cursor: 'pointer',
              transition: 'all 0.2s',
              background:
                classroomSection === s
                  ? 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))'
                  : 'var(--card-bg)',
              color: classroomSection === s ? '#fff' : 'var(--text-muted)',
              boxShadow: 'var(--shadow)',
            }}
          >
            {s !== '全部' && SECTION_EMOJI[s] + ' '}
            {s}
          </div>
        ))}
      </div>

      {/* 引擎网格 */}
      {classroomEngines.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>暂无课程</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
          {classroomEngines.map((e) => (
            <EngineCard key={e.engine_id} engine={e} onClick={() => openClassroomEngine(e)} />
          ))}
        </div>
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
          color: '#fff',
        }}
      >
        <div style={{ fontSize: 36 }}>{engine.emoji}</div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, opacity: 0.85, fontWeight: 600, background: 'rgba(0,0,0,0.2)', padding: '2px 8px', borderRadius: 999 }}>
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
   视图 2：课程板块 + 课时列表（浮层）
   ============================================================ */
function EngineCoursePanel() {
  const engine = useAppStore((s) => s.selectedClassroomEngine);
  const courses = useAppStore((s) => s.selectedEngineCourses);
  const loading = useAppStore((s) => s.engineCoursesLoading);
  const error = useAppStore((s) => s.engineCoursesError);
  const close = useAppStore((s) => s.closeClassroomEngine);
  const openLesson = useAppStore((s) => s.openLessonDetail);
  const openAuthModal = useAppStore((s) => s.openAuthModal);
  const setActiveTab = useAppStore((s) => s.setActiveTab);
  const retry = useAppStore((s) => s.openClassroomEngine);

  const [activeCourseId, setActiveCourseId] = useState<string>(courses[0]?.course_id || 'basic');

  useEffect(() => {
    if (courses.length && !courses.find((c) => c.course_id === activeCourseId)) {
      setActiveCourseId(courses[0].course_id);
    }
  }, [courses]);

  if (!engine) return null;

  if (error) {
    return (
      <Modal open onClose={close} width={minWidth()} maxHeight="85vh">
        <div style={{ padding: '40px 24px', textAlign: 'center' }}>
          <div style={{ fontSize: 44 }}>{error === 'login' ? '🔐' : error === 'paid' ? '🔒' : '⚠️'}</div>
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
              <button
                onClick={() => { close(); openAuthModal('login'); }}
                style={errorCta}
              >去登录</button>
            )}
            {error === 'paid' && (
              <button
                onClick={() => { close(); setActiveTab('usercenter'); }}
                style={errorCta}
              >去开通</button>
            )}
            {error === 'error' && (
              <button
                onClick={() => retry(engine)}
                style={errorCta}
              >重试</button>
            )}
            <button
              onClick={close}
              style={{ ...errorCta, background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text)' }}
            >关闭</button>
          </div>
        </div>
      </Modal>
    );
  }

  const activeCourse = courses.find((c) => c.course_id === activeCourseId) || courses[0];
  const overallPct = engine.progress?.progress ?? 0;

  return (
    <Modal
      open
      onClose={close}
      width={minWidth()}
      maxHeight="85vh"
    >
      <div style={{ display: 'flex', flexDirection: 'column', height: '85vh' }}>
        {/* 头部 Banner */}
        <div
          style={{
            background: engine.cover || 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
            padding: '20px 24px 16px',
            color: '#fff',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <div style={{ fontSize: 48 }}>{engine.emoji}</div>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 20, fontWeight: 700 }}>{engine.name}</div>
              <div style={{ fontSize: 12, opacity: 0.9, marginTop: 2 }}>
                讲师：{engine.teacher}（{engine.teacher_title}） · 从业 {engine.teacher_years} 年
              </div>
              <div style={{ marginTop: 8 }}>
                <ProgressBar value={overallPct} height={7} />
              </div>
              <div style={{ fontSize: 11, marginTop: 4, opacity: 0.85 }}>
                整体进度 {Math.round(overallPct * 100)}% · 已完成 {engine.progress?.completed_lessons ?? 0} / {engine.progress?.total_lessons ?? engine.total_lessons} 课时
              </div>
            </div>
          </div>
        </div>

        {/* 5 板块子 Tab */}
        <div
          style={{
            display: 'flex',
            padding: '10px 12px 6px',
            gap: 6,
            background: 'var(--bg)',
            overflowX: 'auto',
            borderBottom: '1px solid var(--border-color)',
          }}
        >
          {courses.map((c) => {
            const active = c.course_id === activeCourseId;
            return (
              <div
                key={c.course_id}
                onClick={() => setActiveCourseId(c.course_id)}
                style={{
                  flexShrink: 0,
                  padding: '8px 14px',
                  borderRadius: 10,
                  cursor: 'pointer',
                  fontWeight: active ? 700 : 500,
                  fontSize: 13,
                  transition: 'all 0.2s',
                  background: active ? 'var(--card-bg)' : 'transparent',
                  color: active ? 'var(--text)' : 'var(--text-muted)',
                  boxShadow: active ? 'var(--shadow)' : 'none',
                }}
              >
                {COURSE_ICON[c.course_id]} {c.title}
                <span style={{ fontSize: 10, marginLeft: 4, color: 'var(--text-light)' }}>
                  {Math.round(c.progress * 100)}%
                </span>
              </div>
            );
          })}
        </div>

        {/* 课时列表 */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '8px 12px 20px' }}>
          {loading ? (
            <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-light)' }}>加载中…</div>
          ) : activeCourse ? (
            <LessonList
              engineId={engine.engine_id}
              courseId={activeCourse.course_id}
              courseTitle={activeCourse.title}
              description={activeCourse.description}
              lessons={activeCourse.lessons}
              onOpen={(l) => openLesson(engine.engine_id, activeCourse.course_id, l.id)}
            />
          ) : null}
        </div>
      </div>
    </Modal>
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

/* ---------- 课时列表 ---------- */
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
          {COURSE_ICON[courseId]} {courseTitle}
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
            {l.completed ? '✓' : idx + 1}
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
              预计学习 {lesson.duration_min} 分钟 · {lesson.completed ? '✅ 已完成' : '⏳ 未完成'}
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
            {submitting ? '提交中…' : lesson?.completed ? '↺ 重新学习' : '✓ 标记为已完成'}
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
   主页（天玑课堂）
   ============================================================ */
export default function ClassroomPage() {
  const loadClassroomEngines = useAppStore((s) => s.loadClassroomEngines);
  const classroomEngines = useAppStore((s) => s.classroomEngines);
  const [showGlossary, setShowGlossary] = useState(false);

  useEffect(() => {
    if (classroomEngines.length === 0) {
      loadClassroomEngines();
    }
  }, []);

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
        <h2 style={{ fontSize: 20, fontWeight: 700 }}>📚 天玑课堂</h2>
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
          📖 术语词典
        </div>
      </div>

      {/* 术数课程（引擎网格视图 1） */}
      <EngineGridView />

      {/* 百科知识卡片 */}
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
        <div style={{ fontSize: 32 }}>🎓</div>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 14, fontWeight: 700, marginBottom: 2 }}>学习路径建议</div>
          <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.6 }}>
            新手入门：<b>小六壬 → 周易占卜 → 梅花易数</b><br />
            命理进阶：<b>四柱八字 → 紫微斗数 → 面相手相</b><br />
            高层术数：<b>奇门遁甲 → 大六壬</b>
          </div>
        </div>
      </div>

      {/* 课程板块浮层（视图 2） */}
      <EngineCoursePanel />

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
          <div style={{ fontSize: 18, fontWeight: 700 }}>📖 术数术语词典（{items.length}）</div>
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
