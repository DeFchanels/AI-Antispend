"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/api";
import BottomNav from "@/components/BottomNav";
import StatementUpload from "@/components/StatementUpload";

export default function StatementsPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    setReady(true);
  }, [router]);

  if (!ready) return null;

  return (
    <main className="mx-auto max-w-xl px-4 pt-4 pb-28 space-y-4">
      <header className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Выписки</h1>
        <a href="/analysis" className="text-sm underline text-primary">
          К анализу
        </a>
      </header>
      <StatementUpload />
      <BottomNav />
    </main>
  );
}