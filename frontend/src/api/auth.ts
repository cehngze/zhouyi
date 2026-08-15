/* ============================================================
   认证 API 客户端 — 登录/注册/资料/密码/权限
   ============================================================ */
import apiClient from './client';
import type { UserState } from '@/types/engine';

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserState;
}

export interface PermissionInfo {
  permission_level: UserState['permission_level'];
  level_label: string;
  permissions: Record<string, boolean>;
  interpretation_level: string;
  subscription_expires: string | null;
  purchased_engines: string[];
}

const TOKEN_KEY = 'zhouyi_token';
const REFRESH_KEY = 'zhouyi_refresh_token';
const USER_KEY = 'zhouyi_user_state';

/* 令牌存储 */
export function saveTokens(access: string, refresh: string) {
  localStorage.setItem(TOKEN_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_KEY);
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

export function saveUserState(user: UserState) {
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function getStoredUserState(): UserState | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserState;
  } catch {
    return null;
  }
}

/* API 调用 */
export async function apiLogin(username: string, password: string): Promise<LoginResponse> {
  const r = await apiClient.post<LoginResponse>('/auth/login', { username, password });
  return r.data;
}

export async function apiRegister(
  username: string,
  password: string,
  email?: string,
  phone?: string,
): Promise<{ message: string; user_id: number }> {
  const r = await apiClient.post('/auth/register', { username, password, email, phone });
  return r.data;
}

export async function apiGetMe(): Promise<UserState> {
  const r = await apiClient.get<UserState>('/auth/me');
  return r.data;
}

export async function apiUpdateProfile(
  email?: string | null,
  phone?: string | null,
): Promise<{ message: string; user: UserState }> {
  const r = await apiClient.put('/auth/profile', { email, phone });
  return r.data;
}

export async function apiChangePassword(
  oldPassword: string,
  newPassword: string,
): Promise<{ message: string }> {
  const r = await apiClient.put('/auth/password', {
    old_password: oldPassword,
    new_password: newPassword,
  });
  return r.data;
}

export async function apiGetPermissions(): Promise<PermissionInfo> {
  const r = await apiClient.get<PermissionInfo>('/auth/permissions');
  return r.data;
}

export async function apiRefreshToken(
  refreshToken: string,
): Promise<{ access_token: string; refresh_token: string; token_type: string }> {
  const r = await apiClient.post('/auth/refresh', { refresh_token: refreshToken });
  return r.data;
}

export async function apiLogout(refreshToken: string): Promise<{ message: string }> {
  const r = await apiClient.post('/auth/logout', { refresh_token: refreshToken });
  return r.data;
}
