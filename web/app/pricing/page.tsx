"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/api";
import { BottomNav, ThemeToggle } from "@/components";

type Plan = {
  code: string;
  name: string;
  tagline: string;
  price: number;
  period: string;
  features: string[];
  cta: string;
  highlighted: boolean;
};

const PLANS: Plan[] = [
  {
    code: "free",
    name: "Бесплатно",
    tagline: "Для первого знакомства",
    price: 0,
    period: "",
    features: [
      "Дневник трат без ограничений",
      "1 анализ в неделю",
      "Базовые категории",
      "Ручной ввод операций",
    ],
    cta: "Начать бесплатно",
    highlighted: false,
  },
  {
    code: "pro",
    name: "Pro",
    tagline: "Для осознанных трат",
    price: 249,
    period: "₽ / мес",
    features: [
      "Безлимитные анализы",
      "Загрузка банковских выписок (CSV)",
      "Экспорт анализа в CSV",
      "AI-категоризация мерчантов",
      "Все категории и отчёты",
    ],
    cta: "Попробовать Pro",
    highlighted: true,
  },
  {
    code: "premium",
    name: "Premium",
    tagline: "Для компаний и семей",
    price: 499,
    period: "₽ / мес",
    features: [
      "Всё из Pro",
      "Совместные бюджеты (общежитие, семья)",
      "Приоритетная поддержка",
      "Ранний доступ к новым функциям",
      "Персональные рекомендации",
    ],
    cta: "Оформить Premium",
    highlighted: false,
  },
];

export default function PricingPage() {
  const router = useRouter();
  const [logged, setLogged] = useState(false);

  useEffect(() => {
    setLogged(Boolean(getToken()));
  }, []);

  function handleCta(plan: Plan) {
    if (!logged) {
      router.push("/login");
      return;
    }
    if (plan.code === "free") {
      router.push("/");
      return;
    }
    alert(
      `Оплата тарифа «${plan.name}» — скоро. Тарифы уже в БД, биллинг в разработке.`
    );
  }

  return (
    <main className="mx-auto max-w-5xl space-y-8 p-6 pb-24">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Тарифы AntiSpend</h1>
          <p className="mt-1 text-muted">
            Начни бесплатно — переходи на Pro, когда захочешь копать глубже.
          </p>
        </div>
        <ThemeToggle />
      </header>

      <section className="grid grid-cols-1 gap-5 md:grid-cols-3">
        {PLANS.map((plan) => (
          <div
            key={plan.code}
            className={`relative flex flex-col rounded-2xl border bg-surface p-6 shadow-sm transition ${
              plan.highlighted
                ? "border-primary ring-2 ring-primary/30"
                : "border-line"
            }`}
          >
            {plan.highlighted && (
              <span className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-primary px-3 py-1 text-xs font-medium text-primary-ink">
                Популярный
              </span>
            )}

            <div className="text-sm font-medium text-muted">{plan.name}</div>
            <div className="mt-1 text-lg font-semibold">{plan.tagline}</div>

            <div className="mt-4 flex items-baseline gap-1">
              <span className="text-4xl font-bold">{plan.price}</span>
              {plan.period && (
                <span className="text-sm text-muted">{plan.period}</span>
              )}
            </div>

            <ul className="mt-5 flex-1 space-y-2 text-sm">
              {plan.features.map((f) => (
                <li key={f} className="flex items-start gap-2">
                  <span className="mt-0.5 text-primary">✓</span>
                  <span>{f}</span>
                </li>
              ))}
            </ul>

            <button
              onClick={() => handleCta(plan)}
              className={`mt-6 w-full rounded-xl px-4 py-2.5 text-sm font-medium transition ${
                plan.highlighted
                  ? "bg-primary text-primary-ink hover:opacity-90"
                  : "border border-line hover:border-primary hover:text-primary"
              }`}
            >
              {plan.cta}
            </button>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-line bg-surface p-6">
        <h2 className="text-lg font-semibold">Почему это стоит денег</h2>
        <ul className="mt-3 space-y-2 text-sm text-muted">
          <li>
            <b className="text-ink">Анализ подписок</b> — находит регулярные
            списания, которые вы забыли отменить. В среднем студент теряет
            3–5 подписок в год.
          </li>
          <li>
            <b className="text-ink">Эмоциональные траты</b> — показывает, где
            бюджет утекает из-за импульсивных покупок, ночных заказов и
            «отдыха по полной».
          </li>
          <li>
            <b className="text-ink">Health score</b> — одна цифра, которая
            говорит, всё ли в порядке с финансами.
          </li>
        </ul>
      </section>

      <BottomNav />
    </main>
  );
}