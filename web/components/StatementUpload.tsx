"use client";

import { useCallback, useEffect, useState, type ChangeEvent } from "react";
import Link from "next/link";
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

function readAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result ?? "");
      const i = res.indexOf(",");
      resolve(i >= 0 ? res.slice(i + 1) : res);
    };
    reader.onerror = () => reject(reader.error ?? new Error("Не удалось прочитать файл"));
    reader.readAsDataURL(file);
  });
}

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
      // история не критична для загрузки
    }
  }, [showHistory]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  async function handleChange(e: ChangeEvent<HTMLInputElement>) {
    const input = e.currentTarget;
    const file = input.files?.[0];
    input.value = ""; // чтобы можно было выбрать тот же файл повторно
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
      const content_base64 = await readAsBase64(file);
      const res = await apiFetch<UploadResponse>("/statements/import", {
        method: "POST",
        body: JSON.stringify({ filename: file.name, content_base64 }),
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
    <div className="space-y-4">
      <section className="rounded-2xl border p-4 space-y-3">
        <div>
          <h2 className="font-semibold">Загрузить выписку</h2>
          <p className="text-sm opacity-70">
            CSV из Сбера, Т-Банка, Альфы или любой файл с колонками «Дата», «Сумма», «Описание». До 5 МБ.
          </p>
        </div>

        <label
          className={`relative z-10 inline-flex cursor-pointer items-center justify-center rounded-xl px-4 py-2 text-sm font-medium bg-primary text-white ${
            busy ? "pointer-events-none opacity-60" : ""
          }`}
        >
          <input
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            onChange={handleChange}
            disabled={busy}
          />
          {busy ? "Загружаю…" : "Выбрать CSV"}
        </label>

        {error && (
          <p className="rounded-lg border border-red-400 p-2 text-sm text-red-600">{error}</p>
        )}

        {result && (
          <div className="space-y-1 text-sm">
            <p>
              Импортировано: <b>{result.imported_count}</b> · пропущено: {result.skipped_count}
              {result.statement.bank ? ` · ${BANK_LABELS[result.statement.bank] ?? result.statement.bank}` : ""}
            </p>
            {result.warnings.length > 0 && (
              <ul className="list-disc pl-5 opacity-70">
                {result.warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            )}
            {result.imported_count > 0 && (
              <a href="/analysis" className="text-primary underline">
                Перейти к анализу →
              </a>
            )}
          </div>
        )}
      </section>

      {showHistory && (
        <section className="rounded-2xl border p-4 space-y-2">
          <h2 className="font-semibold">Загруженные выписки</h2>
          {items.length === 0 ? (
            <p className="text-sm opacity-70">Выписок пока нет</p>
          ) : (
            <ul className="divide-y">
              {items.map((s) => (
                <li key={s.id} className="py-2 text-sm">
                  <div className="flex justify-between gap-2">
                    <span className="truncate font-medium">{s.filename}</span>
                    <span className={s.status === "failed" ? "text-red-600" : "opacity-70"}>
                      {s.status === "parsed" ? "готово" : s.status === "failed" ? "ошибка" : "в обработке"}
                    </span>
                  </div>
                  <div className="opacity-70">
                    {BANK_LABELS[s.bank ?? ""] ?? s.bank ?? "—"} · {s.transactions_count} операций ·{" "}
                    {fmtDate(s.period_start)} – {fmtDate(s.period_end)} · загружено {fmtDate(s.created_at)}
                  </div>
                  {s.error && <div className="text-red-600">{s.error}</div>}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}