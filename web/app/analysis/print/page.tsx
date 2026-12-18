"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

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

function severityLabel(sev: number) {
  if (sev >= 3) return { text: "Критично", color: "#b91c1c", bg: "#fef2f2" };
  if (sev === 2) return { text: "Внимание", color: "#b45309", bg: "#fffbeb" };
  return { text: "Наблюдение", color: "#0369a1", bg: "#f0f9ff" };
}

function healthLabel(score: number | null): { text: string; color: string } {
  if (score === null) return { text: "—", color: "#6b7280" };
  if (score >= 75) return { text: "Отлично", color: "#16a34a" };
  if (score >= 50) return { text: "Средне", color: "#d97706" };
  return { text: "Требует внимания", color: "#dc2626" };
}

export default function AnalysisPrintPage() {
  const [run, setRun] = useState<AnalysisRun | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const data = await apiFetch<AnalysisRun>("/analysis/latest");
        setRun(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Ошибка загрузки");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  useEffect(() => {
    if (!loading && run) {
      document.title = `AntiSpend — Анализ трат — ${new Date(
        run.created_at
      ).toLocaleDateString("ru-RU")}`;
      const t = setTimeout(() => window.print(), 500);
      return () => clearTimeout(t);
    }
  }, [loading, run]);

  if (loading) return <div style={{ padding: 24 }}>Загрузка…</div>;
  if (error) return <div style={{ padding: 24 }}>Ошибка: {error}</div>;
  if (!run) return <div style={{ padding: 24 }}>Анализа ещё нет</div>;

  const subs = run.subscriptions ?? [];
  const insights = [...(run.insights ?? [])].sort(
    (a, b) => b.severity - a.severity
  );
  const health = healthLabel(run.health_score);

  return (
    <>
      <style>{`
        @page { size: A4; margin: 12mm; }
        @media print {
          html, body {
            background: #fff !important;
            color: #111 !important;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
          }
          .no-print { display: none !important; }
          .card { break-inside: avoid; }
        }
      `}</style>

      {/* Панель над отчётом — скрыта при печати */}
      <div
        className="no-print"
        style={{
          padding: 16,
          textAlign: "center",
          borderBottom: "1px solid #e5e7eb",
          background: "#f9fafb",
        }}
      >
        <button
          onClick={() => window.print()}
          style={{
            padding: "8px 20px",
            borderRadius: 8,
            background: "#16654a",
            color: "white",
            fontWeight: 500,
            border: "none",
            cursor: "pointer",
          }}
        >
          Сохранить как PDF
        </button>
        <span style={{ marginLeft: 12, fontSize: 14, color: "#666" }}>
          В диалоге печати выберите «Сохранить как PDF»
        </span>
      </div>

      {/* Отчёт */}
      <div
        style={{
          maxWidth: 780,
          margin: "0 auto",
          padding: "24px 32px",
          fontFamily: "system-ui, -apple-system, sans-serif",
          color: "#111",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            borderBottom: "2px solid #16654a",
            paddingBottom: 16,
          }}
        >
          <div>
            <div
              style={{
                fontSize: 12,
                fontWeight: 600,
                letterSpacing: 1,
                textTransform: "uppercase",
                color: "#16654a",
              }}
            >
              AntiSpend
            </div>
            <h1 style={{ fontSize: 28, fontWeight: 700, margin: "4px 0 0 0" }}>
              Анализ трат
            </h1>
          </div>
          <div style={{ textAlign: "right", fontSize: 12, color: "#6b7280" }}>
            <div>Отчёт сгенерирован</div>
            <div style={{ fontWeight: 600, color: "#111" }}>
              {new Date(run.created_at).toLocaleDateString("ru-RU")}
            </div>
            {run.period_start && run.period_end && (
              <div style={{ marginTop: 4 }}>
                Период: {fmtDate(run.period_start)} – {fmtDate(run.period_end)}
              </div>
            )}
          </div>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(3, 1fr)",
            gap: 12,
            marginTop: 20,
          }}
        >
          <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
            <div
              style={{
                fontSize: 11,
                textTransform: "uppercase",
                letterSpacing: 0.5,
                color: "#6b7280",
              }}
            >
              Health score
            </div>
            <div
              style={{
                fontSize: 32,
                fontWeight: 700,
                color: health.color,
                marginTop: 4,
              }}
            >
              {run.health_score ?? "—"}
            </div>
            <div style={{ fontSize: 12, color: health.color }}>{health.text}</div>
          </div>
          <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
            <div
              style={{
                fontSize: 11,
                textTransform: "uppercase",
                letterSpacing: 0.5,
                color: "#6b7280",
              }}
            >
              Подписки / мес
            </div>
            <div style={{ fontSize: 32, fontWeight: 700, marginTop: 4 }}>
              {rub(run.subscriptions_monthly_cost)}
            </div>
            <div style={{ fontSize: 12, color: "#6b7280" }}>
              {rub(run.subscriptions_annual_cost)} в год
            </div>
          </div>
          <div style={{ border: "1px solid #e5e7eb", borderRadius: 12, padding: 16 }}>
            <div
              style={{
                fontSize: 11,
                textTransform: "uppercase",
                letterSpacing: 0.5,
                color: "#6b7280",
              }}
            >
              Можно сэкономить / год
            </div>
            <div
              style={{
                fontSize: 32,
                fontWeight: 700,
                color: "#16a34a",
                marginTop: 4,
              }}
            >
              {rub(run.potential_annual_savings)}
            </div>
            <div style={{ fontSize: 12, color: "#6b7280" }}>
              {rub(run.potential_monthly_savings)} / мес
            </div>
          </div>
        </div>

        <div style={{ marginTop: 16, fontSize: 13, color: "#6b7280" }}>
          Транзакций в анализе:{" "}
          <b style={{ color: "#111" }}>{run.txns_count}</b> · Всего трат:{" "}
          <b style={{ color: "#111" }}>{rub(run.total_spend)}</b>
        </div>

        {subs.length > 0 && (
          <div style={{ marginTop: 28 }}>
            <h2 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px 0" }}>
              Найденные подписки ({subs.length})
            </h2>
            {subs.map((s) => (
              <div
                key={s.id}
                className="card"
                style={{
                  border: "1px solid #e5e7eb",
                  borderRadius: 12,
                  padding: 14,
                  marginBottom: 10,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "baseline",
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: 15 }}>
                    {s.merchant_display}
                    {s.is_known_service && (
                      <span
                        style={{
                          marginLeft: 8,
                          fontSize: 11,
                          color: "#16654a",
                          background: "#dcfce7",
                          padding: "2px 8px",
                          borderRadius: 10,
                        }}
                      >
                        известный сервис
                      </span>
                    )}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 15 }}>
                    {rub(s.amount)} /{" "}
                    {INTERVAL_LABELS[s.interval] ?? s.interval}
                  </div>
                </div>
                <div style={{ fontSize: 12, color: "#6b7280", marginTop: 4 }}>
                  {s.occurrences} списаний · {rub(s.annual_cost)} в год ·
                  уверенность {Math.round(num(s.confidence) * 100)}%
                  {s.next_charge_eta && (
                    <> · следующее: {fmtDate(s.next_charge_eta)}</>
                  )}
                </div>
                {s.cancellation_hint && (
                  <div style={{ fontSize: 13, marginTop: 6, color: "#374151" }}>
                    💡 {s.cancellation_hint}
                  </div>
                )}
                {s.cancel_url && (
                  <div style={{ fontSize: 12, marginTop: 4, color: "#16654a" }}>
                    Отменить: {s.cancel_url}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {insights.length > 0 && (
          <div style={{ marginTop: 28 }}>
            <h2 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px 0" }}>
              Эмоциональные траты ({insights.length})
            </h2>
            {insights.map((i) => {
              const sev = severityLabel(i.severity);
              return (
                <div
                  key={i.id}
                  className="card"
                  style={{
                    border: "1px solid #e5e7eb",
                    borderRadius: 12,
                    padding: 14,
                    marginBottom: 10,
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "baseline",
                      gap: 12,
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        flex: 1,
                      }}
                    >
                      <span style={{ fontWeight: 600, fontSize: 15 }}>
                        {i.title}
                      </span>
                      <span
                        style={{
                          fontSize: 11,
                          fontWeight: 600,
                          color: sev.color,
                          background: sev.bg,
                          padding: "2px 8px",
                          borderRadius: 10,
                        }}
                      >
                        {sev.text}
                      </span>
                    </div>
                    <div
                      style={{
                        fontWeight: 700,
                        fontSize: 15,
                        whiteSpace: "nowrap",
                      }}
                    >
                      −{rub(i.potential_savings)}
                    </div>
                  </div>
                  <p
                    style={{
                      fontSize: 13,
                      color: "#4b5563",
                      margin: "6px 0 0 0",
                    }}
                  >
                    {i.description}
                  </p>
                </div>
              );
            })}
          </div>
        )}

        <div
          style={{
            marginTop: 32,
            paddingTop: 12,
            borderTop: "1px solid #e5e7eb",
            fontSize: 11,
            color: "#9ca3af",
            textAlign: "center",
          }}
        >
          AntiSpend — дневник трат для студентов · Отчёт сгенерирован
          автоматически
        </div>
      </div>
    </>
  );
}