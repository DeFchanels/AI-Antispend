"""Паттерны эмоциональных трат, выявляемые по истории транзакций.

Работает на Transaction.spent_on (Date) — без времени суток.
"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from app.models import Transaction

# Категории «слабости» — по ключевым словам в мерчанте
_VICE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "gaming": ("steam", "playstation", "xbox", "epic games", "riot", "game", "игр"),
    "alcohol": ("алкоголь", "вино", "пиво", "бар", "pub", "wine", "beer"),
    "fastfood": ("kfc", "burger", "макдоналдс", "mcdonald", "фастфуд", "dodo"),
    "food_delivery": ("delivery", "доставка", "яндекс еда", "yandex eda", "sushiwok", "dodo"),
    "impulse_retail": ("wildberries", "ozon", "ali", "aliexpress", "маркет"),
}


def is_vice_merchant(merchant: str | None) -> str | None:
    if not merchant:
        return None
    m = merchant.lower()
    for cat, kws in _VICE_KEYWORDS.items():
        if any(k in m for k in kws):
            return cat
    return None


def _is_weekend(d: date) -> bool:
    return d.weekday() >= 5


class EmotionalInsightData:
    def __init__(
        self,
        pattern_type: str,
        severity: int,
        score: Decimal,
        title: str,
        description: str,
        amount: Decimal,
        potential_savings: Decimal,
        evidence: dict,
    ):
        self.pattern_type = pattern_type
        self.severity = severity
        self.score = score
        self.title = title
        self.description = description
        self.amount = amount
        self.potential_savings = potential_savings
        self.evidence = evidence


def detect_emotional_purchases(
    transactions: list[Transaction],
) -> list[EmotionalInsightData]:
    if not transactions:
        return []

    insights: list[EmotionalInsightData] = []

    # ---------- 1. Импульсный день ----------
    by_day: dict[date, list[Transaction]] = defaultdict(list)
    for t in transactions:
        by_day[t.spent_on].append(t)

    if len(by_day) >= 5:
        daily_totals = {
            d: sum((Decimal(str(t.amount)) for t in txns), Decimal("0"))
            for d, txns in by_day.items()
        }
        avg_daily = sum(daily_totals.values(), Decimal("0")) / len(daily_totals)
        worst_day: date | None = None
        worst_total = Decimal("0")
        for d, day_total in daily_totals.items():
            if avg_daily > 0 and day_total >= avg_daily * Decimal("2"):
                if day_total > worst_total:
                    worst_total = day_total
                    worst_day = d
        if worst_day is not None and avg_daily > 0:
            txns_day = by_day[worst_day]
            ratio = float(worst_total / avg_daily)
            insights.append(EmotionalInsightData(
                pattern_type="impulse_day",
                severity=3 if ratio >= 3 else 2,
                score=Decimal("0.75"),
                title=f"Импульсный день: {worst_day.strftime('%d.%m.%Y')}",
                description=(
                    f"За этот день {len(txns_day)} покупок на {worst_total:.0f} ₽ — "
                    f"в {ratio:.1f} раза больше обычного дня. "
                    "Такие дни — частая точка перерасхода."
                ),
                amount=worst_total,
                potential_savings=(worst_total - avg_daily).quantize(Decimal("0.01")),
                evidence={
                    "date": worst_day.isoformat(),
                    "count": len(txns_day),
                    "avg_daily": str(avg_daily),
                    "day_total": str(worst_total),
                },
            ))

    # ---------- 2. Выходные дороже будней ----------
    weekend = [t for t in transactions if _is_weekend(t.spent_on)]
    weekday = [t for t in transactions if not _is_weekend(t.spent_on)]
    if len(weekend) >= 3 and len(weekday) >= 5:
        weekend_days = len({t.spent_on for t in weekend})
        weekday_days = len({t.spent_on for t in weekday})
        wd_sum = sum((Decimal(str(t.amount)) for t in weekend), Decimal("0"))
        wk_sum = sum((Decimal(str(t.amount)) for t in weekday), Decimal("0"))
        wd_avg = wd_sum / max(weekend_days, 1)
        wk_avg = wk_sum / max(weekday_days, 1)
        if wk_avg > 0 and wd_avg / wk_avg >= Decimal("1.5"):
            diff = wd_sum - wk_avg * weekend_days
            insights.append(EmotionalInsightData(
                pattern_type="weekend_splurge",
                severity=2,
                score=Decimal("0.6"),
                title="Выходные дороже будней",
                description=(
                    f"Средняя трата в выходные ({wd_avg:.0f} ₽/день) в "
                    f"{float(wd_avg / wk_avg):.1f} раза выше, чем в будни "
                    f"({wk_avg:.0f} ₽/день). «Отдых по полной» — "
                    "частая причина перерасхода."
                ),
                amount=wd_sum,
                potential_savings=(
                    (diff * Decimal("0.4")).quantize(Decimal("0.01"))
                    if diff > 0 else Decimal("0")
                ),
                evidence={
                    "weekend_avg": str(wd_avg),
                    "weekday_avg": str(wk_avg),
                    "weekend_total": str(wd_sum),
                },
            ))

    # ---------- 3. Дисбаланс «слабых» категорий ----------
    total_all = sum((Decimal(str(t.amount)) for t in transactions), Decimal("0"))
    by_vice: dict[str, list[Transaction]] = defaultdict(list)
    for t in transactions:
        v = is_vice_merchant(t.merchant)
        if v:
            by_vice[v].append(t)

    for vice, items in by_vice.items():
        v_total = sum((Decimal(str(t.amount)) for t in items), Decimal("0"))
        if total_all > 0 and v_total / total_all >= Decimal("0.15") and len(items) >= 3:
            share = float(v_total / total_all)
            insights.append(EmotionalInsightData(
                pattern_type="vice_category",
                severity=2,
                score=Decimal(str(min(1.0, share))),
                title=f"Категория «{vice}»: {v_total:.0f} ₽",
                description=(
                    f"На «{vice}» ушло {share * 100:.0f}% всех трат. "
                    "Проверьте, насколько эти траты соответствуют вашим целям."
                ),
                amount=v_total,
                potential_savings=(v_total * Decimal("0.25")).quantize(Decimal("0.01")),
                evidence={"category": vice, "share": share, "count": len(items)},
            ))

    # ---------- 4. Кластер мелких покупок за неделю ----------
    small = [t for t in transactions if Decimal(str(t.amount)) <= Decimal("1000")]
    if len(small) >= 5:
        by_week: dict[date, list[Transaction]] = defaultdict(list)
        for t in small:
            week_key = t.spent_on - timedelta(days=t.spent_on.weekday())
            by_week[week_key].append(t)
        worst_week = max(by_week.items(), key=lambda kv: len(kv[1]))
        week_key, items = worst_week
        if len(items) >= 5:
            total_small = sum((Decimal(str(t.amount)) for t in items), Decimal("0"))
            insights.append(EmotionalInsightData(
                pattern_type="micro_cluster",
                severity=2,
                score=Decimal("0.65"),
                title=f"Кластер мелких покупок: {len(items)} шт. за неделю",
                description=(
                    f"За неделю {week_key.strftime('%d.%m')} — {len(items)} мелких "
                    f"покупок (до 1000 ₽) на {total_small:.0f} ₽. "
                    "Мелкие траты легко ускользают от внимания, но в сумме "
                    "дают заметный перерасход."
                ),
                amount=total_small,
                potential_savings=(total_small * Decimal("0.4")).quantize(Decimal("0.01")),
                evidence={"week": week_key.isoformat(), "count": len(items)},
            ))

    # ---------- 5. Микротранзакции в играх ----------
    gaming = [t for t in transactions if is_vice_merchant(t.merchant) == "gaming"]
    small_gaming = [
        t for t in gaming if Decimal(str(t.amount)) <= Decimal("1000")
    ]
    if len(small_gaming) >= 3:
        total_g = sum((Decimal(str(t.amount)) for t in small_gaming), Decimal("0"))
        insights.append(EmotionalInsightData(
            pattern_type="gaming_micro",
            severity=2,
            score=Decimal("0.7"),
            title=f"Микротранзакции в играх: {len(small_gaming)} шт.",
            description=(
                f"{len(small_gaming)} платежей в играх на {total_g:.0f} ₽. "
                "Микротранзакции незаметно накапливаются."
            ),
            amount=total_g,
            potential_savings=(total_g * Decimal("0.7")).quantize(Decimal("0.01")),
            evidence={"count": len(small_gaming), "total": str(total_g)},
        ))

    insights.sort(key=lambda i: (-i.severity, -float(i.score)))
    return insights