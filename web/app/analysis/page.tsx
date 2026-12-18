"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken, clearToken } from "@/lib/api";
import { BottomNav, ThemeToggle } from "@/components";
import StatementUpload from "@/components/StatementUpload";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

type Subscription = {
  id: string;
  merchant_normalized: string;
  merchant_display: string;
  amount: string | number;
  currency: string;
  interval: string;
  interval_days: number;
  occurrences: number;
  first_charge_on: string;
  last_charge_on: string;
  next_charge_eta: string | null;
  annual_cost: string | number;
  confidence: string | number;
  is_known_service: boolean;
  cancel_url: string | null;
  cancellation_hint: string | null;
};

type Insight = {
  id: string;
  pattern_type: string;
  severity: number;
  score: string | number;
  title: string;
  description: string;
  amount: string | number;
  potential_savings: string | number;
  evidence: Record<string, unknown> | null;
};

type AnalysisRun = {
  id: string;
  period_start: string | null;
  period_end: string | null;
  txns_count: number;
  total_spend: string | number;
  subscriptions_monthly_cost: string | number;
  subscriptions_annual_cost: string | number;
  emotional_total: string | number;
  potential_monthly_savings: string | number;
  potential_annual_savings: string | number;
  health_score: number | null;
  created_at: string;
  subscriptions: Subscription[];
  insights: Insight[];
};

const INTERVAL_LABELS: Record<string, string> = {
  weekly: "раз в неделю",
  monthly: "раз в месяц",
  quarterly: "раз в квартал",
  yearly: "раз в год",
};

function num(v: string | number | null | undefined): number {
  const n = Number(v ?? 0);
  return Number.isFinite(n) ? n : 0;
}

function rub(v: string | number | null | undefined): string {
  return num(v).toLocaleString("ru-RU", { maximumFractionDigits: 0 }) + " ₽";
}

function fmtDate(s: string | null | undefined): string {
  if (!s) return "—";
  const d = new Date(s);
  return Number.isNaN(d.getTime()) ? s : d.toLocaleDateString("ru-RU");
}

function severityLabel(sev: number): { text: string; cls: string } {
  if (sev >= 3) {
    return {
      text: "Критично",
      cls: "bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300",
    };
  }
  if (sev === 2) {
    return {
      text: "Внимание",
      cls: "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300",
    };
  }
  return {
    text: "Наблюдение",
    cls: "bg-sky-100 text-sky-700 dark:bg-sky-900/40 dark:text-sky-300",
  };
}

function healthColor(score: number | null): string {
  if (score === null) return "";
  if (score >= 75) return "text-green-600";
  if (score >= 50) return "text-amber-600";
  return "text-red-600";
}

function isAuthError(err: unknown): boolean {
  const msg = err instanceof Error ? err.message : String(err);
  return /\b401\b|unauthori|not authenticated|missing token/i.test(msg);
}

function isNotFoundError(err: unknown): boolean {
  const msg = err instanceof Error ? err.message : String(err);
  return /^\s*404\b/.test(msg) || /not\s*found/i.test(msg);
}

