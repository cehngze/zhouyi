/* ============================================================
   排盘记录 API — 排盘历史管理
   ============================================================ */
import apiClient from './client';

export interface DivinationRecord {
  id?: number;
  user_id?: number;
  customer_id?: number | null;
  engine_type: string;
  input_data: Record<string, unknown>;
  result_data?: Record<string, unknown> | null;
  analysis_data?: Record<string, unknown> | null;
  report_data?: Record<string, unknown> | null;
  question?: string;
  tags?: string;
  is_favorite?: number;
  is_public?: number;
  author_name?: string;
  feedback?: string;
  created_at?: string;
}

export interface RecordListResponse {
  records: DivinationRecord[];
  total: number;
}

/** 获取排盘记录列表 */
export async function fetchRecords(params?: {
  engine_type?: string;
  customer_id?: number;
  limit?: number;
  offset?: number;
}): Promise<RecordListResponse> {
  const r = await apiClient.get<RecordListResponse>('/records', { params });
  return r.data;
}

/** 保存排盘记录 */
export async function saveRecord(data: DivinationRecord): Promise<{ message: string; record_id: number }> {
  const r = await apiClient.post<{ message: string; record_id: number }>('/records', data);
  return r.data;
}

/** 删除排盘记录 */
export async function deleteRecord(id: number): Promise<{ message: string }> {
  const r = await apiClient.delete<{ message: string }>(`/records/${id}`);
  return r.data;
}

/** 搜索排盘记录 */
export async function searchRecords(keyword: string, engine_type?: string): Promise<RecordListResponse> {
  const r = await apiClient.get<RecordListResponse>('/records/search', { params: { keyword, engine_type } });
  return r.data;
}

/** 云案例公开列表 */
export async function fetchPublicCases(params?: {
  engine_type?: string;
  keyword?: string;
  limit?: number;
  offset?: number;
}): Promise<RecordListResponse> {
  const r = await apiClient.get<RecordListResponse>('/records/public', { params });
  return r.data;
}

/** 分享 / 取消分享（作者本人） */
export async function setRecordPublic(id: number, isPublic: boolean): Promise<{ message: string }> {
  const r = await apiClient.put(`/records/${id}/public`, { is_public: isPublic });
  return r.data;
}
