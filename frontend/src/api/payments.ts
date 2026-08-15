/* ============================================================
   付费 API — 订阅 / 板块购买 / 状态查询（当前为模拟支付）
   ============================================================ */
import apiClient from './client';
import type { UserState } from '@/types/engine';

export interface SubscriptionPlan {
  key: string;
  name: string;
  price: number;
  duration_days: number;
}

export interface EnginePrice {
  engine_id: string;
  name: string;
  price: number;
}

export interface PaymentPlans {
  subscription_plans: SubscriptionPlan[];
  engine_prices: EnginePrice[];
}

export interface PaymentStatus {
  subscription: { active: boolean; end_date?: string };
  purchased_engines: string[];
  subscription_expires: string | null;
  permission_level: string;
}

export async function apiGetPaymentPlans(): Promise<PaymentPlans> {
  const r = await apiClient.get<PaymentPlans>('/payments/plans');
  return r.data;
}

export async function apiGetPaymentStatus(): Promise<PaymentStatus> {
  const r = await apiClient.get<PaymentStatus>('/payments/status');
  return r.data;
}

export async function apiSubscribe(plan: string): Promise<{
  success: boolean;
  message?: string;
  user?: UserState;
}> {
  const r = await apiClient.post('/payments/subscribe', { plan });
  return r.data;
}

export async function apiPurchaseEngine(engineId: string): Promise<{
  success: boolean;
  message?: string;
  user?: UserState;
}> {
  const r = await apiClient.post('/payments/purchase', { engine_id: engineId });
  return r.data;
}
