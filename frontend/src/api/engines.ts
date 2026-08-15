/* ============================================================
   引擎相关 API
   ============================================================ */
import apiClient from './client';
import type { EngineListResponse, CastRequest, CastResult } from '@/types/engine';

/** 获取所有引擎列表 */
export async function fetchEngines(): Promise<EngineListResponse> {
  const { data } = await apiClient.get<EngineListResponse>('/engines');
  return data;
}

/** 获取单个引擎详情 */
export async function fetchEngine(engineId: string) {
  const { data } = await apiClient.get(`/engines/${engineId}`);
  return data;
}

/** 执行排盘 */
export async function castEngine(
  engineId: string,
  request: Omit<CastRequest, 'engine_id'>
): Promise<CastResult> {
  const { data } = await apiClient.post<CastResult>(
    `/engines/${engineId}/cast`,
    { engine_id: engineId, ...request }
  );
  return data;
}
