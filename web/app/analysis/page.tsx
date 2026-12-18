"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken, clearToken } from "@/lib/api";
import BottomNav from "@/components/BottomNav";
import ThemeToggle from "@/components/ThemeToggle";
import StatementUpload from "@/components/StatementUpload";

type Subscription = {
  id: string;
  merchant_normalized: string;
  merchant_display: string;
  amount: string | number;
  currency: string;
  interval: "weekly" | "monthly" | "quarterly" | "yearly" | string;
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
  return (
    num(v).toLocaleString("ru-RU", { maximumFractionDigits: 0 }) + " ₽"
  );
}

function fmtDate(s: string | null | undefined): string {
  if (!s) return "—";
  const d = new Date(s);
  return Number.isNaN(d.getTime()) ? s : d.toLocaleDateString("ru-RU");
}

function severityLabel(sev: number): { text: string; cls: string } {
  if (sev >= 3) return { text: "Критично", cls: "bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300" };
  if (sev === 2) return { text: "Внимание", cls: "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300" };
  return { text: "Наблюдение", cls: "bg-sky-100 text-sky-700 dark:bg-sky-900/40 dark:text-sky-300" };
}

function healthColor(score: number | null): string {
  if (score === null) return "";
  if (score >= 75) return "text-green-600";
  if (score >= 50) return "text-amber-600";
  return "text-red-600";
}

function isAuthError(err: unknown): boolean {
  const msg = err instanceof Error ? err.message : String(err);
  return /401|unauthori|not authenticated/i.test(msg);
}