export default function AnalysisPage() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [run, setRun] = useState<AnalysisRun | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [freshImport, setFreshImport] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  const handleError = useCallback(
    (err: unknown) => {
      if (isAuthError(err)) {
        clearToken();
        router.push("/login");
        return;
      }
      setError(err instanceof Error ? err.message : String(err));
    },
    [router]
  );

  const loadLatest = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<AnalysisRun>("/analysis/latest");
      setRun(data);
    } catch (err) {
      if (!isNotFoundError(err)) handleError(err);
    } finally {
      setLoading(false);
    }
  }, [handleError]);

  useEffect(() => {
    if (!mounted) return;
    if (!getToken()) {
      router.push("/login");
      return;
    }
    void loadLatest();
  }, [mounted, router, loadLatest]);

  async function runAnalysis() {
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch<AnalysisRun>("/analysis/run", {
        method: "POST",
        body: JSON.stringify({ period_start: null, period_end: null }),
      });
      setRun(res);
      setFreshImport(false);
    } catch (err) {
      handleError(err);
    } finally {
      setRunning(false);
    }
  }

  async function handleExport() {
    if (!run || exporting) return;
    setExporting(true);
    setError(null);
    try {
      const token = getToken();
      const res = await fetch(`${API_BASE}/api/v1/analysis/${run.id}/export`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (res.status === 401) {
        clearToken();
        router.push("/login");
        return;
      }
      if (!res.ok) {
        const text = await res.text();
        throw new Error(`${res.status} ${text}`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `analysis-${run.id}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setExporting(false);
    }
  }

  if (!mounted) return null;

  const subs = run?.subscriptions ?? [];
  const insights = [...(run?.insights ?? [])].sort(
    (a, b) => b.severity - a.severity
  );

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-6 pb-24">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Анализ трат</h1>
        <div className="flex items-center gap-2">
          <a
            href="/pricing"
            className="rounded-xl border border-line px-3 py-1.5 text-sm text-muted transition hover:border-primary hover:text-primary"
          >
            Тарифы
          </a>
          <button
            onClick={() => setShowUpload((v) => !v)}
            className="rounded-xl border border-line px-3 py-1.5 text-sm text-muted transition hover:border-primary hover:text-primary"
          >
            {showUpload ? "Скрыть загрузку" : "Загрузить выписку"}
          </button>
          <ThemeToggle />
        </div>
      </header>

      {showUpload && (
        <StatementUpload
          onImported={(res) => {
            if (res.imported_count > 0) setFreshImport(true);
          }}
        />
      )}

      {freshImport && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-800 dark:border-amber-700 dark:bg-amber-900/30 dark:text-amber-200">
          Новые операции загружены — запустите анализ, чтобы обновить результаты.
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={runAnalysis}
          disabled={running}
          className="rounded-xl bg-primary px-5 py-2.5 text-sm font-medium text-primary-ink transition hover:opacity-90 disabled:opacity-50"
        >
          {running
            ? "Анализирую…"
            : run
            ? "Запустить анализ заново"
            : "Запустить анализ"}
        </button>

        {run && (
          <>
            <button
              onClick={handleExport}
              disabled={exporting}
              className="rounded-xl border border-line px-4 py-2.5 text-sm text-muted transition hover:border-primary hover:text-primary disabled:opacity-50"
            >
              {exporting ? "Экспортирую…" : "Экспорт CSV"}
            </button>
            <button
              onClick={() => window.open("/analysis/print", "_blank")}
              className="rounded-xl border border-line px-4 py-2.5 text-sm text-muted transition hover:border-primary hover:text-primary"
            >
              Скачать PDF
            </button>
          </>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/30 dark:text-red-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {[0, 1, 2].map((i) => (
              <div
                key={i}
                className="h-24 animate-pulse rounded-2xl border border-line bg-surface"
              />
            ))}
          </div>
          <div className="h-4 w-1/2 animate-pulse rounded bg-surface" />
        </div>
      ) : !run ? (
        <div className="rounded-2xl border border-line bg-surface p-8 text-center">
          <h2 className="text-lg font-semibold">Анализ ещё не запускался</h2>
          <p className="mt-1 text-sm text-muted">
            Загрузите выписку или добавьте траты вручную, затем нажмите
            «Запустить анализ».
          </p>
          <button
            onClick={() => setShowUpload(true)}
            className="mt-4 text-sm text-primary underline"
          >
            Загрузить выписку
          </button>
        </div>
      ) : (
        <>
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
              <div className="text-xs uppercase tracking-wide text-muted">
                Health score
              </div>
              <div
                className={`mt-1 text-3xl font-bold ${healthColor(
                  run.health_score
                )}`}
              >
                {run.health_score ?? "—"}
              </div>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
              <div className="text-xs uppercase tracking-wide text-muted">
                Подписки / мес
              </div>
              <div className="mt-1 text-3xl font-bold">
                {rub(run.subscriptions_monthly_cost)}
              </div>
            </div>
            <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
              <div className="text-xs uppercase tracking-wide text-muted">
                Экономия / год
              </div>
              <div className="mt-1 text-3xl font-bold text-green-600">
                {rub(run.potential_annual_savings)}
              </div>
            </div>
          </section>

          <p className="text-sm text-muted">
            Транзакций в анализе: {run.txns_count} · всего трат:{" "}
            {rub(run.total_spend)}
            {run.period_start || run.period_end
              ? ` · ${fmtDate(run.period_start)} – ${fmtDate(run.period_end)}`
              : ""}
            {" · "}от {fmtDate(run.created_at)}
          </p>

          {subs.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-semibold">
                Подписки ({subs.length})
              </h2>
              <div className="space-y-3">
                {subs.map((s) => (
                  <div
                    key={s.id}
                    className="rounded-2xl border border-line bg-surface p-5 shadow-sm"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <div className="font-medium">
                          {s.merchant_display}
                          {s.is_known_service && (
                            <span className="ml-2 rounded-full bg-muted/20 px-2 py-0.5 text-xs text-muted">
                              известный сервис
                            </span>
                          )}
                        </div>
                        <div className="mt-1 text-sm text-muted">
                          {rub(s.amount)} /{" "}
                          {INTERVAL_LABELS[s.interval] ?? s.interval} ·{" "}
                          {s.occurrences} списаний · {rub(s.annual_cost)} в год
                        </div>
                        <div className="mt-0.5 text-xs text-muted">
                          Уверенность:{" "}
                          {Math.round(num(s.confidence) * 100)}%
                        </div>
                        {s.cancellation_hint && (
                          <p className="mt-2 text-sm">
                            💡 {s.cancellation_hint}
                          </p>
                        )}
                        {s.cancel_url && (
                          <a
                            href={s.cancel_url}
                            target="_blank"
                            rel="noreferrer"
                            className="mt-1 inline-block text-sm text-primary underline"
                          >
                            Как отменить →
                          </a>
                        )}
                      </div>
                      {s.next_charge_eta && (
                        <div className="text-right text-xs text-muted">
                          След. списание
                          <br />
                          {fmtDate(s.next_charge_eta)}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {insights.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-semibold">
                Эмоциональные траты
              </h2>
              <div className="space-y-3">
                {insights.map((i) => {
                  const sev = severityLabel(i.severity);
                  return (
                    <div
                      key={i.id}
                      className="rounded-2xl border border-line bg-surface p-5 shadow-sm"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-medium">{i.title}</span>
                            <span
                              className={`rounded-full px-2 py-0.5 text-xs ${sev.cls}`}
                            >
                              {sev.text}
                            </span>
                          </div>
                          <p className="mt-1 text-sm text-muted">
                            {i.description}
                          </p>
                        </div>
                        <div className="whitespace-nowrap text-right text-sm font-medium">
                          −{rub(i.potential_savings)}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>
          )}
        </>
      )}

      <BottomNav />
    </main>
  );
}