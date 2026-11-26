import assert from 'node:assert/strict';
import { calculate } from '../../server';

// 取自真实公历出生盘。正反例都已成立格局，差别是相应宫位中是否存在生年四化。
type PatternName = '府相朝垣' | '阳梁昌禄' | '杀破狼' | '机月同梁';
const bonuses: Record<PatternName, string> = {
  府相朝垣: '命宫见禄',
  阳梁昌禄: '再会化科',
  杀破狼: '三方有化禄或化权（动得有力）',
  机月同梁: '再会化科',
};

interface Sample {
  birth: [number, number, number, number];
  pattern: PatternName;
  facts: string[];
}

const samples: Sample[] = [
  { birth: [1990, 1, 1, 5], pattern: '府相朝垣', facts: ['命宫/武曲化禄'] },
  { birth: [1990, 1, 1, 7], pattern: '府相朝垣', facts: ['命宫/禄存'] },
  { birth: [1990, 1, 1, 0], pattern: '府相朝垣', facts: [] },
  { birth: [1990, 1, 27, 2], pattern: '阳梁昌禄', facts: ['财帛/太阴化科'] },
  { birth: [1990, 1, 27, 10], pattern: '阳梁昌禄', facts: [] },
  { birth: [1993, 2, 3, 3], pattern: '杀破狼', facts: ['财帛/破军化禄'] },
  { birth: [1990, 1, 3, 5], pattern: '杀破狼', facts: ['财帛/贪狼化权'] },
  { birth: [1990, 2, 1, 2], pattern: '杀破狼', facts: [] },
  { birth: [1990, 1, 2, 5], pattern: '机月同梁', facts: ['财帛/天梁化科'] },
  { birth: [1992, 2, 3, 3], pattern: '机月同梁', facts: [] },
];

for (const sample of samples) {
  const [year, month, day, hour] = sample.birth;
  const chart = calculate({
    source_birth: { year, month, day, hour, gender: 'male' },
    school_config: { brightnessSchool: 'XD2', leapMonth: 'split' },
  });
  const result = chart.detectedPatterns.find(p => p.name === sample.pattern);
  const label = `${sample.pattern} ${sample.birth.join('-')}`;
  assert.ok(result, label + ' 格局应成立');

  // 使用命、财、官、迁的实际宫名核对证据，与识别器按地支偏移取宫的实现独立。
  const mingOnly = sample.pattern === '府相朝垣';
  const palaces = mingOnly ? ['命宫'] : ['命宫', '财帛', '官禄', '迁移'];
  const marks = mingOnly ? ['禄'] : sample.pattern === '杀破狼' ? ['禄', '权'] : ['科'];
  const facts: string[] = [];
  for (const palace of chart.palaces.filter(p => palaces.includes(p.name))) {
    for (const star of palace.stars) {
      if (star.siHua && marks.includes(star.siHua)) facts.push(`${palace.name}/${star.name}化${star.siHua}`);
      if (mingOnly && star.name === '禄存') facts.push('命宫/禄存');
    }
  }
  assert.deepEqual(facts.sort(), sample.facts, label + ' 四化所在星曜及宫位');
  assert.equal(result.conditions?.bonus?.includes(bonuses[sample.pattern]), facts.length > 0, label + ' 加分项');
}
console.log('PASS 四格局生年四化加分：10 张真实盘，含禄存、单禄、单权和四组反例');