export default function AnalysisPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [run, setRun] = useState<AnalysisRun | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [freshImport, setFreshImport] = useState(false);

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
      const runs = await apiFetch<{ id: string }[]>("/analysis/runs?limit=1");
      if (!runs || runs.length === 0) {
        setRun(null);
        return;
      }
      const full = await apiFetch<AnalysisRun>(`/analysis/${runs[0].id}`);
      setRun(full);
    } catch (err) {
      handleError(err);
    } finally {
      setLoading(false);
    }
  }, [handleError]);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    setReady(true);
    void loadLatest();
  }, [router, loadLatest]);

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

  if (!ready) return null;

  const subs = run?.subscriptions ?? [];
  const insights = [...(run?.insights ?? [])].sort((a, b) => b.severity - a.severity);

  return (
    <main className="mx-auto max-w-xl px-4 pt-4 pb-28 space-y-4">
      <header className="flex items-center justify-between gap-2">
        <h1 className="text-xl font-bold">Анализ трат</h1>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setShowUpload((v) => !v)}
            className="text-sm underline text-primary whitespace-nowrap"
          >
            {showUpload ? "Скрыть загрузку" : "Загрузить выписку"}
          </button>
          <ThemeToggle />
        </div>
      </header>

      {showUpload && (
        <StatementUpload
          showHistory={false}
          onImported={(res) => {
            if (res.imported_count > 0) setFreshImport(true);
          }}
        />
      )}

      {freshImport && (
        <p className="rounded-xl border border-primary/40 p-3 text-sm">
          Новые операции загружены — запустите анализ, чтобы обновить результаты.
        </p>
      )}

      <button
        type="button"
        onClick={runAnalysis}
        disabled={running}
        className="w-full rounded-xl bg-primary px-4 py-3 font-medium text-white disabled:opacity-60"
      >
        {running ? "Анализирую…" : run ? "Запустить анализ заново" : "Запустить анализ"}
      </button>

      {error && (
        <p className="rounded-lg border border-red-400 p-2 text-sm text-red-600">{error}</p>
      )}

      {loading ? (
        <p className="text-sm opacity-70">Загрузка…</p>
      ) : !run ? (
        <section className="rounded-2xl border p-6 text-center space-y-2">
          <div className="text-3xl">📊</div>
          <h2 className="font-semibold">Анализ ещё не запускался</h2>
          <p className="text-sm opacity-70">
            Загрузите выписку или добавьте траты вручную, затем нажмите «Запустить анализ».
          </p>
          <button
            type="button"
            onClick={() => setShowUpload(true)}
            className="text-sm underline text-primary"
          >
            Загрузить выписку
          </button>
        </section>
      ) : (
        <>
          <section className="grid grid-cols-3 gap-2">
            <div className="rounded-2xl border p-3">
              <div className="text-xs opacity-70">Health score</div>
              <div className={`text-2xl font-bold ${healthColor(run.health_score)}`}>
                {run.health_score ?? "—"}
              </div>
            </div>
            <div className="rounded-2xl border p-3">
              <div className="text-xs opacity-70">Подписки/мес</div>
              <div className="text-lg font-bold">{rub(run.subscriptions_monthly_cost)}</div>
            </div>
            <div className="rounded-2xl border p-3">
              <div className="text-xs opacity-70">Экономия/год</div>
              <div className="text-lg font-bold text-green-600">{rub(run.potential_annual_savings)}</div>
            </div>
          </section>

          <p className="text-sm opacity-70">
            Транзакций в анализе: <b>{run.txns_count}</b> · всего трат: {rub(run.total_spend)}
            {run.period_start || run.period_end
              ? ` · ${fmtDate(run.period_start)} – ${fmtDate(run.period_end)}`
              : ""}
            {" · "}от {fmtDate(run.created_at)}
          </p>

          <section className="rounded-2xl border p-4 space-y-3">
            <h2 className="font-semibold">Подписки ({subs.length})</h2>
            {subs.length === 0 ? (
              <p className="text-sm opacity-70">Регулярных списаний не найдено.</p>
            ) : (
              <ul className="divide-y">
                {subs.map((s) => (
                  <li key={s.id} className="py-3 space-y-1">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium truncate">{s.merchant_display}</span>
                          {s.is_known_service && (
                            <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs text-primary">
                              известный сервис
                            </span>
                          )}
                        </div>
                        <div className="text-xs opacity-70">
                          {rub(s.amount)} {INTERVAL_LABELS[s.interval] ?? s.interval} · списаний: {s.occurrences}
                          {" · "}всего потрачено: {rub(num(s.amount) * s.occurrences)}
                        </div>
                      </div>
                      <div className="text-right shrink-0">
                        <div className="font-semibold">{rub(s.annual_cost)}</div>
                        <div className="text-xs opacity-70">в год</div>
                      </div>
                    </div>
                    {s.next_charge_eta && (
                      <div className="text-xs">Следующее списание: {fmtDate(s.next_charge_eta)}</div>
                    )}
                    {s.cancellation_hint && (
                      <div className="text-xs opacity-80">{s.cancellation_hint}</div>
                    )}
                    {s.cancel_url && (
                      <a
                        href={s.cancel_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs underline text-primary"
                      >
                        Как отменить →
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border p-4 space-y-3">
            <h2 className="font-semibold">Инсайты ({insights.length})</h2>
            {insights.length === 0 ? (
              <p className="text-sm opacity-70">Эмоциональных паттернов не обнаружено.</p>
            ) : (
              <ul className="space-y-3">
                {insights.map((i) => {
                  const sev = severityLabel(i.severity);
                  return (
                    <li key={i.id} className="rounded-xl border p-3 space-y-1">
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-medium">{i.title}</span>
                        <span className={`shrink-0 rounded-full px-2 py-0.5 text-xs ${sev.cls}`}>
                          {sev.text}
                        </span>
                      </div>
                      <p className="text-sm opacity-80">{i.description}</p>
                      <div className="text-xs opacity-70">
                        Сумма: {rub(i.amount)}
                        {num(i.potential_savings) > 0 && ` · можно сэкономить: ${rub(i.potential_savings)}/мес`}
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </>
      )}

      <BottomNav />
    </main>
  );
}