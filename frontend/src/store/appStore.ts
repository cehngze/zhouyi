/* ============================================================
   全局状态管理 — Zustand Store
   ============================================================ */
import { create } from 'zustand';
import type { NavTab, Engine, UserState, EngineSection } from '@/types/engine';
import { SECTION_MAP, ENGINE_ICONS } from '@/types/engine';
import { fetchEngines } from '@/api/engines';
import type { Profile } from '@/api/profiles';
import {
  fetchProfiles, createProfile as apiCreateProfile,
  updateProfile as apiUpdateProfile, deleteProfile as apiDeleteProfile,
  searchProfiles as apiSearchProfiles,
} from '@/api/profiles';
import type { DivinationRecord } from '@/api/records';
import {
  fetchRecords, saveRecord as apiSaveRecord, deleteRecord as apiDeleteRecord,
} from '@/api/records';
import type { LearningEngine, Course, RecentEngine } from '@/api/learning';
import {
  listEngines as apiListEngines,
  getEngineCourses as apiGetEngineCourses,
  markLessonComplete as apiMarkComplete,
  markLessonIncomplete as apiMarkIncomplete,
  updateProgress as apiUpdateProgress,
  getRecentLearning as apiGetRecentLearning,
  getMyEngines as apiGetMyEngines,
  touchLearningActivity as apiTouchActivity,
} from '@/api/learning';
import type {
  PlazaTopic, PlazaAnnouncement, PlazaPost, PlazaComment, ActiveUser, ListPostsParams,
} from '@/api/plaza';
import {
  listTopics as apiListTopics,
  listAnnouncements as apiListAnnouncements,
  listPosts as apiListPosts,
  getPost as apiGetPost,
  createPost as apiCreatePost,
  deletePost as apiDeletePost,
  listComments as apiListComments,
  createComment as apiCreateComment,
  deleteComment as apiDeleteComment,
  toggleLike as apiToggleLike,
  toggleFavorite as apiToggleFavorite,
  getHotPosts as apiGetHotPosts,
  getActiveUsers as apiGetActiveUsers,
} from '@/api/plaza';

interface AppState {
  /* -- 导航 -- */
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;

  /* -- 屏幕 -- */
  showLanding: boolean;
  enterApp: () => void;
  exitApp: () => void;

  /* -- 引擎 -- */
  engines: Engine[];
  enginesLoading: boolean;
  selectedEngine: Engine | null;
  activeSection: EngineSection | 'all';
  loadEngines: () => Promise<void>;
  setActiveSection: (section: EngineSection | 'all') => void;
  getFilteredEngines: () => Engine[];
  selectEngine: (engine: Engine | null) => void;

  /* -- 用户 -- */
  user: UserState | null;
  isLoggedIn: boolean;
  setUser: (user: UserState | null) => void;
  logout: () => void;

  /* -- AI 面板 -- */
  aiPanelOpen: boolean;
  toggleAiPanel: () => void;
  setAiPanelOpen: (open: boolean) => void;

  /* -- 排盘面板 -- */
  castPanelOpen: boolean;
  castCustomerId: number | null;
  pendingCastCustomerId: number | null;  // 待绑定档案（从档案页跳转时暂存，选引擎后消费）
  openCastPanel: (engine: Engine, customerId?: number | null) => void;
  closeCastPanel: () => void;
  setPendingCastCustomer: (id: number | null) => void;

  /* -- 人物档案 -- */
  profiles: Profile[];
  profilesLoading: boolean;
  selectedProfileId: number | null;
  profileFilter: string;
  loadProfiles: (tag?: string) => Promise<void>;
  searchProfilesAction: (keyword: string) => Promise<void>;
  addProfile: (data: Profile) => Promise<boolean>;
  editProfile: (id: number, data: Partial<Profile>) => Promise<boolean>;
  removeProfile: (id: number) => Promise<boolean>;
  selectProfile: (id: number | null) => void;

  /* -- 排盘记录 -- */
  records: DivinationRecord[];
  recordsLoading: boolean;
  loadRecords: (customerId?: number | null, engineType?: string) => Promise<void>;
  saveRecordAction: (data: DivinationRecord) => Promise<boolean>;
  removeRecord: (id: number) => Promise<boolean>;

