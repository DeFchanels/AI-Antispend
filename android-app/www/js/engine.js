// android-app/www/js/engine.js

const COLUMN_ALIASES = {
  date: ["date", "дата", "дата операции", "transaction_date"],
  amount: ["amount", "сумма", "сумма операции", "value"],
  merchant: ["merchant", "description", "описание", "получатель", "назначение"],
};

function parseCSV(text, sep = ",") {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return [];

  const splitLine = (line) => {
    const res = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        inQuotes = !inQuotes;
      } else if (ch === sep && !inQuotes) {
        res.push(cur.trim());
        cur = "";
      } else {
        cur += ch;
      }
    }
    res.push(cur.trim());
    return res;
  };

  const headers = splitLine(lines[0]).map((h) => h.toLowerCase());
  const colIdx = {};

  for (const [canonical, aliases] of Object.entries(COLUMN_ALIASES)) {
    for (const alias of aliases) {
      const idx = headers.indexOf(alias);
      if (idx !== -1) {
        colIdx[canonical] = idx;
        break;
      }
    }
  }

  const missing = ["date", "amount", "merchant"].filter((k) => colIdx[k] === undefined);
  if (missing.length > 0) {
    throw new Error(`Не найдены обязательные колонки: ${missing.join(", ")}`);
  }

  const rows = [];
  for (let i = 1; i < lines.length; i++) {
    const cells = splitLine(lines[i]);
    if (cells.length <= Math.max(colIdx.date, colIdx.amount, colIdx.merchant)) continue;

    const rawDate = cells[colIdx.date];
    const parsedDate = new Date(rawDate);
    if (isNaN(parsedDate.getTime())) continue;

    const rawAmt = cells[colIdx.amount]
      .replace(/\u00a0/g, "")
      .replace(/\s+/g, "")
      .replace(",", ".");
    const amount = parseFloat(rawAmt);
    if (!isFinite(amount)) continue;

    const merchant = cells[colIdx.merchant];
    const merchant_norm = merchant
      .toLowerCase()
      .replace(/[^a-zа-яё0-9\s]/gi, " ")
      .replace(/\s+/g, " ")
      .trim();

    if (!merchant_norm) continue;

    rows.push({
      date: parsedDate,
      dateStr: parsedDate.toISOString().slice(0, 10),
      amount,
      merchant,
      merchant_norm,
    });
  }

  rows.sort((a, b) => a.date - b.date);
  return rows;
}

