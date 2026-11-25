import axios from 'axios';
import api from './client';
import { getAccessToken, clearTokens } from './auth';
const base = '/ziwei/interpretation';
const record = (id: number) => base + '/records/' + id;

export const topics = {
  overview: '命格总览', personality: '性格特质', love: '感情婚姻', career: '事业职业',
  wealth: '财富运势', health: '健康象征', family: '兄弟合伙', children: '子女缘分',
  move: '迁移外出', friends: '人际贵人', home: '田宅不动产', spirit: '精神福德', parents: '父母长辈',
} as const;
export type Topic = keyof typeof topics;

export interface Paragraph {
  number: number;
  text: string;
  brightness_class: string;
  license_status: string;
}

export interface Dimension {
  paragraphs: Paragraph[];
  withheld: Record<string, number>;
  total_paragraphs: number;
}

export interface Dataset {
  chart_key: string;
  dimensions: Partial<Record<Topic, Dimension>>;
  dataset_version: string;
  source_engine_commit: string;
  match_status: string;
  brightness_school: string;
  leap_month_policy: string;
  brightness_status: string;
  license_status: string;
  warnings: string[];
  source_url: string;
  attribution: string;
  license_url: string;
}
interface Fact {
  palace: string;
  branch: number;
  stars: {
    name: string;
    siHua?: string;
    brightnessRaw?: string;
  }[];
}

export interface Rule {
  rule_id: string;
  rule_name: string;
  conditions: {
    required: string[];
    bonus: string[];
    breaking: string[];
  };
  matched_facts: Fact[];
  conclusion: string;
  source: string;
  version: string;
  confidence_type: string;
  palaces: string[];
}

export interface RuleSet {
  rules: Rule[];
  version: string;
  palace_analysis: PalaceAnalysis[];
  si_hua: {palace:string;star:string;si_hua:string;source_stem:string|null;source:string;rule_ids:string[];san_fang_branches:number[]}[];
}
export interface PalaceAnalysis {
  name:string; branch:number; branch_name:string; stem_name:string; is_ming:boolean; is_shen:boolean;
  in_ming_san_fang:boolean; stars:{name:string;type:string;brightnessRaw?:string;siHua?:string}[];
  san_fang:{relationship:string;branch:number;palace:string;stars:{name:string;siHua?:string}[]}[];
  da_xians:{startAge:number;endAge:number}[];rule_ids:string[];
}

export interface Passage {
  source_id: string;
  book_title: string;
  chapter_title: string;
  original_text: string;
  star_tags: string[];
  palace_tags: string[];
  source: string;
  license: string;
  version: string;
}

export interface Chapter {
  source_id: string;
  book_title: string;
  chapter_title: string;
  paragraphs: Passage[];
}

export interface Session {
  id: number;
  record_id: number;
  title: string;
  status: string;
  messages?: {
    role: string;
    content: string;
    status: string;
    model?: string;
    sources?: Pick<Passage, 'source_id' | 'book_title' | 'chapter_title' | 'source'>[];
    usage?: {
      total_tokens?: number;
    };
  }[];
}

export interface Report {
  id: number;
  created_at: string;
  markdown: string;
}
const data = async <T>(url: string, signal?: AbortSignal) => (await api.get<T>(url, { signal, timeout: 180000 })).data;
export const getDataset = (id: number, signal?: AbortSignal) => data<Dataset>(record(id) + '/dimensions', signal);
export const getRules = (id: number, signal?: AbortSignal) => data<RuleSet>(record(id) + '/rules', signal);
export const getAIStatus = (_:number, signal?:AbortSignal) => data<{configured:boolean}>(base+'/ai-status',signal);
export const getPalaceEvidence = (key:string, signal?:AbortSignal) => {
  const [id,branch]=key.split(':');
  return data<{palace:string;links:{query:string;relationship:string;sources:Passage[]}[]}>(record(Number(id))+'/palaces/'+branch+'/evidence',signal);
};
export const searchFilteredBooks = (params:string, signal?:AbortSignal) => data<{items:Passage[];status:string}>(base+'/knowledge?'+params,signal);
export const searchBooks = (q: string, signal?: AbortSignal) => data<{
  items: Passage[];
  status: string;
}>(base + '/knowledge?q=' + encodeURIComponent(q), signal);
export const getChapter = (id: string, signal?: AbortSignal) => data<Chapter>(base + '/knowledge/' + encodeURIComponent(id), signal);
export const getSessions = (id: number, signal?: AbortSignal) => data<{
  items: Session[];
}>(record(id) + '/sessions', signal);
export const getSession = (id: number, signal?: AbortSignal) => data<Session>(base + '/sessions/' + id, signal);
export const createSession = async (id: number) => (await api.post<Session>(record(id) + '/sessions', {})).data;
export const closeSession = async (id: number) => (await api.patch<Session>(base + '/sessions/' + id, { status: 'closed' })).data;
export const getReports = (id: number, signal?: AbortSignal) => data<{
  items: Report[];
}>(record(id) + '/reports', signal);
export const getReport = (id: number, signal?: AbortSignal) => data<Report>(base + '/reports/' + id, signal);
export const createReport = async (id: number, session?: number) => (await api.post<Report>(record(id) + '/reports', { session_id: session }, { timeout: 180000 })).data;

export function readableError(e: unknown): string {
  if (axios.isAxiosError(e) && typeof e.response?.data?.detail === 'string')
    return e.response.data.detail;
  return e instanceof Error ? e.message : '请求失败，请重试。';
}
// UTF-8 字符、事件字段和空行都可能跨越网络分块。仅完整 done 事件表示成功。
export async function readAnswer(stream: ReadableStream<Uint8Array>, onDelta: (s: string) => void) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '', done = false;
  try {
    while (!done) {
      const chunk = await reader.read();
      if (chunk.done)
        throw Error('回答连接中断，可重新打开会话查看保存状态。');
      buffer += decoder.decode(chunk.value, { stream: true });
      let boundary: RegExpExecArray | null;
      while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
        const frame = buffer.slice(0, boundary.index);
        buffer = buffer.slice(boundary.index + boundary[0].length);
        const lines = frame.split(/\r?\n/);
        const event = lines.find(line => line.startsWith('event:'))?.slice(6).trim();
        if (!event)
          continue;
        const value = JSON.parse(lines.filter(line => line.startsWith('data:')).map(line => line.slice(5).trimStart()).join('\n'));
        if (event === 'error')
          throw Error(value.detail || '解读服务未完成回答。');
        if (event === 'delta' && typeof value.text === 'string')
          onDelta(value.text);
        if (event === 'done') {
          done = true;
          break;
        }
      }
    }
  }
  finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}
export async function sendQuestion(id: number, question: string, onDelta: (s: string) => void, signal: AbortSignal) {
  const token = getAccessToken();
  const response = await fetch(api.defaults.baseURL + base + '/sessions/' + id + '/messages', {
    method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
    body: JSON.stringify({ question }), signal,
  });
  if (!response.ok || !response.body) {
    if (response.status === 401)
      clearTokens();
    const error = await response.json().catch(() => ({}));
    throw Error(typeof error.detail === 'string' ? error.detail : '解读请求失败（HTTP ' + response.status + '）');
  }
  await readAnswer(response.body, onDelta);
}