  /* -- 登录弹窗（全局） -- */
  authModalOpen: boolean;
  authModalMode: 'login' | 'register';
  openAuthModal: (mode?: 'login' | 'register') => void;
  closeAuthModal: () => void;

  /* -- 课堂模块（无心课堂） -- */
  classroomEngines: LearningEngine[];
  classroomEnginesLoading: boolean;
  // 顶层栏目：精品课程（featured）/ 我的课程（mine），默认 精品课程
  classroomTab: 'featured' | 'mine';
  // 顶部「类型」导航：全部 / 视频 / 音频 / 电子书（默认 全部）
  classroomMediaType: 'all' | 'video' | 'audio' | 'ebook';
  // 分类级联：大类（板块 section）/ 小类（引擎 engine_id）
  classroomCategoryBig: string;   // 'all' | section 名
  classroomCategorySmall: string;  // 'all' | engine_id
  // 进度筛选（仅作用于「我的课程」列表）：全部 / 学习中 / 已学完 / 未开始
  classroomProgressFilter: 'all' | 'learning' | 'completed' | 'notstarted';
  // 详情子页面：是否处于某引擎详情页（null=不在详情页），以及进入时默认媒体类型
  classroomDetailMedia: 'all' | 'video' | 'audio' | 'ebook' | null;
  // 最近学习列表（后端返回，最多 10 条）
  recentEngines: RecentEngine[];
  recentEnginesLoading: boolean;
  // 我的课程列表（所有产生过学习进度的体系，progress > 0）
  myEngines: LearningEngine[];
  myEnginesLoading: boolean;
  selectedClassroomEngine: LearningEngine | null;
  selectedEngineCourses: Course[];
  engineCoursesLoading: boolean;
  engineCoursesError: 'login' | 'paid' | 'error' | null;
  openLesson: { engine_id: string; course_id: string; lesson_id: string } | null;
  loadClassroomEngines: () => Promise<void>;
  setClassroomTab: (tab: 'featured' | 'mine') => void;
  setClassroomMediaType: (t: 'all' | 'video' | 'audio' | 'ebook') => void;
  setClassroomCategoryBig: (section: string) => void;
  setClassroomCategorySmall: (engineId: string) => void;
  setClassroomProgressFilter: (f: 'all' | 'learning' | 'completed' | 'notstarted') => void;
  setClassroomDetailMedia: (m: 'all' | 'video' | 'audio' | 'ebook' | null) => void;
  loadRecentEngines: () => Promise<void>;
  loadMyEngines: () => Promise<void>;
  getClassroomGridEngines: () => LearningEngine[];   // 按分类过滤全部引擎
  getFilteredRecentEngines: () => RecentEngine[];    // 按进度过滤最近学习
  getFilteredMyEngines: () => LearningEngine[];      // 按进度过滤我的课程
  openClassroomEngine: (engine: LearningEngine) => Promise<void>;
  closeClassroomEngine: () => void;
  openLessonDetail: (engineId: string, courseId: string, lessonId: string) => void;
  closeLessonDetail: () => void;
  markLessonComplete: (engineId: string, lessonId: string) => Promise<boolean>;
  markLessonIncomplete: (engineId: string, lessonId: string) => Promise<boolean>;

