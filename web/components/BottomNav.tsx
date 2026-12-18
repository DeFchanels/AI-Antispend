"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const items = [
  { href: "/", label: "Сегодня", icon: "🏠" },
  { href: "/goals", label: "Цели", icon: "🎯" },
  { href: "/analysis", label: "Анализ", icon: "📊" },
  { href: "/profile", label: "Профиль", icon: "👤" },
];

export function BottomNav() {
  const pathname = usePathname();

  return (
    <nav className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-surface/95 backdrop-blur">
      <div className="mx-auto grid max-w-2xl grid-cols-4">
        {items.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-col items-center gap-0.5 py-2.5 text-xs transition ${
                active
                  ? "font-medium text-primary"
                  : "text-muted hover:text-ink"
              }`}
            >
              <span className="text-lg leading-none">{item.icon}</span>
              {item.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}