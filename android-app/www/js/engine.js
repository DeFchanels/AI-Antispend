// android-app/www/js/engine.js

function getPlural(number, form1, form2, form5) {
  const n = Math.abs(number) % 100;
  const n1 = n % 10;
  if (n > 10 && n < 20) return form5;
  if (n1 > 1 && n1 < 5) return form2;
  if (n1 === 1) return form1;
  return form5;
}

function categorize(desc) {
  const d = String(desc || "").toLowerCase();
  if (["pyaterochka", "magnit", "perekrestok", "kofe", "shaurma", "вкусвилл", "lenta", "kfc", "burger", "vkusno", "dodo"].some(x => d.includes(x))) return "Еда";
  if (["yandex go", "metro", "такси", "метро", "rzd", "taxi"].some(x => d.includes(x))) return "Транспорт";
  if (["kinopoisk", "yandex plus", "zvuk", "spotify", "netflix", "kino", "steam", "muzyka"].some(x => d.includes(x))) return "Развлечения";
  if (["fitness", "фитнес", "sportmaster"].some(x => d.includes(x))) return "Спорт";
  return "Прочее";
}

function cleanAmount(val) {
  if (val === null || val === undefined) return null;
  const str = String(val).replace(/\s+/g, "").replace(",", ".").replace("₽", "");
  const clean = str.replace(/[^\d.-]/g, "");
  const num = parseFloat(clean);
  return Number.isFinite(num) ? num : null;
}

function parseDateStr(raw) {
  if (!raw) return null;
  if (raw instanceof Date && !isNaN(raw.getTime())) {
    return raw.toISOString().slice(0, 10);
  }
  if (typeof raw === "number" && raw > 20000 && raw < 60000) {
    const d = new Date(Math.round((raw - 25569) * 86400 * 1000));
    return isNaN(d.getTime()) ? null : d.toISOString().slice(0, 10);
  }
  const s = String(raw).trim();
  const ruMatch = s.match(/^(\d{1,2})[./-](\d{1,2})[./-](\d{4})/);
  if (ruMatch) {
    const [, dd, mm, yyyy] = ruMatch;
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  const isoMatch = s.match(/^(\d{4})[./-](\d{1,2})[./-](\d{1,2})/);
  if (isoMatch) {
    const [, yyyy, mm, dd] = isoMatch;
    return `${yyyy}-${mm.padStart(2, "0")}-${dd.padStart(2, "0")}`;
  }
  const d = new Date(s);
  return isNaN(d.getTime()) ? null : d.toISOString().slice(0, 10);
}

function normalizeRows(rawRows) {
  if (!rawRows || rawRows.length < 2) return [];
  let headerIdx = -1;
  let colMap = null;

  for (let i = 0; i < Math.min(rawRows.length, 15); i++) {
    const row = rawRows[i].map(c => String(c || "").toLowerCase().trim());
    const dateCol = row.findIndex(c => ["date", "дата"].some(k => c.includes(k)));
    const descCol = row.findIndex(c => ["description", "описание", "назначение", "merchant"].some(k => c.includes(k)));
    const amtCol = row.findIndex(c => ["amount", "сумма"].some(k => c.includes(k)));
    if (dateCol !== -1 && descCol !== -1 && amtCol !== -1) {
      headerIdx = i;
      colMap = { dateCol, descCol, amtCol };
      break;
    }
  }

  if (!colMap) {
    throw new Error("Не удалось найти колонки (Дата, Описание, Сумма).");
  }

  const out = [];
  for (let i = headerIdx + 1; i < rawRows.length; i++) {
    const r = rawRows[i];
    if (!r || r.length <= Math.max(colMap.dateCol, colMap.descCol, colMap.amtCol)) continue;
    const date = parseDateStr(r[colMap.dateCol]);
    const amount = cleanAmount(r[colMap.amtCol]);
    const description = String(r[colMap.descCol] || "").trim();
    if (!date || amount === null || !description) continue;
    out.push({ date, description, amount: Number(amount.toFixed(2)) });
  }
  return out;
}

function parseCSVString(text) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter(l => l.trim());
  if (!lines.length) return [];
  const first = lines[0];
  const sep = (first.match(/;/g) || []).length >= (first.match(/,/g) || []).length ? ";" : ",";

  const rows = lines.map(line => {
    const res = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') inQuotes = !inQuotes;
      else if (ch === sep && !inQuotes) { res.push(cur.trim()); cur = ""; }
      else cur += ch;
    }
    res.push(cur.trim());
    return res;
  });
  return normalizeRows(rows);
}