  /* -- 广场社区模块 -- */
  plazaTopics: PlazaTopic[];
  plazaTopicsLoading: boolean;
  plazaAnnouncements: PlazaAnnouncement[];
  plazaAnnouncementsLoading: boolean;
  plazaPosts: PlazaPost[];
  plazaPostsLoading: boolean;
  plazaPostsTotal: number;
  plazaPostsPage: number;
  plazaSelectedTopic: string;      // topic_code
  plazaSortBy: 'latest' | 'hot' | 'essence';
  plazaKeyword: string;
  plazaHotPosts: PlazaPost[];
  plazaActiveUsers: ActiveUser[];
  plazaRankingLoading: boolean;
  // 弹窗状态
  plazaCreatePostOpen: boolean;
  plazaPostDetail: PlazaPost | null;
  plazaPostDetailComments: PlazaComment[];
  plazaPostDetailCommentsLoading: boolean;
  // 方法
  loadPlazaTopics: () => Promise<void>;
  loadPlazaAnnouncements: () => Promise<void>;
  loadPlazaPosts: (extraParams?: Partial<ListPostsParams>) => Promise<void>;
  setPlazaSelectedTopic: (code: string) => void;
  setPlazaSortBy: (s: 'latest' | 'hot' | 'essence') => void;
  setPlazaKeyword: (kw: string) => void;
  setPlazaPostsPage: (page: number) => void;
  loadPlazaRanking: () => Promise<void>;
  openCreatePost: () => void;
  closeCreatePost: () => void;
  createPlazaPost: (data: Parameters<typeof apiCreatePost>[0]) => Promise<boolean>;
  deletePlazaPost: (postId: number) => Promise<boolean>;
  openPostDetail: (postId: number) => Promise<boolean>;
  closePostDetail: () => void;
  loadPostDetailComments: (postId: number) => Promise<void>;
  createPlazaComment: (postId: number, data: Parameters<typeof apiCreateComment>[1]) => Promise<boolean>;
  togglePlazaLike: (target_type: 'post' | 'comment', target_id: number) => Promise<boolean>;
  togglePlazaFavorite: (post_id: number) => Promise<boolean>;
}

const FALLBACK_ENGINES: Engine[] = [
  { id: 'zhouyi', name: '周易占卜', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: 'zhouyi' },
  { id: 'bazi', name: '四柱八字', priority: 'P0', input_schema: { fields: [] }, section: 'mingli', icon: 'bazi' },
  { id: 'liuyao', name: '六爻预测', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: 'liuyao' },
  { id: 'xiaoliuren', name: '小六壬', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: 'xiaoliuren' },
  { id: 'meihua', name: '梅花易数', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: 'meihua' },
  { id: 'ziwei', name: '紫微斗数', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: 'ziwei' },
  { id: 'qimen', name: '奇门遁甲', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: 'qimen' },
  { id: 'number', name: '数字能量', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: 'number' },
  { id: 'name', name: '姓名解析', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: 'name' },
  { id: 'daliuren', name: '大六壬', priority: 'P1', input_schema: { fields: [] }, section: 'yuce', icon: 'daliuren' },
  { id: 'face_palm', name: '面相手相', priority: 'P2', input_schema: { fields: [] }, section: 'mingli', icon: 'face_palm' },
  { id: 'fengshui', name: '风水预测', priority: 'P2', input_schema: { fields: [] }, section: 'fengshui', icon: 'fengshui' },
];

