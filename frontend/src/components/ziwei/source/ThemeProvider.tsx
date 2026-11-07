// 来源组件只读取主题；不修改周易全站 document 或用户主题。
export function useTheme(): { theme: 'light' | 'dark'; toggle: () => void } { return { theme: 'light', toggle: () => {} }; }