async function parseXLSXBuffer(buffer) {
  if (!window.XLSX) throw new Error("Библиотека Excel (xlsx) не загружена.");
  const wb = window.XLSX.read(buffer, { type: "array" });
  const sheet = wb.Sheets[wb.SheetNames[0]];
  const rows = window.XLSX.utils.sheet_to_json(sheet, { header: 1, raw: true });
  return normalizeRows(rows);
}

async function parsePDFBuffer(buffer) {
  if (!window.pdfjsLib) throw new Error("Библиотека PDF (pdf.js) не загружена.");
  window.pdfjsLib.GlobalWorkerOptions.workerSrc = "./js/pdf.worker.min.js";
  const pdf = await window.pdfjsLib.getDocument({ data: buffer }).promise;
  const rows = [];

  for (let p = 1; p <= pdf.numPages; p++) {
    const page = await pdf.getPage(p);
    const content = await page.getTextContent();
    const linesMap = new Map();
    for (const item of content.items) {
      const y = Math.round(item.transform[5] / 4) * 4;
      if (!linesMap.has(y)) linesMap.set(y, []);
      linesMap.get(y).push({ x: item.transform[4], str: item.str });
    }
    const sortedYs = [...linesMap.keys()].sort((a, b) => b - a);
    for (const y of sortedYs) {
      const items = linesMap.get(y).sort((a, b) => a.x - b.x);
      const lineText = items.map(i => i.str).join(" ").trim();
      const m = lineText.match(/^(\d{2}\.\d{2}\.\d{4}|\d{4}-\d{2}-\d{2})\s+(.+?)\s+([+-]?\d[\d\s]*[.,]\d{2})$/);
      if (m) {
        rows.push([m[1], m[2].trim(), m[3]]);
      }
    }
  }
  if (!rows.length) throw new Error("В PDF не найдено распознаваемых строк выписки.");
  return normalizeRows([["Дата", "Описание", "Сумма"], ...rows]);
}

export async function parseUploadedFiles(fileList) {
  const allRows = [];
  for (const file of fileList) {
    const name = file.name.toLowerCase();
    if (name.endsWith(".csv")) {
      const text = await file.text();
      allRows.push(...parseCSVString(text));
    } else if (name.endsWith(".xlsx") || name.endsWith(".xls")) {
      const buf = await file.arrayBuffer();
      allRows.push(...(await parseXLSXBuffer(buf)));
    } else if (name.endsWith(".pdf")) {
      const buf = await file.arrayBuffer();
      allRows.push(...(await parsePDFBuffer(buf)));
    }
  }

  const seen = new Set();
  const deduped = [];
  for (const r of allRows) {
    const key = `${r.date}|${r.description}|${r.amount}`;
    if (!seen.has(key)) {
      seen.add(key);
      deduped.push(r);
    }
  }
  return deduped;
}