export const useAppStore = create<AppState>((set, get) => ({
  /* -- 导航 -- */
  activeTab: 'home',
  setActiveTab: (tab) => set({ activeTab: tab }),

  /* -- 屏幕 -- */
  showLanding: true,
  enterApp: () => set({ showLanding: false }),
  exitApp: () => set({ showLanding: true }),

  /* -- 引擎 -- */
  engines: [],
  enginesLoading: false,
  selectedEngine: null,
  activeSection: 'all',

  loadEngines: async () => {
    set({ enginesLoading: true });
    try {
      const data = await fetchEngines();
      const engines = (data.engines || []).map((e) => {
        let section: EngineSection = 'yuce';
        for (const [sec, ids] of Object.entries(SECTION_MAP)) {
          if (ids.includes(e.id)) { section = sec as EngineSection; break; }
        }
        return {
          ...e,
          section,
          icon: ENGINE_ICONS[e.id] || 'compass',
        } as Engine;
      });
      set({ engines, enginesLoading: false });
    } catch {
      set({ engines: FALLBACK_ENGINES, enginesLoading: false });
    }
  },

  setActiveSection: (section) => set({ activeSection: section }),

  getFilteredEngines: () => {
    const { engines, activeSection } = get();
    if (activeSection === 'all') return engines;
    const allowed = SECTION_MAP[activeSection] || [];
    return engines.filter((e) => allowed.includes(e.id));
  },

  selectEngine: (engine) => set({ selectedEngine: engine }),

  /* -- 用户 -- */
  user: null,
  isLoggedIn: false,
  setUser: (user) => set({ user, isLoggedIn: !!user }),
  logout: () => {
    localStorage.removeItem('zhouyi_token');
    localStorage.removeItem('zhouyi_refresh_token');
    localStorage.removeItem('zhouyi_user_state');
    set({ user: null, isLoggedIn: false });
  },

  /* -- AI 面板 -- */
  aiPanelOpen: false,
  toggleAiPanel: () => set((s) => ({ aiPanelOpen: !s.aiPanelOpen })),
  setAiPanelOpen: (open) => set({ aiPanelOpen: open }),

  /* -- 排盘面板 -- */
  castPanelOpen: false,
  castCustomerId: null,
  pendingCastCustomerId: null,
  openCastPanel: (engine, customerId = null) => set({
    selectedEngine: engine, castPanelOpen: true, castCustomerId: customerId,
  }),
  closeCastPanel: () => set({ castPanelOpen: false, selectedEngine: null, castCustomerId: null }),
  setPendingCastCustomer: (id) => set({ pendingCastCustomerId: id }),

  /* -- 人物档案 -- */
  profiles: [],
  profilesLoading: false,
  selectedProfileId: null,
  profileFilter: '全部',

  loadProfiles: async (tag?: string) => {
    const filter = tag ?? get().profileFilter;
    set({ profilesLoading: true, profileFilter: filter });
    try {
      const data = await fetchProfiles(filter && filter !== '全部' ? { tag: filter } : undefined);
      set({ profiles: data.profiles || [], profilesLoading: false });
    } catch {
      set({ profiles: [], profilesLoading: false });
    }
  },

  searchProfilesAction: async (keyword: string) => {
    set({ profilesLoading: true });
    try {
      if (!keyword.trim()) {
        const data = await fetchProfiles();
        set({ profiles: data.profiles || [], profilesLoading: false });
      } else {
        const data = await apiSearchProfiles(keyword);
        set({ profiles: data.profiles || [], profilesLoading: false });
      }
    } catch {
      set({ profiles: [], profilesLoading: false });
    }
  },

  addProfile: async (data: Profile) => {
    try {
      await apiCreateProfile(data);
      await get().loadProfiles();
      return true;
    } catch {
      return false;
    }
  },

  editProfile: async (id: number, data: Partial<Profile>) => {
    try {
      await apiUpdateProfile(id, data);
      await get().loadProfiles();
      return true;
    } catch {
      return false;
    }
  },

  removeProfile: async (id: number) => {
    try {
      await apiDeleteProfile(id);
      await get().loadProfiles();
      return true;
    } catch {
      return false;
    }
  },

  selectProfile: (id) => set({ selectedProfileId: id }),

  /* -- 排盘记录 -- */
  records: [],
  recordsLoading: false,

  loadRecords: async (customerId = null, engineType) => {
    set({ recordsLoading: true });
    try {
      const params: Record<string, unknown> = {};
      if (customerId) params.customer_id = customerId;
      if (engineType) params.engine_type = engineType;
      const data = await fetchRecords(Object.keys(params).length > 0 ? params : undefined);
      set({ records: data.records || [], recordsLoading: false });
    } catch {
      set({ records: [], recordsLoading: false });
    }
  },

  saveRecordAction: async (data) => {
    try {
      await apiSaveRecord(data);
      return true;
    } catch {
      return false;
    }
  },

  removeRecord: async (id) => {
    try {
      await apiDeleteRecord(id);
      return true;
    } catch {
      return false;
    }
  },

  /* -- 登录弹窗（全局） -- */
  authModalOpen: false,
  authModalMode: 'login',

  openAuthModal: (mode) => set({ authModalOpen: true, authModalMode: mode || 'login' }),
  closeAuthModal: () => set({ authModalOpen: false }),

  /* -- 课堂模块（无心课堂） -- */
  classroomEngines: [],
  classroomEnginesLoading: false,
  classroomTab: 'featured',
  classroomMediaType: 'all',
  classroomCategoryBig: 'all',
  classroomCategorySmall: 'all',
  classroomProgressFilter: 'all',
  classroomDetailMedia: null,
  recentEngines: [],
  recentEnginesLoading: false,
  myEngines: [],
  myEnginesLoading: false,
  selectedClassroomEngine: null,
  selectedEngineCourses: [],
  engineCoursesLoading: false,
  engineCoursesError: null,
  openLesson: null,

  loadClassroomEngines: async () => {
    set({ classroomEnginesLoading: true });
    try {
      const data = await apiListEngines();
      set({ classroomEngines: data.engines || [], classroomEnginesLoading: false });
    } catch {
      set({ classroomEngines: [], classroomEnginesLoading: false });
    }
  },

  setClassroomMediaType: (t) => set({ classroomMediaType: t }),

  setClassroomCategoryBig: (section) =>
    set({ classroomCategoryBig: section, classroomCategorySmall: 'all' }),

  setClassroomCategorySmall: (engineId) => set({ classroomCategorySmall: engineId }),

  setClassroomTab: (tab) => set({ classroomTab: tab }),

  setClassroomProgressFilter: (f) => set({ classroomProgressFilter: f }),

  setClassroomDetailMedia: (m) => set({ classroomDetailMedia: m }),

  loadRecentEngines: async () => {
    set({ recentEnginesLoading: true });
    try {
      const data = await apiGetRecentLearning(10);
      set({ recentEngines: data.engines || [], recentEnginesLoading: false });
    } catch {
      set({ recentEngines: [], recentEnginesLoading: false });
    }
  },

  loadMyEngines: async () => {
    set({ myEnginesLoading: true });
    try {
      const data = await apiGetMyEngines();
      set({ myEngines: data.engines || [], myEnginesLoading: false });
    } catch {
      set({ myEngines: [], myEnginesLoading: false });
    }
  },

  // 按分类（大类板块 / 小类引擎）过滤全部引擎，返回主网格数据
  getClassroomGridEngines: () => {
    const { classroomEngines, classroomCategoryBig, classroomCategorySmall } = get();
    let list = classroomEngines;
    if (classroomCategoryBig !== 'all') {
      list = list.filter((e) => e.section === classroomCategoryBig);
    }
    if (classroomCategorySmall !== 'all') {
      list = list.filter((e) => e.engine_id === classroomCategorySmall);
    }
    return list;
  },

  // 按进度筛选最近学习列表
  getFilteredRecentEngines: () => {
    const { recentEngines, classroomProgressFilter } = get();
    if (classroomProgressFilter === 'all') return recentEngines;
    return recentEngines.filter((e) => {
      const p = e.progress?.progress ?? 0;
      if (classroomProgressFilter === 'learning') return p > 0 && p < 1;
      if (classroomProgressFilter === 'completed') return p >= 1;
      if (classroomProgressFilter === 'notstarted') return p <= 0;
      return true;
    });
  },

  // 按进度筛选我的课程列表
  getFilteredMyEngines: () => {
    const { myEngines, classroomProgressFilter } = get();
    if (classroomProgressFilter === 'all') return myEngines;
    return myEngines.filter((e) => {
      const p = e.progress?.progress ?? 0;
      if (classroomProgressFilter === 'learning') return p > 0 && p < 1;
      if (classroomProgressFilter === 'completed') return p >= 1;
      if (classroomProgressFilter === 'notstarted') return p <= 0;
      return true;
    });
  },

  openClassroomEngine: async (engine) => {
    set({ selectedClassroomEngine: engine, engineCoursesLoading: true, engineCoursesError: null });
    try {
      const data = await apiGetEngineCourses(engine.engine_id);
      set({ selectedEngineCourses: data.courses || [], engineCoursesLoading: false, engineCoursesError: null });
      // 记录访问（最近学习），失败不影响主流程
      apiTouchActivity({ engine_id: engine.engine_id }).catch(() => {});
      // 最近学习常驻底部展示，访问后刷新顺序
      get().loadRecentEngines();
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      set({
        selectedEngineCourses: [],
        engineCoursesLoading: false,
        engineCoursesError: status === 401 ? 'login' : status === 403 ? 'paid' : 'error',
      });
    }
  },

  closeClassroomEngine: () =>
    set({ selectedClassroomEngine: null, selectedEngineCourses: [], openLesson: null, engineCoursesError: null }),

  openLessonDetail: (engineId, courseId, lessonId) =>
    set({ openLesson: { engine_id: engineId, course_id: courseId, lesson_id: lessonId } }),

  closeLessonDetail: () => set({ openLesson: null }),

  markLessonComplete: async (engineId, lessonId) => {
    try {
      await apiMarkComplete({ engine_id: engineId, lesson_id: lessonId });
      // 刷新当前体系课程/进度
      const sel = get().selectedClassroomEngine;
      if (sel && sel.engine_id === engineId) {
        await get().openClassroomEngine(sel);
      }
      // 刷新引擎列表（首页进度条）
      await get().loadClassroomEngines();
      // 最近学习常驻底部展示，标记完成后刷新
      await get().loadRecentEngines();
      return true;
    } catch {
      return false;
    }
  },

  markLessonIncomplete: async (engineId, lessonId) => {
    try {
      await apiMarkIncomplete({ engine_id: engineId, lesson_id: lessonId });
      const sel = get().selectedClassroomEngine;
      if (sel && sel.engine_id === engineId) {
        await get().openClassroomEngine(sel);
      }
      await get().loadClassroomEngines();
      // 最近学习常驻底部展示，标记完成后刷新
      await get().loadRecentEngines();
      return true;
    } catch {
      return false;
    }
  },

  /* -- 广场社区模块 -- */
  plazaTopics: [],
  plazaTopicsLoading: false,
  plazaAnnouncements: [],
  plazaAnnouncementsLoading: false,
  plazaPosts: [],
  plazaPostsLoading: false,
  plazaPostsTotal: 0,
  plazaPostsPage: 1,
  plazaSelectedTopic: 'all',
  plazaSortBy: 'latest',
  plazaKeyword: '',
  plazaHotPosts: [],
  plazaActiveUsers: [],
  plazaRankingLoading: false,
  plazaCreatePostOpen: false,
  plazaPostDetail: null,
  plazaPostDetailComments: [],
  plazaPostDetailCommentsLoading: false,

  loadPlazaTopics: async () => {
    set({ plazaTopicsLoading: true });
    try {
      const data = await apiListTopics();
      set({ plazaTopics: data.topics || [], plazaTopicsLoading: false });
    } catch {
      set({ plazaTopics: [], plazaTopicsLoading: false });
    }
  },

  loadPlazaAnnouncements: async () => {
    set({ plazaAnnouncementsLoading: true });
    try {
      const data = await apiListAnnouncements({ limit: 5 });
      set({ plazaAnnouncements: data.items || [], plazaAnnouncementsLoading: false });
    } catch {
      set({ plazaAnnouncements: [], plazaAnnouncementsLoading: false });
    }
  },

  loadPlazaPosts: async (extraParams) => {
    set({ plazaPostsLoading: true });
    const st = get();
    try {
      const params: ListPostsParams = {
        topic_code: st.plazaSelectedTopic,
        sort_by: st.plazaSortBy,
        keyword: st.plazaKeyword || undefined,
        page: st.plazaPostsPage,
        page_size: 20,
        ...(extraParams || {}),
      };
      const data = await apiListPosts(params);
      // 合并分页？首屏替换，下一页追加
      const isFirstPage = (params.page ?? 1) <= 1;
      const newPosts = isFirstPage ? (data.items || []) : [...st.plazaPosts, ...(data.items || [])];
      set({
        plazaPosts: newPosts,
        plazaPostsTotal: data.total || 0,
        plazaPostsPage: params.page ?? 1,
        plazaPostsLoading: false,
      });
    } catch {
      set({ plazaPosts: [], plazaPostsTotal: 0, plazaPostsLoading: false });
    }
  },

  setPlazaSelectedTopic: (code) => {
    set({ plazaSelectedTopic: code, plazaPostsPage: 1 });
    get().loadPlazaPosts();
  },

  setPlazaSortBy: (s) => {
    set({ plazaSortBy: s, plazaPostsPage: 1 });
    get().loadPlazaPosts();
  },

  setPlazaKeyword: (kw) => set({ plazaKeyword: kw }),

  setPlazaPostsPage: (page) => {
    set({ plazaPostsPage: page });
  },

  loadPlazaRanking: async () => {
    set({ plazaRankingLoading: true });
    try {
      const [hot, users] = await Promise.all([
        apiGetHotPosts(8).catch(() => ({ items: [] as PlazaPost[] })),
        apiGetActiveUsers(8).catch(() => ({ items: [] as ActiveUser[] })),
      ]);
      set({ plazaHotPosts: hot.items || [], plazaActiveUsers: users.items || [], plazaRankingLoading: false });
    } catch {
      set({ plazaHotPosts: [], plazaActiveUsers: [], plazaRankingLoading: false });
    }
  },

  openCreatePost: () => set({ plazaCreatePostOpen: true }),
  closeCreatePost: () => set({ plazaCreatePostOpen: false }),

  createPlazaPost: async (data) => {
    try {
      await apiCreatePost(data);
      set({ plazaCreatePostOpen: false, plazaPostsPage: 1 });
      await get().loadPlazaPosts();
      return true;
    } catch {
      return false;
    }
  },

  deletePlazaPost: async (postId) => {
    try {
      await apiDeletePost(postId);
      set({ plazaPostDetail: null });
      await get().loadPlazaPosts();
      return true;
    } catch {
      return false;
    }
  },

  openPostDetail: async (postId) => {
    try {
      const post = await apiGetPost(postId);
      set({ plazaPostDetail: post });
      await get().loadPostDetailComments(postId);
      return true;
    } catch {
      return false;
    }
  },

  closePostDetail: () => set({ plazaPostDetail: null, plazaPostDetailComments: [] }),

  loadPostDetailComments: async (postId) => {
    set({ plazaPostDetailCommentsLoading: true });
    try {
      const data = await apiListComments(postId, { page: 1, page_size: 100 });
      set({ plazaPostDetailComments: data.items || [], plazaPostDetailCommentsLoading: false });
    } catch {
      set({ plazaPostDetailComments: [], plazaPostDetailCommentsLoading: false });
    }
  },

  createPlazaComment: async (postId, data) => {
    try {
      await apiCreateComment(postId, data);
      // 刷新详情贴 + 评论 + 列表中 comment_count（通过重新load整条详情）
      const post = await apiGetPost(postId);
      set({ plazaPostDetail: post });
      await get().loadPostDetailComments(postId);
      await get().loadPlazaPosts();
      return true;
    } catch {
      return false;
    }
  },

  togglePlazaLike: async (target_type, target_id) => {
    try {
      const r = await apiToggleLike(target_type, target_id);
      // 更新内存中对应记录的计数
      if (target_type === 'post') {
        const posts = get().plazaPosts.map((p) =>
          p.id === target_id
            ? { ...p, is_liked: r.liked, like_count: r.like_count }
            : p,
        );
        const detail = get().plazaPostDetail;
        const newDetail = detail && detail.id === target_id
          ? { ...detail, is_liked: r.liked, like_count: r.like_count }
          : detail;
        set({ plazaPosts: posts, plazaPostDetail: newDetail });
      } else {
        // 评论点赞：直接刷新评论
        const currentDetail = get().plazaPostDetail;
        if (currentDetail) {
          await get().loadPostDetailComments(currentDetail.id);
        }
      }
      return true;
    } catch {
      return false;
    }
  },

  togglePlazaFavorite: async (post_id) => {
    try {
      const r = await apiToggleFavorite(post_id);
      const posts = get().plazaPosts.map((p) =>
        p.id === post_id
          ? { ...p, is_favorited: r.favorited, favorite_count: r.favorite_count }
          : p,
      );
      const detail = get().plazaPostDetail;
      const newDetail = detail && detail.id === post_id
        ? { ...detail, is_favorited: r.favorited, favorite_count: r.favorite_count }
        : detail;
      set({ plazaPosts: posts, plazaPostDetail: newDetail });
      return true;
    } catch {
      return false;
    }
  },
}));
