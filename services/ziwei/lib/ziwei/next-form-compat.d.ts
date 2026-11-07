// 来源 share.ts 只有类型导入依赖 Next 的组件别名；保留原始函数，不把 React/Next 引入计算服务。
// 字段逐项对应来源 BirthForm.tsx 的公开 BirthFormState，运行时不会生成这个模块。
declare module '@/components/BirthForm' {
  export interface BirthFormState {
    name: string;
    year: string;
    month: string;
    day: string;
    clockHour: string;
    clockMinute: string;
    unknownTime: boolean;
    province: string;
    city: string;
    longitude: number;
    gender: 'male' | 'female';
  }
}
