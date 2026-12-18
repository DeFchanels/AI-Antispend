const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    credentials: 'include',
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export type Subscription = {
  id: string;
  merchant_normalized: string;
  merchant_display: string;
  amount: string;
  currency: string;
  interval: 'weekly' | 'monthly' | 'quarterly' | 'yearly';
  interval_days: number;
  occurrences: number;
  first_charge_on: string;
  last_charge_on: string;
  next_charge_eta: string | null;
  annual_cost: string;
  confidence: string;
  is_known_service: boolean;
  cancel_url: string | null;
  cancellation_hint: string | null;
};

export type Insight = {
  id: string;
  pattern_type: string;
  severity: number;
  score: string;
  title: string;
  description: string;
  amount: string;
  potential_savings: string;
  evidence: Record<string, unknown>;
};

export type AnalysisRun = {
  id: string;
  period_start: string | null;
  period_end: string | null;
  txns_count: number;
  total_spend: string;
  subscriptions_monthly_cost: string;
  subscriptions_annual_cost: string;
  emotional_total: string;
  potential_monthly_savings: string;
  potential_annual_savings: string;
  health_score: number | null;
  summary: Record<string, unknown>;
  created_at: string;
  subscriptions: Subscription[];
  insights: Insight[];
};

export const analysisApi = {
  run: (period_start?: string, period_end?: string) =>
    apiFetch<AnalysisRun>('/api/v1/analysis/run', {
      method: 'POST',
      body: JSON.stringify({
        period_start: period_start ?? null,
        period_end: period_end ?? null,
      }),
    }),
  latest: () => apiFetch<AnalysisRun>('/api/v1/analysis/latest'),
  list: () => apiFetch<AnalysisRun[]>('/api/v1/analysis/runs'),
};