function median(arr) {
  if (!arr.length) return 0;
  const s = [...arr].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 !== 0 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

function quantile(arr, q) {
  if (!arr.length) return 0;
  const s = [...arr].sort((a, b) => a - b);
  const pos = (s.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return s[base + 1] !== undefined ? s[base] + rest * (s[base + 1] - s[base]) : s[base];
}

function groupBy(arr, keyFn) {
  const map = new Map();
  for (const item of arr) {
    const k = keyFn(item);
    if (!map.has(k)) map.set(k, []);
    map.get(k).push(item);
  }
  return map;
}

export function analyzeStatementText(csvText, options = {}) {
  const {
    sep = ",",
    sourceName = "statement.csv",
    minSubOcc = 3,
    amountTolerance = 0.02,
    gapToleranceDays = 4.0,
    minGapDays = 3.0,
    minSmallCount = 6,
    maxSmallAmt = 350.0,
    smallSavingRatio = 0.3,
    minSpikeAmt = 3000.0,
    spikeMultiplier = 3.5,
  } = options;

  const df = parseCSV(csvText, sep);
  if (!df.length) {
    return {
      source: sourceName,
      tx_count: 0,
      findings_count: 0,
      total_expenses: 0,
      total_income: 0,
      total_saving: 0,
      saving_share: 0,
      by_category: {},
      expenses_by_category: {},
      findings: [],
    };
  }

  const findings = [];
  const subscriptionMerchants = new Set();

  // 1. Поступления
  const incomes = df.filter((r) => r.amount > 0);
  for (const [merchant, group] of groupBy(incomes, (r) => r.merchant_norm)) {
    const totalInc = Number(group.reduce((s, r) => s + r.amount, 0).toFixed(2));
    const avgInc = totalInc / group.length;
    findings.push({
      merchant,
      category: "income",
      total_spent: totalInc,
      occurrences: group.length,
      estimated_saving: 0,
      reason: `Поступление средств: ${group.length} раз, всего ${Math.round(totalInc)} (в среднем ~${Math.round(avgInc)} за зачисление).`,
    });
  }

  // 2. Расходы
  const expenses = df
    .filter((r) => r.amount < 0)
    .map((r) => ({ ...r, abs_amount: Math.abs(r.amount) }));

  if (expenses.length > 0) {
    const absAmounts = expenses.map((e) => e.abs_amount);
    const medianTx = median(absAmounts);
    const smallThreshold = Math.min(quantile(absAmounts, 0.35), maxSmallAmt);
    const spikeThreshold = Math.max(minSpikeAmt, medianTx * spikeMultiplier);

    const byMerchant = groupBy(expenses, (e) => e.merchant_norm);

    // 2a. Подписки
    for (const [merchant, group] of byMerchant) {
      if (group.length < minSubOcc) continue;
      const medAmt = median(group.map((g) => g.abs_amount));
      if (medAmt === 0) continue;

      const samePrice = group.filter(
        (g) => Math.abs(g.abs_amount - medAmt) / medAmt <= amountTolerance
      );
      if (samePrice.length < minSubOcc) continue;

      const gaps = [];
      for (let i = 1; i < samePrice.length; i++) {
        const diffDays = (samePrice[i].date - samePrice[i - 1].date) / (1000 * 60 * 60 * 24);
        gaps.push(diffDays);
      }
      const medGap = median(gaps);
      if (medGap < minGapDays) continue;

      const maxDiff = Math.max(...gaps.map((g) => Math.abs(g - medGap)));
      if (maxDiff <= gapToleranceDays) {
        subscriptionMerchants.add(merchant);
        const total = Number(samePrice.reduce((s, g) => s + g.abs_amount, 0).toFixed(2));
        const avgAmt = total / samePrice.length;
        findings.push({
          merchant,
          category: "subscription",
          total_spent: total,
          occurrences: samePrice.length,
          estimated_saving: total,
          reason: `Повторяющийся платёж ~${Math.round(avgAmt)} каждые ~${medGap.toFixed(1)} дн. (${samePrice.length} раз).`,
        });
      }
    }

    // 2b. Частый мелкий шум
    for (const [merchant, group] of byMerchant) {
      if (subscriptionMerchants.has(merchant)) continue;
      const smallTx = group.filter((g) => g.abs_amount <= smallThreshold);
      if (smallTx.length >= minSmallCount) {
        const total = Number(smallTx.reduce((s, g) => s + g.abs_amount, 0).toFixed(2));
        const saving = Number((total * smallSavingRatio).toFixed(2));
        const avgSmall = total / smallTx.length;
        findings.push({
          merchant,
          category: "frequent_small",
          total_spent: total,
          occurrences: smallTx.length,
          estimated_saving: saving,
          reason: `Частые мелкие траты (${smallTx.length} раз, в среднем ${Math.round(avgSmall)}); оценка при снижении частоты на ${Math.round(smallSavingRatio * 100)}%.`,
        });
      }
    }

    // 2c. Серии списаний в один день
    const byMerchantDay = groupBy(expenses, (e) => `${e.merchant_norm}__${e.dateStr}`);
    for (const [, dayGroup] of byMerchantDay) {
      if (dayGroup.length >= 2) {
        const burstSum = dayGroup.reduce((s, g) => s + g.abs_amount, 0);
        if (burstSum >= smallThreshold) {
          findings.push({
            merchant: dayGroup[0].merchant_norm,
            category: "impulse_burst",
            total_spent: Number(burstSum.toFixed(2)),
            occurrences: dayGroup.length,
            estimated_saving: 0,
            reason: `Серия из ${dayGroup.length} списаний за ${dayGroup[0].dateStr} на ${Math.round(burstSum)}: сигнал на проверку (разовая оценка экономии не задаётся).`,
          });
        }
      }
    }

    // 2d. Крупные разовые траты
    for (const row of expenses) {
      if (row.abs_amount >= spikeThreshold && !subscriptionMerchants.has(row.merchant_norm)) {
        findings.push({
          merchant: row.merchant_norm,
          category: "impulse_spike",
          total_spent: Number(row.abs_amount.toFixed(2)),
          occurrences: 1,
          estimated_saving: 0,
          reason: `Крупный платёж ${Math.round(row.abs_amount)} (${row.dateStr}) выше порога ${Math.round(spikeThreshold)}: сигнал на проверку (разовая оценка экономии не задаётся).`,
        });
      }
    }
  }

  findings.sort((a, b) => {
    const incA = a.category === "income" ? 1 : 0;
    const incB = b.category === "income" ? 1 : 0;
    if (incA !== incB) return incA - incB;
    if (b.estimated_saving !== a.estimated_saving) return b.estimated_saving - a.estimated_saving;
    return b.total_spent - a.total_spent;
  });

  const totalExpenses = expenses.reduce((s, e) => s + e.abs_amount, 0);
  const totalIncome = incomes.reduce((s, i) => s + i.amount, 0);
  const totalSaving = Number(findings.reduce((s, f) => s + f.estimated_saving, 0).toFixed(2));

  const byCategory = {};
  const expensesByCategory = {};
  for (const item of findings) {
    if (item.category === "income") continue;
    byCategory[item.category] = Number(
      ((byCategory[item.category] || 0) + item.estimated_saving).toFixed(2)
    );
    expensesByCategory[item.category] = Number(
      ((expensesByCategory[item.category] || 0) + item.total_spent).toFixed(2)
    );
  }

  return {
    source: sourceName,
    tx_count: df.length,
    findings_count: findings.length,
    total_expenses: Number(totalExpenses.toFixed(2)),
    total_income: Number(totalIncome.toFixed(2)),
    total_saving: totalSaving,
    saving_share: totalExpenses ? Number(((totalSaving / totalExpenses) * 100).toFixed(1)) : 0,
    by_category: byCategory,
    expenses_by_category: expensesByCategory,
    findings,
  };
}

export function generateDemoCSV(sep = ",") {
  const fmt = (val) => {
    if (sep === ";") {
      const sign = val > 0 ? "+" : "";
      return `${sign}${val.toFixed(2)}`.replace(".", ",");
    }
    return val.toFixed(2);
  };

  const addDays = (baseStr, days) => {
    const d = new Date(baseStr);
    d.setDate(d.getDate() + days);
    return d.toISOString().slice(0, 10);
  };

  const rows = [`Дата${sep}Сумма${sep}Описание`];
  const pushRow = (d, a, m) => rows.push(`${d}${sep}${fmt(a)}${sep}${m}`);

  // 1. Подписки
  [0, 29, 59, 91].forEach((off, i) =>
    pushRow(addDays("2026-08-06", off), -299.0, i % 2 ? "  YANDEX PLUS *1234 " : "Yandex Plus")
  );
  [0, 16, 30, 45, 61, 76].forEach((off, i) =>
    pushRow(
      addDays("2026-08-09", off),
      -149.0,
      i % 2 ? "  CLOUD STORAGE 200GB *1234 " : "Cloud Storage 200GB"
    )
  );
  [0, 8, 14, 20, 27, 35].forEach((off, i) =>
    pushRow(
      addDays("2026-08-04", off),
      -450.0,
      i % 2 ? "  WEEKLY MEAL BOX *1234 " : "Weekly Meal Box"
    )
  );

  // 2. Мелкий шум
  [165.58, 235.47, 144.97, 297.09, 140.44, 139.34, 135.76, 240.75, 311.44, 133.91, 285.88, 265.95].forEach(
    (amt, idx) => pushRow(addDays("2026-08-01", idx * 7), -amt, "Coffee Point")
  );

  // 3. Серия за день
  [-940, -710, -580].forEach((amt) => pushRow("2026-09-18", amt, "FastFood Delivery"));

  // 4. Крупный чек
  pushRow("2026-10-10", -18500.0, "ElectroGadget Store");

  // 5. Поступления
  ["2026-08-06", "2026-09-05", "2026-10-05"].forEach((d) => pushRow(d, 15000.0, "University Stipend"));
  pushRow("2026-09-19", 2500.0, "Card Refund");

  return rows.join("\n");
}
