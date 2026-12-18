'use client';

import { useCallback, useEffect, useState } from 'react';
import { analysisApi, type AnalysisRun } from '@/lib/api/analysis';

export default function AnalysisPage() {
  const [run, setRun] = useState<AnalysisRun | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLatest = useCallback(async () => {
    try {
      setRun(await analysisApi.latest());
    } catch {
      /* анализа ещё нет — это ок */
    }
  }, []);

  useEffect(() => {
    loadLatest();
  }, [loadLatest]);

  const start = async () => {
    setLoading(true);
    setError(null);
    try {
      setRun(await analysisApi.run());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось запустить анализ');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Анализ трат</h1>
        <button
          onClick={start}
          disabled={loading}
          className="rounded-lg bg-black px-4 py-2 text-white disabled:opacity-50"
        >
          {loading ? 'Считаем…' : 'Запустить анализ'}
        </button>
      </header>

      {error && (
        <div className="rounded-lg bg-red-50 p-3 text-red-700">{error}</div>
      )}

      {!run && !loading && (
        <p className="text-neutral-600">
          Нажмите «Запустить анализ», чтобы найти подписки и эмоциональные траты.
        </p>
      )}

      {run && (
        <>
          <section className="grid grid-cols-3 gap-3">
            <Stat label="Health score" value={run.health_score ?? '—'} />
            <Stat
              label="Подписки / мес"
              value={`${run.subscriptions_monthly_cost} ₽`}
            />
            <Stat
              label="Можно сэкономить / год"
              value={`${run.potential_annual_savings} ₽`}
            />
          </section>

          {run.subscriptions.length > 0 && (
            <section>
              <h2 className="mb-2 text-lg font-semibold">
                Подписки ({run.subscriptions.length})
              </h2>
              <ul className="space-y-2">
                {run.subscriptions.map((s) => (
                  <li key={s.id} className="rounded-lg border p-3">
                    <div className="flex justify-between">
                      <span className="font-medium">{s.merchant_display}</span>
                      <span>
                        {s.amount} ₽ / {s.interval}
                      </span>
                    </div>
                    <div className="text-sm text-neutral-500">
                      {s.occurrences} списаний · {s.annual_cost} ₽ в год ·
                      уверенность {Math.round(Number(s.confidence) * 100)}%
                    </div>
                    {s.cancellation_hint && (
                      <div className="mt-1 text-sm text-neutral-600">
                        💡 {s.cancellation_hint}
                      </div>
                    )}
                    {s.cancel_url && (
                      <a
                        className="text-sm text-blue-600 underline"
                        href={s.cancel_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Как отменить
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {run.insights.length > 0 && (
            <section>
              <h2 className="mb-2 text-lg font-semibold">
                Эмоциональные траты
              </h2>
              <ul className="space-y-2">
                {run.insights.map((i) => (
                  <li key={i.id} className="rounded-lg border p-3">
                    <div className="flex justify-between">
                      <span className="font-medium">{i.title}</span>
                      <span className="text-sm text-neutral-500">
                        −{i.potential_savings} ₽
                      </span>
                    </div>
                    <p className="text-sm text-neutral-600">{i.description}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </main>
  );
}

function Stat({
  label,
  value,
}: {
  label: string;
  value: string | number;
}) {
  return (
    <div className="rounded-lg border p-3">
      <div className="text-xs uppercase text-neutral-500">{label}</div>
      <div className="text-xl font-semibold">{value}</div>
    </div>
  );
}