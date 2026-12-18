"use client";

import { useRouter } from "next/navigation";

export function HeroBlock() {
  const router = useRouter();

  return (
    <section className="rounded-2xl border border-line bg-gradient-to-br from-primary/10 via-surface to-surface p-6 shadow-sm">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="space-y-2">
          <div className="text-xs font-medium uppercase tracking-wide text-primary">
            AntiSpend
          </div>
          <h1 className="text-2xl font-bold leading-tight md:text-3xl">
            Покажем, куда утекают деньги
          </h1>
          <p className="max-w-xl text-sm text-muted">
            Загрузите выписку из банка — найдём забытые подписки и
            эмоциональные траты, посчитаем health score и покажем, сколько
            можно сэкономить за год.
          </p>
        </div>
        <div className="flex shrink-0 flex-col gap-2">
          <button
            onClick={() => router.push("/analysis")}
            className="rounded-xl bg-primary px-5 py-2.5 text-sm font-medium text-primary-ink transition hover:opacity-90"
          >
            Запустить анализ →
          </button>
          <button
            onClick={() => router.push("/pricing")}
            className="rounded-xl border border-line px-5 py-2.5 text-sm text-muted transition hover:border-primary hover:text-primary"
          >
            Посмотреть тарифы
          </button>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-xl bg-bg/60 px-4 py-3">
          <div className="text-xs text-muted">Забытые подписки</div>
          <div className="mt-1 text-sm font-medium">
            Находим регулярные списания
          </div>
        </div>
        <div className="rounded-xl bg-bg/60 px-4 py-3">
          <div className="text-xs text-muted">Эмоциональные траты</div>
          <div className="mt-1 text-sm font-medium">
            Импульсы, ночные заказы, «отдых по полной»
          </div>
        </div>
        <div className="rounded-xl bg-bg/60 px-4 py-3">
          <div className="text-xs text-muted">Экономия / год</div>
          <div className="mt-1 text-sm font-medium">
            Понятная цифра в рублях
          </div>
        </div>
      </div>
    </section>
  );
}