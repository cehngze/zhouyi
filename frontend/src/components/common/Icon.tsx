/* ============================================================
   统一线性图标库（内联 SVG · currentColor 继承主题色 · 零依赖）
   设计风格：1.6px 圆角描边、克制、与紫色主题协调
   用法：<Icon name="bazi" size={28} />
   ============================================================ */
import type { CSSProperties, ReactNode } from 'react';

export type IconProps = {
  name: string;
  size?: number;
  strokeWidth?: number;
  color?: string;
  className?: string;
  style?: CSSProperties;
  title?: string;
};

/* 每个图标内部 SVG 内容（基于 24×24 视图） */
const ICONS: Record<string, ReactNode> = {
  /* ---------------- 12 个术数引擎 ---------------- */
  // 周易占卜 — 太极
  zhouyi: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 3 A9 9 0 0 1 12 21 A4.5 4.5 0 0 1 12 12 A4.5 4.5 0 0 0 12 3 Z" />
      <circle cx="12" cy="7.5" r="1.3" fill="currentColor" stroke="none" />
      <circle cx="12" cy="16.5" r="1.3" fill="currentColor" stroke="none" />
    </>
  ),
  // 四柱八字 — 四柱
  bazi: (
    <>
      <path d="M5 5 V19 M9.3 5 V19 M14.7 5 V19 M19 5 V19" />
      <path d="M5 19 H19" />
      <path d="M5 5 H9.3 M14.7 5 H19" opacity="0.5" />
    </>
  ),
  // 六爻预测 — 六爻卦线
  liuyao: (
    <>
      <path d="M5 4 H19" />
      <path d="M5 8 H11 M13 8 H19" />
      <path d="M5 12 H19" />
      <path d="M5 16 H11 M13 16 H19" />
      <path d="M5 20 H19" />
    </>
  ),
  // 小六壬 — 骰子
  xiaoliuren: (
    <>
      <rect x="5" y="5" width="14" height="14" rx="3.5" />
      <circle cx="9" cy="9" r="1.1" fill="currentColor" stroke="none" />
      <circle cx="15" cy="9" r="1.1" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1.1" fill="currentColor" stroke="none" />
      <circle cx="9" cy="15" r="1.1" fill="currentColor" stroke="none" />
      <circle cx="15" cy="15" r="1.1" fill="currentColor" stroke="none" />
    </>
  ),
  // 梅花易数 — 梅花
  meihua: (
    <>
      <circle cx="12" cy="7.5" r="2.6" />
      <circle cx="16" cy="10.5" r="2.6" />
      <circle cx="14.5" cy="15.5" r="2.6" />
      <circle cx="9.5" cy="15.5" r="2.6" />
      <circle cx="8" cy="10.5" r="2.6" />
      <circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none" />
    </>
  ),
  // 紫微斗数 — 星
  ziwei: (
    <path d="M12 3 l2.5 5.2 5.6 0.8 -4.05 3.95 0.95 5.55 -4.05 -2.1 -4.05 2.1 0.95 -5.55 -4.05 -3.95 5.6 -0.8 Z" />
  ),
  // 奇门遁甲 — 罗盘
  qimen: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 4 L14 12 L12 20 L10 12 Z" />
      <path d="M4 12 L12 10 L20 12 L12 14 Z" />
      <circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none" />
    </>
  ),
  // 数字能量 — 计数（正字）
  number: (
    <>
      <path d="M6 5 V18 M9.5 5 V18 M13 5 V18 M16.5 5 V18" />
      <path d="M4 18 L18.5 5" />
    </>
  ),
  // 姓名解析 — 签名笔
  name: (
    <>
      <path d="M3.5 20 H20" />
      <path d="M5 18 L14.5 8.5" />
      <path d="M13 6.5 L17 10.5" />
      <path d="M14.5 8.5 L18 5 L19.5 6.5 L16 10" />
    </>
  ),
  // 大六壬 — 水波
  daliuren: (
    <>
      <path d="M3 7 q3 -3 6 0 t6 0 t6 0" />
      <path d="M3 12 q3 -3 6 0 t6 0 t6 0" />
      <path d="M3 17 q3 -3 6 0 t6 0 t6 0" />
    </>
  ),
  // 面相手相 — 手
  face_palm: (
    <path d="M7 11 V7.5 a1.1 1.1 0 0 1 2.2 0 V11 M10.2 11 V6.5 a1.1 1.1 0 0 1 2.2 0 V11 M13.4 11 V7.5 a1.1 1.1 0 0 1 2.2 0 V13 a5 5 0 0 1 -5 5 h-2 a5 5 0 0 1 -5 -5 V11 a1.1 1.1 0 0 1 2.2 0" />
  ),
  // 风水预测 — 宅 + 水
  fengshui: (
    <>
      <path d="M4 11 L12 5 L20 11" />
      <path d="M6.5 10.5 V19 H17.5 V10.5" />
      <path d="M10.5 19 V14 H13.5 V19" />
      <path d="M3 21 q3 -2 6 0 t6 0 t6 0" opacity="0.7" />
    </>
  ),

  /* ---------------- 导航 / 板块 ---------------- */
  // 首页
  home: (
    <>
      <path d="M4 11 L12 4 L20 11" />
      <path d="M6 10 V20 H18 V10" />
    </>
  ),
  // 课堂 — 学位帽
  classroom: (
    <>
      <path d="M3 9 L12 5 L21 9 L12 13 Z" />
      <path d="M7 11 V16 C7 17.3 17 17.3 17 16 V11" />
      <path d="M21 9 V13" />
    </>
  ),
  // 术数 — 三枚铜钱
  divination: (
    <>
      <circle cx="12" cy="6.5" r="2.6" />
      <circle cx="7.5" cy="14.5" r="2.6" />
      <circle cx="16.5" cy="14.5" r="2.6" />
      <path d="M12 5.4 V7.6 M10.9 6.5 H13.1" opacity="0.6" />
      <path d="M7.5 13.4 V15.6 M6.4 14.5 H8.6" opacity="0.6" />
      <path d="M16.5 13.4 V15.6 M15.4 14.5 H17.6" opacity="0.6" />
    </>
  ),
  // 广场 — 对话气泡
  plaza: (
    <>
      <path d="M3.5 5.5 H14.5 V13 H8 L5 16 V13 H3.5 Z" />
      <path d="M10 9 H20.5 V16.5 H14 L11 19.5 V16.5 H10 Z" opacity="0.85" />
    </>
  ),
  // 网格
  grid: (
    <>
      <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
    </>
  ),

  /* ---------------- 通用功能 ---------------- */
  search: (
    <>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M16 16 L21 21" />
    </>
  ),
  bell: (
    <>
      <path d="M6 9.5 A6 6 0 0 1 18 9.5 C18 13 16.5 14.5 14.5 15.5 V17.5 H9.5 V15.5 C7.5 14.5 6 13 6 9.5 Z" />
      <path d="M10 20 a2 2 0 0 0 4 0" />
      <path d="M12 3.5 V5" />
    </>
  ),
  user: (
    <>
      <circle cx="12" cy="8" r="3.6" />
      <path d="M5 20 a7 7 0 0 1 14 0" />
    </>
  ),
  users: (
    <>
      <circle cx="9" cy="8.5" r="2.8" />
      <path d="M3.5 20 a5.5 5.5 0 0 1 11 0" />
      <circle cx="16.5" cy="9.5" r="2.4" />
      <path d="M14 20 a5 5 0 0 1 7 -3" />
    </>
  ),
  shield: (
    <>
      <path d="M12 3 L19 6 V11 C19 15 16 18 12 20 C8 18 5 15 5 11 V6 Z" />
    </>
  ),
  bolt: (
    <path d="M13 3 L5 13 H11 L9 21 L19 9 H13 Z" />
  ),
  logout: (
    <>
      <path d="M14 4 H6.5 A1.5 1.5 0 0 0 5 5.5 V18.5 A1.5 1.5 0 0 0 6.5 20 H14" />
      <path d="M14 12 H20" />
      <path d="M17 9 L20 12 L17 15" />
    </>
  ),
  plus: (
    <path d="M12 5 V19 M5 12 H19" />
  ),
  edit: (
    <>
      <path d="M4 20 L4 16 L15 5 L19 9 L8 20 Z" />
      <path d="M13.5 6.5 L17.5 10.5" />
    </>
  ),
  trash: (
    <>
      <path d="M5 7 H19" />
      <path d="M9 7 V4.5 H15 V7" />
      <path d="M6.5 7 L7.5 19 H16.5 L17.5 7" />
      <path d="M10 11 V16 M14 11 V16" />
    </>
  ),
  list: (
    <>
      <path d="M9 5 H20 M9 12 H20 M9 19 H20" />
      <circle cx="4.5" cy="5" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="12" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="19" r="1.2" fill="currentColor" stroke="none" />
    </>
  ),
  calendar: (
    <>
      <rect x="4.5" y="5" width="15" height="15" rx="2" />
      <path d="M4.5 9.5 H19.5" />
      <path d="M8 3.5 V6 M16 3.5 V6" />
    </>
  ),
  star: (
    <path d="M12 3 l2.5 5.2 5.6 0.8 -4.05 3.95 0.95 5.55 -4.05 -2.1 -4.05 2.1 0.95 -5.55 -4.05 -3.95 5.6 -0.8 Z" />
  ),
  close: (
    <path d="M6 6 L18 18 M18 6 L6 18" />
  ),
  chevronRight: (
    <path d="M9 5 L16 12 L9 19" />
  ),
  menu: (
    <path d="M4 7 H20 M4 12 H20 M4 17 H20" />
  ),
  message: (
    <>
      <path d="M4 5 H20 V15 H10 L6 19 V15 H4 Z" />
    </>
  ),
  heart: (
    <path d="M12 20 C4.5 14.5 4 8 7.8 6.3 C10 5.2 12 7 12 8 C12 7 14 5.2 16.2 6.3 C20 8 19.5 14.5 12 20 Z" />
  ),
  bookmark: (
    <path d="M7 4 H17 V20 L12 16.5 L7 20 Z" />
  ),
  gear: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M12 3 V5 M12 19 V21 M3 12 H5 M19 12 H21 M5.6 5.6 L7 7 M17 17 L18.4 18.4 M5.6 18.4 L7 17 M17 7 L18.4 5.6" />
    </>
  ),
  refresh: (
    <>
      <path d="M20 12 A8 8 0 1 1 12 4" />
      <path d="M12 4 L15 7 L9 7" />
    </>
  ),
  arrowRight: (
    <path d="M5 12 H19 M14 7 L19 12 L14 17" />
  ),
  compass: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 12 L15.5 7.5 L12 12 L8.5 16.5 Z" />
      <circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none" />
    </>
  ),
  send: (
    <>
      <path d="M21 3 L3 11 L10 13 L12 20 Z" />
      <path d="M21 3 L10 13" />
    </>
  ),
  book: (
    <>
      <path d="M12 6 C10 4 6 4 4 5 V18 C6 17 10 17 12 19 C14 17 18 17 20 18 V5 C18 4 14 4 12 6 Z" />
      <path d="M12 6 V19" />
    </>
  ),
  sparkles: (
    <>
      <path d="M12 4 L13.4 9 L18 10.4 L13.4 11.8 L12 17 L10.6 11.8 L6 10.4 L10.6 9 Z" />
      <path d="M6 4 L6.7 6.6 L9 7.3 L6.7 8 L6 10.6 L5.3 8 L3 7.3 L5.3 6.6 Z" opacity="0.8" />
    </>
  ),

  /* ---------------- 状态 / 反馈 ---------------- */
  check: <path d="M4.5 12.5 L9.5 17.5 L19.5 6.5" />,
  checkCircle: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M8 12.5 L11 15.5 L16 9.5" />
    </>
  ),
  cross: <path d="M6 6 L18 18 M18 6 L6 18" />,
  crossCircle: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M9 9 L15 15 M15 9 L9 15" />
    </>
  ),
  alert: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 8 V13.5" />
      <circle cx="12" cy="16.2" r="1" fill="currentColor" stroke="none" />
    </>
  ),

  /* ---------------- 媒体 / 内容类型 ---------------- */
  video: (
    <>
      <rect x="3" y="5.5" width="18" height="13" rx="2.5" />
      <path d="M10.5 9.5 L15 12 L10.5 14.5 Z" />
    </>
  ),
  audio: (
    <>
      <path d="M4.5 14.5 V11 a2.5 2.5 0 0 1 5 0 V14.5" />
      <path d="M14.5 14.5 V11 a2.5 2.5 0 0 1 5 0 V14.5" />
      <path d="M4.5 14.5 H9.5 V17 a2.5 2.5 0 0 1 -5 0 Z" />
      <path d="M14.5 14.5 H19.5 V17 a2.5 2.5 0 0 1 -5 0 Z" />
    </>
  ),
  image: (
    <>
      <rect x="3.5" y="4.5" width="17" height="15" rx="2.5" />
      <circle cx="9" cy="10" r="1.5" />
      <path d="M4 17.5 L9.5 12 L13.5 15.5 L16.5 13 L20 16" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="10.5" width="14" height="9.5" rx="2" />
      <path d="M8.5 10.5 V8 a3.5 3.5 0 0 1 7 0 V10.5" />
    </>
  ),
  pin: (
    <>
      <path d="M12 21 C12 21 5.5 15 5.5 10.5 A6.5 6.5 0 0 1 18.5 10.5 C18.5 15 12 21 12 21 Z" />
      <circle cx="12" cy="10.5" r="2.3" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 7 V12 L15.5 14" />
    </>
  ),
  chart: (
    <>
      <path d="M4 20 H20" />
      <path d="M7.5 20 V13" />
      <path d="M12 20 V8" />
      <path d="M16.5 20 V11" />
    </>
  ),
  trophy: (
    <>
      <path d="M8 4 H16 V10 A4 4 0 0 1 8 10 Z" />
      <path d="M8 6 H5.5 A2.5 2.5 0 0 0 8 10" />
      <path d="M16 6 H18.5 A2.5 2.5 0 0 1 16 10" />
      <path d="M12 14 V17.5" />
      <path d="M8.5 20 H15.5" />
    </>
  ),
  fire: (
    <path d="M12 21 C8 21 5.5 18 5.5 14.5 C5.5 11 8 8.5 11 5 C11.5 8 13 9 14.5 10.5 C16 12 18 13 18 15.5 C18 18.5 15.5 21 12 21 Z" />
  ),
  eye: (
    <>
      <path d="M2.5 12 C5.5 6.5 18.5 6.5 21.5 12 C18.5 17.5 5.5 17.5 2.5 12 Z" />
      <circle cx="12" cy="12" r="2.8" />
    </>
  ),
  download: (
    <>
      <path d="M12 4 V15" />
      <path d="M8 11 L12 15 L16 11" />
      <path d="M5 19 H19" />
    </>
  ),
  filter: <path d="M4 6 H20 L14.5 12.5 V19 L9.5 16.5 V12.5 Z" />,
  more: (
    <>
      <circle cx="6" cy="12" r="1.3" fill="currentColor" stroke="none" />
      <circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none" />
      <circle cx="18" cy="12" r="1.3" fill="currentColor" stroke="none" />
    </>
  ),
  crown: <path d="M4 17 L5.5 7 L9.5 11 L12 6 L14.5 11 L18.5 7 L20 17 Z" />,
  phone: (
    <path d="M6.5 3.5 H10 L11.2 7 L9.4 8.6 A8.4 8.4 0 0 0 15.4 14.6 L17 12.8 L20.5 14 V17.5 A1.6 1.6 0 0 1 18.9 19.1 C11.2 18.7 5.3 12.8 4.9 5.1 A1.6 1.6 0 0 1 6.5 3.5 Z" />
  ),
  coin: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 8 V16 M14.5 9.8 C14 9 13 8.5 12 8.5 C10.3 8.5 9.5 9.6 9.5 12 C9.5 14.4 10.3 15.5 12 15.5 C13 15.5 14 15 14.5 14.2" />
    </>
  ),
};

export default function Icon({
  name,
  size = 20,
  strokeWidth = 1.7,
  color,
  className,
  style,
  title,
}: IconProps) {
  const node = ICONS[name];
  if (!node) return null;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke={color ?? 'currentColor'}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      style={{ display: 'inline-block', flexShrink: 0, verticalAlign: 'middle', ...style }}
      aria-hidden={title ? undefined : true}
      role={title ? 'img' : undefined}
      aria-label={title}
    >
      {title ? <title>{title}</title> : null}
      {node}
    </svg>
  );
}