function getAiAdvice(stats) {
  const income = stats.total_income || 0;
  const expense = stats.total_expenses || 0;
  const saving = stats.total_saving || 0;
  const smallExp = stats.small_expenses || 0;
  const subs = stats.findings || [];
  const subsStr = subs.slice(0, 3).map(s => `${s.merchant} (${Math.round(s.estimated_saving)} ₽)`).join(", ");

  let text = `**1. Анализ баланса:**\nВаш доход составляет ${Math.round(income).toLocaleString("ru-RU")} ₽. Общие расходы: ${Math.round(expense).toLocaleString("ru-RU")} ₽. `;
  if (income > 0) {
    const balancePct = Math.round((expense / income) * 100);
    text += `Вы тратите ${balancePct}% от всех поступлений. `;
  }

  text += `\n\n**2. Болевые точки:**\n`;
  if (saving > 0) {
    text += `Скрытые подписки съедают ${Math.round(saving).toLocaleString("ru-RU")} ₽ каждый месяц. Основной удар приходится на: ${subsStr}.\n`;
  }
  if (smallExp > 2000) {
    text += `Огромная утечка — мелкие траты (до 500 ₽). Вы потратили на них ${Math.round(smallExp).toLocaleString("ru-RU")} ₽!\n`;
  }
  if (saving === 0 && smallExp <= 2000) {
    text += `Критичных утечек не обнаружено — структура трат сбалансирована.\n`;
  }

  text += `\n**3. Стратегия экономии:**\n`;
  text += `- Отмените неиспользуемые сервисы из списка ниже.\n`;
  text += `- Установите лимит на мелкие перекусы и кофе.\n`;
  text += `- Проверьте наличие студенческих или семейных скидок на ваши подписки.`;
  return text;
}

export function analyzeTransactions(rows) {
  if (!rows || !rows.length) {
    throw new Error("Нет корректных транзакций для анализа.");
  }

  const tx_count = rows.length;
  const total_income = rows.filter(r => r.amount > 0).reduce((s, r) => s + r.amount, 0);
  const expenses = rows.filter(r => r.amount < 0).map(r => ({
    ...r,
    abs_amount: Math.abs(r.amount),
    category: categorize(r.description),
    month: r.date.slice(0, 7)
  }));

  const total_expenses = expenses.reduce((s, r) => s + r.abs_amount, 0);

  const subGroups = new Map();
  for (const r of expenses) {
    const key = `${r.description}__${r.amount}`;
    if (!subGroups.has(key)) subGroups.set(key, []);
    subGroups.get(key).push(r);
  }

  const findings = [];
  let total_saving = 0;

  for (const [, group] of subGroups) {
    if (group.length >= 3) {
      const amt = group[0].abs_amount;
      total_saving += amt;
      findings.push({
        category: "subscription",
        occurrences: group.length,
        merchant: group[0].description,
        total_spent: Number((amt * group.length).toFixed(2)),
        estimated_saving: Number(amt.toFixed(2)),
        reason: `Регулярное списание ${amt.toLocaleString("ru-RU", { minimumFractionDigits: 2 })} ₽ (найдено ${group.length} раз)`
      });
    }
  }

  const small_expenses = expenses
    .filter(r => r.abs_amount <= 500)
    .reduce((s, r) => s + r.abs_amount, 0);

  const monthly_trend = {};
  const category_expenses = {};
  for (const r of expenses) {
    monthly_trend[r.month] = Number(((monthly_trend[r.month] || 0) + r.abs_amount).toFixed(2));
    category_expenses[r.category] = Number(((category_expenses[r.category] || 0) + r.abs_amount).toFixed(2));
  }

  const sortedTrend = {};
  const months_sorted = Object.keys(monthly_trend).sort();
  for (const m of months_sorted) sortedTrend[m] = monthly_trend[m];

  let forecast_amount = 0;
  let next_month_name = "След. месяц";
  if (months_sorted.length > 0) {
    const last3 = months_sorted.slice(-3);
    forecast_amount = last3.reduce((s, m) => s + sortedTrend[m], 0) / last3.length;

    const [yStr, mStr] = months_sorted[months_sorted.length - 1].split("-");
    let nextMonth = parseInt(mStr, 10) + 1;
    if (nextMonth > 12) nextMonth = 1;
    const ruMonths = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"];
    next_month_name = ruMonths[nextMonth - 1];
  }

  const top_expenses = [...expenses]
    .sort((a, b) => b.abs_amount - a.abs_amount)
    .slice(0, 5)
    .map(r => {
      const [yyyy, mm, dd] = r.date.split("-");
      return {
        date: `${dd}.${mm}.${yyyy}`,
        description: r.description,
        abs_amount: Number(r.abs_amount.toFixed(2))
      };
    });

  const result = {
    total_expenses: Number(total_expenses.toFixed(2)),
    tx_count,
    total_income: Number(total_income.toFixed(2)),
    total_saving: Number(total_saving.toFixed(2)),
    saving_share: total_income > 0 ? Number(((total_saving / total_income) * 100).toFixed(1)) : 0,
    findings,
    category_expenses,
    monthly_trend: sortedTrend,
    top_expenses,
    small_expenses: Number(small_expenses.toFixed(2)),
    forecast_amount: Number(forecast_amount.toFixed(2)),
    next_month_name
  };

  result.ai_advice = getAiAdvice(result);
  return result;
}

