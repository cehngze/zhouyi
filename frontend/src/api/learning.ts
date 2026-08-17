/* ============================================================
   无心课堂 API — 课程/课时/学习进度
   ============================================================ */
import apiClient from './client';

/* ========== 类型定义 ========== */

export interface EngineProgress {
  total_lessons: number;
  completed_lessons: number;
  progress: number;           // 0.0 ~ 1.0
  completed_courses: string[];
  last_updated?: string;
}

export interface LearningEngine {
  engine_id: string;
  name: string;
  section: string;
  emoji: string;
  level: string;
  price: string;
  cover: string;
  teacher: string;
  teacher_title: string;
  teacher_years: number;
  total_lessons: number;
  total_minutes: number;
  progress?: EngineProgress;
}

export interface Lesson {
  id: string;
  title: string;
  duration_min: number;
  content: string;
  media_type?: string;        // 媒体类型：ebook / video / audio
  progress?: number;          // 0.0 ~ 1.0
  completed?: boolean;
  lesson_key?: string;        // "{course_id}:{lesson_index}"
  // 取单课时接口附加字段
  engine_id?: string;
  course_id?: string;
  lesson_index?: number;
  course_title?: string;
}

export interface Course {
  engine_id: string;
  course_id: string;
  title: string;
  description: string;
  total_lessons: number;
  total_minutes: number;
  progress: number;           // 0.0 ~ 1.0
  lessons: Lesson[];
}

export interface ProgressRecord {
  engine_id: string;
  lesson_id: string;
  progress: number;
  completed: boolean;
  updated_at?: string;
}

export interface GlossaryItem {
  term: string;
  pinyin: string;
  cat: string;
  def: string;
}

/** 最近学习条目：在 LearningEngine 基础上附加访问信息 */
export interface RecentEngine extends LearningEngine {
  last_visited_at?: string;
  visit_count?: number;
}

export interface CaseItem {
  engine_id: string;
  id: string;
  title: string;
  duration_min: number;
  content: string;
}

/* ========== 术数体系/课程 查询 ========== */

/** 列表全部术数体系（带学习进度） */
export async function listEngines(params?: { section?: string }) {
  const r = await apiClient.get<{ engines: LearningEngine[]; total: number }>('/learning/engines', { params });
  return r.data;
}

/** 最近学习：用户最近访问的术数体系（最多 limit 条） */
export async function getRecentLearning(limit: number = 10) {
  const r = await apiClient.get<{ engines: RecentEngine[]; total: number }>('/learning/recent', {
    params: { limit },
  });
  return r.data;
}

/** 我的课程：用户所有产生过学习进度的体系（progress > 0） */
export async function getMyEngines() {
  const r = await apiClient.get<{ engines: LearningEngine[]; total: number }>('/learning/my-engines');
  return r.data;
}

/** 记录访问某术数体系（用于最近学习） */
export async function touchLearningActivity(data: { engine_id: string }) {
  const r = await apiClient.post<{ message: string }>('/learning/activity', data);
  return r.data;
}

/** 单体系详情 */
export async function getEngine(engineId: string) {
  const r = await apiClient.get<LearningEngine>(`/learning/engines/${engineId}`);
  return r.data;
}

/** 取某术数体系 5 大板块课程 + 每课时进度 */
export async function getEngineCourses(engineId: string) {
  const r = await apiClient.get<{ engine_id: string; courses: Course[] }>(`/learning/engines/${engineId}/courses`);
  return r.data;
}

/** 取单课时详情 + 进度 */
export async function getLesson(engineId: string, courseId: string, lessonId: string) {
  const r = await apiClient.get<Lesson>(
    `/learning/engines/${engineId}/courses/${courseId}/lessons/${lessonId}`,
  );
  return r.data;
}

/* ========== 学习进度 CRUD ========== */

/** 更新课时进度 */
export async function updateProgress(data: {
  engine_id: string;
  lesson_id: string;
  progress?: number;
  completed?: number;
}) {
  const r = await apiClient.post<{ message: string }>('/learning/progress', data);
  return r.data;
}

/** 标记某课时完成 */
export async function markLessonComplete(data: { engine_id: string; lesson_id: string }) {
  const r = await apiClient.post<{ message: string }>('/learning/progress/complete', data);
  return r.data;
}

/** 撤销课时完成标记 */
export async function markLessonIncomplete(data: { engine_id: string; lesson_id: string }) {
  const r = await apiClient.post<{ message: string }>('/learning/progress/incomplete', data);
  return r.data;
}

/** 批量查询进度（扁平化） */
export async function listProgress(params?: { engine_id?: string }) {
  const r = await apiClient.get<{ progress: ProgressRecord[]; total: number }>('/learning/progress', { params });
  return r.data;
}

/** 重置进度（全部或单体系） */
export async function resetProgress(params?: { engine_id?: string }) {
  const r = await apiClient.delete<{ message: string }>('/learning/progress', { params });
  return r.data;
}

/* ========== 术语词典 / 案例库 ========== */

/** 40 条高频术语 */
export async function getGlossary() {
  const r = await apiClient.get<{ glossary: GlossaryItem[] }>('/learning/glossary');
  return r.data;
}

/** 案例库（可按体系过滤） */
export async function getCases(params?: { engine_id?: string }) {
  const r = await apiClient.get<{ cases: CaseItem[]; total: number }>('/learning/cases', { params });
  return r.data;
}
