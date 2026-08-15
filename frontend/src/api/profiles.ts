/* ============================================================
   人物档案 API — 档案管理中心
   ============================================================ */
import apiClient from './client';

export interface Profile {
  id?: number;
  user_id?: number;
  name: string;
  gender?: string;
  birth_date?: string;
  birth_time?: string;
  birth_place?: string;
  contact?: string;
  notes?: string;
  tags?: string;
  created_at?: string;
}

export interface ProfileListResponse {
  profiles: Profile[];
  total: number;
}

/** 获取档案列表 */
export async function fetchProfiles(params?: { tag?: string; limit?: number; offset?: number })
  : Promise<ProfileListResponse> {
  const r = await apiClient.get<ProfileListResponse>('/profiles', { params });
  return r.data;
}

/** 获取单个档案 */
export async function fetchProfile(id: number): Promise<Profile> {
  const r = await apiClient.get<Profile>(`/profiles/${id}`);
  return r.data;
}

/** 创建档案 */
export async function createProfile(data: Profile): Promise<{ message: string; profile_id: number }> {
  const r = await apiClient.post<{ message: string; profile_id: number }>('/profiles', data);
  return r.data;
}

/** 更新档案 */
export async function updateProfile(id: number, data: Partial<Profile>): Promise<{ message: string }> {
  const r = await apiClient.put<{ message: string }>(`/profiles/${id}`, data);
  return r.data;
}

/** 删除档案 */
export async function deleteProfile(id: number): Promise<{ message: string }> {
  const r = await apiClient.delete<{ message: string }>(`/profiles/${id}`);
  return r.data;
}

/** 搜索档案 */
export async function searchProfiles(keyword: string, tag?: string): Promise<ProfileListResponse> {
  const r = await apiClient.get<ProfileListResponse>('/profiles/search', { params: { keyword, tag } });
  return r.data;
}

/** 名人库（公开共享档案，无需登录） */
export async function fetchFamousProfiles(params?: {
  keyword?: string;
  school?: string;
}): Promise<ProfileListResponse> {
  const r = await apiClient.get<ProfileListResponse>('/profiles/famous', { params });
  return r.data;
}
