/* ============================================================
   TypeScript 类型定义 — 术数引擎
   ============================================================ */

/** 输入字段定义 */
export interface InputField {
  name: string;
  type: 'str' | 'string' | 'int' | 'date' | 'enum' | 'list';
  required: boolean;
  description?: string;
  label?: string;
  default?: string | number;
  options?: string[];
  options_labels?: Record<string, string>;
}

/** 输入 Schema */
export interface InputSchema {
  fields: InputField[];
}

/** 术数板块分类 */
export type EngineSection = 'mingli' | 'fengshui' | 'yuce';

/** 引擎元信息 */
export interface Engine {
  id: string;
  name: string;
  priority: string;
  input_schema: InputSchema;
  section: EngineSection;
  icon: string;
}

/** 排盘请求 */
export interface CastRequest {
  engine_id: string;
  input_data: Record<string, unknown>;
  question_type?: string;
  permission_level?: string;
}

/** 排盘报告 section 项 */
export interface ReportSection {
  title: string;
  content: string;
  level?: string;
}

/** 排盘报告 */
export interface CastReport {
  title: string;
  content: string;
  sections: ReportSection[];
  permission_level: string;
}

/** 排盘结果 */
export interface CastResult {
  analysis?: Record<string, unknown>;
  engine_id: string;
  engine_name: string;
  result: Record<string, unknown>;
  chart: Record<string, unknown>;
  report: CastReport;
}

/** 引擎列表 API 响应 */
export interface EngineListResponse {
  engines: Engine[];
}

/** 用户状态（对齐后端 User 模型） */
export interface UserState {
  id: number;
  username: string;
  email: string | null;
  phone: string | null;
  permission_level: 'free' | 'paid' | 'master' | 'admin' | 'super_admin';
  subscription_expires: string | null;
  purchased_engines: string[];
}

/** 权限等级标签映射 */
export const PERM_LABELS: Record<UserState['permission_level'], string> = {
  free: '免费用户',
  paid: '付费会员',
  master: '命理师',
  admin: '管理员',
  super_admin: '超级管理员',
};

/** 导航 Tab */
export type NavTab = 'home' | 'classroom' | 'divination' | 'plaza' | 'usercenter' | 'admin';

/** 术数板块 */
export const SECTION_MAP: Record<EngineSection, string[]> = {
  mingli:   ['bazi', 'ziwei', 'qimen', 'number', 'name', 'face_palm'],
  fengshui: ['fengshui'],
  yuce:     ['zhouyi', 'liuyao', 'daliuren', 'xiaoliuren', 'meihua'],
};

/** 引擎图标映射（对应 Icon 组件的名称键） */
export const ENGINE_ICONS: Record<string, string> = {
  zhouyi: 'zhouyi', bazi: 'bazi', ziwei: 'ziwei', qimen: 'qimen',
  number: 'number', name: 'name', face_palm: 'face_palm', fengshui: 'fengshui',
  liuyao: 'liuyao', daliuren: 'daliuren', xiaoliuren: 'xiaoliuren', meihua: 'meihua',
};

/** 优先级颜色映射 */
export const PRIORITY_COLORS: Record<string, string> = {
  'P0': '#C8983A',
  'P1': '#6B3FA0',
  'P2': '#2EAA6F',
};