export function generateDemoTransactions() {
  const shops = ["PYATEROCHKA", "MAGNIT", "PERERESTOK", "VKUSVILL", "LENTA"];
  const fastfood = ["KFC", "BURGER KING", "VKUSNO I TOCHKA", "DODO PIZZA", "SHAURMA 24"];
  const transport = ["YANDEX GO", "METRO", "TAXI MOSCOW"];
  const entertainment = ["KINOPOISK", "STEAM", "VK MUZYKA"];
  const other = ["WILDBERRIES", "OZON", "APTEKA", "SPORTMASTER"];

  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const choice = (arr) => arr[Math.floor(rand() * arr.length)];
  const randInt = (min, max) => Math.floor(rand() * (max - min + 1)) + min;
  const randFloat = (min, max) => rand() * (max - min) + min;

  const all = [];
  const months = [
    { year: 2025, month: 8, fitness: false },
    { year: 2025, month: 9, fitness: true },
    { year: 2025, month: 10, fitness: true }
  ];

  for (const cfg of months) {
    const mm = String(cfg.month).padStart(2, "0");
    all.push({ date: `${cfg.year}-${mm}-05`, description: "YANDEX PLUS", amount: -399.0 });
    all.push({ date: `${cfg.year}-${mm}-10`, description: "ZVUK", amount: -199.0 });
    all.push({ date: `${cfg.year}-${mm}-15`, description: "ONLINE-KINO", amount: -299.0 });
    if (cfg.fitness) {
      all.push({ date: `${cfg.year}-${mm}-12`, description: "FITNESS CLUB", amount: -2500.0 });
    }
    all.push({ date: `${cfg.year}-${mm}-25`, description: "STIPENDIA", amount: 35000.0 });
    all.push({ date: `${cfg.year}-${mm}-20`, description: "FREELANCE", amount: randInt(5000, 15000) });

    const bigBuy = choice(["SMART WATCH", "NEW SNEAKERS", "AIRPODS", "MONITOR 27"]);
    all.push({
      date: `${cfg.year}-${mm}-${String(randInt(1, 28)).padStart(2, "0")}`,
      description: bigBuy,
      amount: -randInt(5000, 25000)
    });

    for (let day = 1; day <= 28; day++) {
      if (rand() < 0.1) continue;
      const count = randInt(1, 3);
      for (let k = 0; k < count; k++) {
        const c = rand();
        let shop, amt;
        if (c < 0.4) { shop = choice(shops); amt = randFloat(200, 2500); }
        else if (c < 0.7) { shop = choice(fastfood); amt = randFloat(300, 1200); }
        else if (c < 0.85) { shop = choice(transport); amt = randFloat(50, 450); }
        else if (c < 0.95) { shop = choice(entertainment); amt = randFloat(199, 800); }
        else { shop = choice(other); amt = randFloat(400, 4000); }

        if (shops.includes(shop) || fastfood.includes(shop)) {
          shop = `${shop} ${randInt(100, 9999)}`;
        }
        all.push({
          date: `${cfg.year}-${mm}-${String(day).padStart(2, "0")}`,
          description: shop,
          amount: Number((-amt).toFixed(2))
        });
      }
    }
  }
  return all.sort((a, b) => a.date.localeCompare(b.date));
}
