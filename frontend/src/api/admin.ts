/* ============================================================
   管理后台 API — 统计 / 用户管理
   ============================================================ */
import apiClient from './client';
import type { UserState } from '@/types/engine';

export interface AdminUserStats {
  total_users: number;
  level_distribution: Record<string, number>;
  today_new_users: number;
  active_users_30d: number;
}

export interface AdminPaymentStats {
  total_users: number;
  paid_users: number;
  conversion_rate: number;
  total_revenue: number;
}

export interface AdminUser extends UserState {
  created_at?: string | null;
}

export interface AdminUserList {
  users: AdminUser[];
  total: number;
}

export async function apiGetUserStats(): Promise<AdminUserStats> {
  const r = await apiClient.get<AdminUserStats>('/admin/stats/users');
  return r.data;
}

export async function apiGetEngineUsage(): Promise<Record<string, number>> {
  const r = await apiClient.get<Record<string, number>>('/admin/stats/engines');
  return r.data;
}

export async function apiGetPaymentStats(): Promise<AdminPaymentStats> {
  const r = await apiClient.get<AdminPaymentStats>('/admin/stats/payments');
  return r.data;
}

export async function apiListUsers(params?: {
  keyword?: string;
  limit?: number;
  offset?: number;
}): Promise<AdminUserList> {
  const r = await apiClient.get<AdminUserList>('/admin/users', { params });
  return r.data;
}

export async function apiSetUserRole(
  userId: number,
  permissionLevel: string,
): Promise<{ success: boolean; message?: string; user?: AdminUser }> {
  const r = await apiClient.put(`/admin/users/${userId}/role`, {
    permission_level: permissionLevel,
  });
  return r.data;
}

/* ============ 课堂定价管理 ============ */
export interface PricingItem {
  engine_id: string;
  name: string;
  price: number;
  is_free: number;
  updated_by?: string | null;
  updated_at?: string | null;
}

export async function apiGetPricing(): Promise<{ pricing: PricingItem[] }> {
  const r = await apiClient.get<{ pricing: PricingItem[] }>('/admin/pricing');
  return r.data;
}

export async function apiUpdatePricing(
  engineId: string,
  price: number,
  isFree: boolean,
): Promise<{ success: boolean; message?: string; pricing?: PricingItem }> {
  const r = await apiClient.put(`/admin/pricing/${engineId}`, {
    price,
    is_free: isFree,
  });
  return r.data;
}

/* ============ 内容管理：公告 ============ */
export interface AdminAnnouncement {
  id: number;
  title: string;
  content: string;
  announce_type: string;
  priority: number;
  is_active: number;
}

export async function apiListAnnouncements(): Promise<{ announcements: AdminAnnouncement[] }> {
  const r = await apiClient.get('/admin/content/announcements');
  return r.data;
}

export async function apiCreateAnnouncement(data: Partial<AdminAnnouncement>): Promise<{ success: boolean; message?: string; id?: number }> {
  const r = await apiClient.post('/admin/content/announcements', data);
  return r.data;
}

export async function apiUpdateAnnouncement(id: number, data: Partial<AdminAnnouncement>): Promise<{ success: boolean; message?: string }> {
  const r = await apiClient.put(`/admin/content/announcements/${id}`, data);
  return r.data;
}

export async function apiDeleteAnnouncement(id: number): Promise<{ message: string }> {
  const r = await apiClient.delete(`/admin/content/announcements/${id}`);
  return r.data;
}

/* ============ 内容管理：名人库 ============ */
export interface AdminFamous {
  id?: number;
  name: string;
  gender: string;
  birth_date: string;
  birth_place: string;
  school: string;
  notes: string;
}

export async function apiListFamousAdmin(): Promise<{ famous: AdminFamous[] }> {
  const r = await apiClient.get('/admin/content/famous');
  return r.data;
}

export async function apiCreateFamous(data: AdminFamous): Promise<{ success: boolean; message?: string; id?: number }> {
  const r = await apiClient.post('/admin/content/famous', data);
  return r.data;
}

export async function apiUpdateFamous(id: number, data: AdminFamous): Promise<{ success: boolean; message?: string }> {
  const r = await apiClient.put(`/admin/content/famous/${id}`, data);
  return r.data;
}

export async function apiDeleteFamous(id: number): Promise<{ message: string }> {
  const r = await apiClient.delete(`/admin/content/famous/${id}`);
  return r.data;
}

/* ============ 内容管理：话题 ============ */
export interface AdminTopic {
  topic_code: string;
  topic_name: string;
  topic_icon: string;
  description: string;
  sort_order: number;
  is_active: number;
}

export async function apiListTopicsAdmin(): Promise<{ topics: AdminTopic[] }> {
  const r = await apiClient.get('/admin/content/topics');
  return r.data;
}

export async function apiUpdateTopic(
  code: string,
  data: Partial<Pick<AdminTopic, 'topic_name' | 'topic_icon' | 'description' | 'sort_order' | 'is_active'>> & {
    name?: string;
    icon?: string;
  },
): Promise<{ success: boolean; message?: string }> {
  const r = await apiClient.put(`/admin/content/topics/${code}`, data);
  return r.data;
}

/* ============ 媒体课程（视频/音频/电子书/图片） ============ */
export interface MediaPart {
  kind: 'video' | 'audio' | 'image' | 'text' | 'html';
  url?: string;
  content?: string;
  title?: string;
}

export interface MediaCourse {
  id?: number;
  title: string;
  description?: string;
  course_type: 'video' | 'audio' | 'ebook';
  file_url: string;
  cover_url?: string | null;
  price: number;
  is_free: number;
  is_active?: number;
  sort_order?: number;
  parts?: MediaPart[];
  created_at?: string;
}

export async function apiUploadFile(
  file: File,
  kind: string,
): Promise<{ success: boolean; url?: string; message?: string }> {
  const fd = new FormData();
  fd.append('file', file);
  fd.append('kind', kind);
  const r = await apiClient.post('/admin/upload', fd, {
    headers: { 'Content-Type': undefined as unknown as string },
  });
  return r.data;
}

export async function apiListCoursesAdmin(): Promise<{ courses: MediaCourse[] }> {
  const r = await apiClient.get('/admin/content/courses');
  return r.data;
}

export async function apiCreateCourse(data: Partial<MediaCourse>): Promise<{ success: boolean; message?: string; id?: number }> {
  const r = await apiClient.post('/admin/content/courses', data);
  return r.data;
}

export async function apiUpdateCourse(id: number, data: Partial<MediaCourse>): Promise<{ success: boolean; message?: string }> {
  const r = await apiClient.put(`/admin/content/courses/${id}`, data);
  return r.data;
}

export async function apiDeleteCourse(id: number): Promise<{ message: string }> {
  const r = await apiClient.delete(`/admin/content/courses/${id}`);
  return r.data;
}

export async function apiFetchMediaCourses(): Promise<{ courses: MediaCourse[] }> {
  const r = await apiClient.get('/courses');
  return r.data;
}
