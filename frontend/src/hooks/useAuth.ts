/* ============================================================
   认证状态 Hook — 真实 API 调用
   ============================================================ */
import { useCallback } from 'react';
import { useAppStore } from '@/store/appStore';
import type { UserState } from '@/types/engine';
import {
  apiLogin,
  apiRegister,
  apiGetMe,
  saveTokens,
  saveUserState,
  getStoredUserState,
  getAccessToken,
  getRefreshToken,
  apiLogout,
  clearTokens,
} from '@/api/auth';

export function useAuth() {
  const { user, isLoggedIn, setUser, logout: storeLogout } = useAppStore();

  /* 恢复登录态（从 localStorage） */
  const restoreLogin = useCallback(() => {
    const token = getAccessToken();
    const stored = getStoredUserState();
    if (token && stored) {
      setUser(stored);
      // 后台静默刷新用户信息（token 过期则 401 清除）
      apiGetMe()
        .then((u) => {
          saveUserState(u);
          setUser(u);
        })
        .catch(() => {
          // token 无效，清除登录态
          clearTokens();
          setUser(null);
        });
    }
  }, [setUser]);

  /* 登录 */
  const login = useCallback(
    async (username: string, password: string): Promise<{ success: boolean; error?: string }> => {
      try {
        const result = await apiLogin(username, password);
        saveTokens(result.access_token, result.refresh_token);
        saveUserState(result.user);
        setUser(result.user);
        return { success: true };
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          '登录失败';
        return { success: false, error: msg };
      }
    },
    [setUser],
  );

  /* 注册 */
  const register = useCallback(
    async (
      username: string,
      password: string,
      email?: string,
      phone?: string,
    ): Promise<{ success: boolean; error?: string }> => {
      try {
        await apiRegister(username, password, email, phone);
        // 注册成功后自动登录
        return login(username, password);
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          '注册失败';
        return { success: false, error: msg };
      }
    },
    [login],
  );

  /* 登出 */
  const logout = useCallback(() => {
    const refresh = getRefreshToken();
    if (refresh) {
      // 尽力通知后端吊销 refresh token，失败不影响本地退出
      apiLogout(refresh).catch(() => undefined);
    }
    clearTokens();
    storeLogout();
  }, [storeLogout]);

  return { user, isLoggedIn, restoreLogin, login, register, logout };
}
