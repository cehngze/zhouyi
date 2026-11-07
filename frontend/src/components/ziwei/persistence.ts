import type { Profile } from '@/api/profiles';
import type { DivinationRecord } from '@/api/records';
import type { CastResult } from '@/types/engine';
import type { BirthFormState } from './source/BirthForm';
import { PROVINCES } from './source/lib/cities';

/** 档案日期按其已有公历契约预填；不从未知地点猜测经度。午夜零值不能按真假判断。 */
export function profileToZiweiBirth(profile: Profile): Partial<BirthFormState> {
  const [year = '', month = '', day = ''] = (profile.birth_date || '').split('-');
  const match = /^(\d{1,2}):(\d{2})/.exec(profile.birth_time || '');
  const location = profile.birth_place || '';
  const cities = PROVINCES.flatMap(province => province.cities.map(city => ({ province, city })))
    .filter(({ province, city }) => location.includes(city.name) && (location.includes(province.name) || location === city.name || location === city.name + '市'))
    .sort((a, b) => b.city.name.length - a.city.name.length);
  // 同名地名无法唯一归属时只保留原文，不擅自取第一个城市的经度。
  const selected = cities.length === 1 || (cities[0] && cities[0].city.name.length > cities[1]?.city.name.length) ? cities[0] : undefined;
  return {
    name: profile.name, year, month: month ? String(Number(month)) : '', day: day ? String(Number(day)) : '',
    ...(match ? { clockHour: String(Number(match[1])), clockMinute: String(Number(match[2])), unknownTime: false } : { unknownTime: true }),
    gender: profile.gender === '女' || profile.gender === 'female' ? 'female'
      : profile.gender === '男' || profile.gender === 'male' ? 'male' : '',
    ...(selected ? { province: selected.province.name, city: selected.city.name, longitude: selected.city.longitude } : {}),
  };
}

/** 使用既有记录 API 数据结构；完整保留来源命盘和此次实际提交输入，而非易变表单状态。 */
export function makeZiweiRecord(response: CastResult, submitted: Record<string, unknown>, customerId: number | null, isPublic: boolean): DivinationRecord {
  if (!response.result.source_chart) throw new Error('记录缺少来源命盘');
  return {
    engine_type: 'ziwei', customer_id: customerId, input_data: structuredClone(submitted),
    result_data: structuredClone(response.result), analysis_data: response.analysis,
    report_data: response.report as unknown as Record<string, unknown>,
    tags: customerId != null ? '已排盘' : '', question: '', is_public: isPublic ? 1 : 0,
  };
}
