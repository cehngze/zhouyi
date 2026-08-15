/* ============================================================
   广场社区 API — 话题/帖子/评论/点赞/收藏/排行榜/公告
   ============================================================ */
import apiClient from './client';

/* ========== 类型定义 ========== */

export interface PlazaTopic {
  id: number;
  topic_code: string;
  topic_name: string;
  topic_icon: string;
  description: string;
  sort_order: number;
}

export interface PlazaAnnouncement {
  id: number;
  title: string;
  content: string;
  banner_image: string;
  link_url: string;
  announce_type: 'notice' | 'activity' | 'update';
  created_at?: string;
}

export interface PlazaPost {
  id: number;
  user_id: number;
  author_name: string;
  author_avatar: string;
  topic_code: string;
  engine_type?: string | null;
  title: string;
  content: string;
  content_images: string[];
  attach_record_id?: number | null;
  attach_record_data?: unknown;
  view_count: number;
  like_count: number;
  comment_count: number;
  favorite_count: number;
  is_pinned: boolean;
  is_essence: boolean;
  tags: string[];
  created_at?: string;
  updated_at?: string;
  // 当前用户交互状态
  is_liked?: boolean;
  is_favorited?: boolean;
}

export interface PlazaComment {
  id: number;
  post_id: number;
  user_id: number;
  author_name: string;
  author_avatar: string;
  parent_id: number;   // 0=顶层
  reply_to_user_id?: number | null;
  reply_to_user_name: string;
  content: string;
  like_count: number;
  created_at?: string;
}

export interface PostListResult {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: PlazaPost[];
}

export interface CommentListResult {
  total: number;
  page: number;
  page_size: number;
  items: PlazaComment[];
}

export interface ActiveUser {
  user_id: number;
  username: string;
  avatar: string;
  post_count: number;
  comment_count: number;
  score: number;
}

/* ========== 话题分类 ========== */

export async function listTopics() {
  const r = await apiClient.get<{ topics: PlazaTopic[]; total: number }>('/plaza/topics');
  return r.data;
}

/* ========== 公告 ========== */

export async function listAnnouncements(params?: { announce_type?: string; limit?: number }) {
  const r = await apiClient.get<{ items: PlazaAnnouncement[]; total: number }>('/plaza/announcements', { params });
  return r.data;
}

/* ========== 帖子 CRUD ========== */

export interface ListPostsParams {
  topic_code?: string;
  keyword?: string;
  engine_type?: string;
  sort_by?: 'latest' | 'hot' | 'essence';
  user_id?: number;
  page?: number;
  page_size?: number;
}

export async function listPosts(params: ListPostsParams = {}) {
  const r = await apiClient.get<PostListResult>('/plaza/posts', { params });
  return r.data;
}

export async function getPost(postId: number) {
  const r = await apiClient.get<PlazaPost>(`/plaza/posts/${postId}`);
  return r.data;
}

export interface CreatePostParams {
  topic_code: string;
  title: string;
  content: string;
  engine_type?: string;
  content_images?: string[];
  attach_record_id?: number;
  attach_record_data?: Record<string, unknown>;
  tags?: string[];
  author_name_override?: string;
}

export async function createPost(data: CreatePostParams) {
  const r = await apiClient.post<{ message: string; post: PlazaPost }>('/plaza/posts', data);
  return r.data;
}

export async function deletePost(postId: number) {
  const r = await apiClient.delete<{ message: string }>(`/plaza/posts/${postId}`);
  return r.data;
}

/* ========== 评论 ========== */

export async function listComments(postId: number, params?: { page?: number; page_size?: number }) {
  const r = await apiClient.get<CommentListResult>(`/plaza/posts/${postId}/comments`, { params });
  return r.data;
}

export interface CreateCommentParams {
  content: string;
  parent_id?: number;
  reply_to_user_id?: number;
  reply_to_user_name?: string;
  author_name_override?: string;
}

export async function createComment(postId: number, data: CreateCommentParams) {
  const r = await apiClient.post<{ message: string; comment: PlazaComment }>(
    `/plaza/posts/${postId}/comments`, data,
  );
  return r.data;
}

export async function deleteComment(commentId: number) {
  const r = await apiClient.delete<{ message: string }>(`/plaza/comments/${commentId}`);
  return r.data;
}

/* ========== 点赞 / 收藏 ========== */

export async function toggleLike(target_type: 'post' | 'comment', target_id: number) {
  const r = await apiClient.post<{ liked: boolean; like_count: number; error?: string }>('/plaza/like', { target_type, target_id });
  return r.data;
}

export async function toggleFavorite(post_id: number) {
  const r = await apiClient.post<{ favorited: boolean; favorite_count: number; error?: string }>('/plaza/favorite', { post_id });
  return r.data;
}

export async function listFavorites(params?: { page?: number; page_size?: number }) {
  const r = await apiClient.get<PostListResult>('/plaza/favorites', { params });
  return r.data;
}

/* ========== 排行榜 ========== */

export async function getHotPosts(limit = 10) {
  const r = await apiClient.get<{ items: PlazaPost[]; total: number }>('/plaza/ranking/hot_posts', { params: { limit } });
  return r.data;
}

export async function getActiveUsers(limit = 10) {
  const r = await apiClient.get<{ items: ActiveUser[]; total: number }>('/plaza/ranking/active_users', { params: { limit } });
  return r.data;
}
