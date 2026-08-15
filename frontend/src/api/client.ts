/* ============================================================
   Axios 客户端 — API 调用层
   ============================================================ */
import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

/* 请求拦截器：自动附加 JWT Token */
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('zhouyi_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/* 响应拦截器：统一错误处理 */
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('zhouyi_token');
      localStorage.removeItem('zhouyi_refresh_token');
      localStorage.removeItem('zhouyi_user_state');
    }
    return Promise.reject(error);
  }
);

export default apiClient;
