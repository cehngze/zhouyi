import { hasZiHourAssumption, ZI_HOUR_NOTICE } from './persistence';
import type { CastResult } from '@/types/engine';
import type { ZiweiChart } from './source/lib/types';
import ChartBoard from './source/ChartBoard';
import { useState } from 'react';
import InsightPanel from './source/InsightPanel';
import type { Palace } from './source/lib/types';
import './source.css';
import './source-utilities.css';
/** 不用旧简化算法解释历史结果；缺少来源结构时明确提示重新排盘。 */
export default function SourceResult({ result, recordId }: { result: CastResult; recordId?: number }) {
  const [palace, setPalace] = useState<Palace | null>(null);
  const chart = result.result.source_chart as ZiweiChart | undefined;
  return chart?.palaces ? <div className="ziwei-source">{hasZiHourAssumption(chart) && <p role="status">{ZI_HOUR_NOTICE}</p>}<ChartBoard chart={chart} onPalaceSelect={setPalace} /><InsightPanel recordId={recordId} selectedPalace={palace} /></div> : <p>旧记录不含来源命盘，请重新排盘。</p>;
}
