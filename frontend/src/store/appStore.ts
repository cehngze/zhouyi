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
import type { LearningEngine, Course } from '@/api/learning';
import {
  listEngines as apiListEngines,
  getEngineCourses as apiGetEngineCourses,
  markLessonComplete as apiMarkComplete,
  markLessonIncomplete as apiMarkIncomplete,
  updateProgress as apiUpdateProgress,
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

  /* -- 课堂模块（天玑课堂） -- */
  classroomEngines: LearningEngine[];
  classroomEnginesLoading: boolean;
  classroomSection: '全部' | '命理术数' | '风水阳宅' | '周易预测';
  selectedClassroomEngine: LearningEngine | null;
  selectedEngineCourses: Course[];
  engineCoursesLoading: boolean;
  engineCoursesError: 'login' | 'paid' | 'error' | null;
  openLesson: { engine_id: string; course_id: string; lesson_id: string } | null;
  loadClassroomEngines: () => Promise<void>;
  setClassroomSection: (s: '全部' | '命理术数' | '风水阳宅' | '周易预测') => void;
  getFilteredClassroomEngines: () => LearningEngine[];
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
  { id: 'zhouyi', name: '周易占卜', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: '☯' },
  { id: 'bazi', name: '四柱八字', priority: 'P0', input_schema: { fields: [] }, section: 'mingli', icon: '🎂' },
  { id: 'liuyao', name: '六爻预测', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: '🔮' },
  { id: 'xiaoliuren', name: '小六壬', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: '🎲' },
  { id: 'meihua', name: '梅花易数', priority: 'P0', input_schema: { fields: [] }, section: 'yuce', icon: '🌸' },
  { id: 'ziwei', name: '紫微斗数', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: '⭐' },
  { id: 'qimen', name: '奇门遁甲', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: '🧭' },
  { id: 'number', name: '数字能量', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: '🔢' },
  { id: 'name', name: '姓名解析', priority: 'P1', input_schema: { fields: [] }, section: 'mingli', icon: '📝' },
  { id: 'daliuren', name: '大六壬', priority: 'P1', input_schema: { fields: [] }, section: 'yuce', icon: '🌊' },
  { id: 'face_palm', name: '面相手相', priority: 'P2', input_schema: { fields: [] }, section: 'mingli', icon: '🖐' },
  { id: 'fengshui', name: '风水预测', priority: 'P2', input_schema: { fields: [] }, section: 'fengshui', icon: '🏠' },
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
          icon: ENGINE_ICONS[e.id] || '🔮',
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

  /* -- 课堂模块（天玑课堂） -- */
  classroomEngines: [],
  classroomEnginesLoading: false,
  classroomSection: '全部',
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

  setClassroomSection: (section) => set({ classroomSection: section }),

  getFilteredClassroomEngines: () => {
    const { classroomEngines, classroomSection } = get();
    if (classroomSection === '全部') return classroomEngines;
    return classroomEngines.filter((e) => e.section === classroomSection);
  },

  openClassroomEngine: async (engine) => {
    set({ selectedClassroomEngine: engine, engineCoursesLoading: true, engineCoursesError: null });
    try {
      const data = await apiGetEngineCourses(engine.engine_id);
      set({ selectedEngineCourses: data.courses || [], engineCoursesLoading: false, engineCoursesError: null });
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
        if (get().plazaPostDetail) {
          await get().loadPostDetailComments(get().plazaPostDetail.id);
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
