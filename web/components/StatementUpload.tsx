"use client";

import { useCallback, useEffect, useState, type ChangeEvent } from "react";
import { apiFetch } from "@/lib/api";

type Statement = {
  id: string;
  filename: string;
  file_format: string;
  bank: string | null;
  period_start: string | null;
  period_end: string | null;
  status: string;
  error: string | null;
  transactions_count: number;
  created_at: string;
};

type UploadResponse = {
  statement: Statement;
  imported_count: number;
  skipped_count: number;
  warnings: string[];
};

type Props = {
  onImported?: (res: UploadResponse) => void;
  showHistory?: boolean;
};

const MAX_BYTES = 5 * 1024 * 1024;

const BANK_LABELS: Record<string, string> = {
  sberbank: "Сбер",
  tinkoff: "Т-Банк",
  alfa: "Альфа",
  generic: "Другой банк",
};

function fmtDate(s: string | null): string {
  if (!s) return "—";
  const d = new Date(s);
  return Number.isNaN(d.getTime()) ? s : d.toLocaleDateString("ru-RU");
}

export default function StatementUpload({ onImported, showHistory = true }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [items, setItems] = useState<Statement[]>([]);

  const loadHistory = useCallback(async () => {
    if (!showHistory) return;
    try {
      setItems(await apiFetch<Statement[]>("/statements"));
    } catch {
      // история не критична
    }
  }, [showHistory]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  async function handleChange(e: ChangeEvent<HTMLInputElement>) {
    const input = e.currentTarget;
    const file = input.files?.[0];
    input.value = "";
    if (!file) return;

    setError(null);
    setResult(null);

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setError("Нужен файл с расширением .csv");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError("Файл больше 5 МБ");
      return;
    }

    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", file);

      const res = await apiFetch<UploadResponse>("/statements/upload", {
        method: "POST",
        body: fd,
      });
      setResult(res);
      onImported?.(res);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
      <h3 className="text-base font-semibold">Загрузить выписку</h3>
      <p className="mt-1 text-sm text-muted">
        CSV из Сбера, Т-Банка, Альфы или любой файл с колонками «Дата», «Сумма»,
        «Описание». До 5 МБ.
      </p>

      <label className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-xl bg-primary px-4 py-2 text-sm font-medium text-primary-ink transition hover:opacity-90">
        <input
          type="file"
          accept=".csv"
          className="hidden"
          onChange={handleChange}
          disabled={busy}
        />
        {busy ? "Загружаю…" : "Выбрать CSV"}
      </label>

      {error && <p className="mt-3 text-sm text-danger">{error}</p>}

      {result && (
        <div className="mt-3 rounded-xl bg-bg p-3 text-sm">
          Импортировано: <b>{result.imported_count}</b> · пропущено:{" "}
          <b>{result.skipped_count}</b>
          {result.warnings.length > 0 && (
            <ul className="mt-1 list-disc pl-4 text-muted">
              {result.warnings.slice(0, 3).map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {showHistory && items.length > 0 && (
        <div className="mt-4 space-y-2">
          <div className="text-xs uppercase tracking-wide text-muted">
            История загрузок
          </div>
          {items.map((s) => (
            <div
              key={s.id}
              className="flex items-start justify-between rounded-xl border border-line bg-bg px-3 py-2 text-sm"
            >
              <div>
                <div className="font-medium">{s.filename}</div>
                <div className="text-xs text-muted">
                  {BANK_LABELS[s.bank ?? ""] ?? s.bank ?? "банк не определён"} ·{" "}
                  {s.transactions_count} операций
                  {s.period_start && s.period_end && (
                    <> · {fmtDate(s.period_start)} – {fmtDate(s.period_end)}</>
                  )}
                </div>
              </div>
              <span className="text-xs text-muted">
                {s.status === "parsed" ? "✓" : s.status === "failed" ? "✗" : "…"}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}