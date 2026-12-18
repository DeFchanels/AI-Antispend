"""Детектор регулярных подписок по истории транзакций."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from app.models import Transaction
from app.services.merchant_normalizer import (
    detect_known_service,
    display_name,
    normalize_merchant,
)

# (название, ожидаемый интервал в днях, допуск в днях, периодов в год, минимум списаний)
_INTERVALS = [
    ("weekly", 7, 2, 52, 4),
    ("monthly", 30, 4, 12, 3),
    ("quarterly", 91, 10, 4, 2),
    ("yearly", 365, 20, 1, 2),
]


class SubscriptionCandidate:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def _similar(a: Decimal, b: Decimal) -> float:
    if a <= 0 or b <= 0:
        return 0.0
    hi, lo = (a, b) if a >= b else (b, a)
    return float(lo / hi)


def detect_subscriptions(transactions: list[Transaction]) -> list[SubscriptionCandidate]:
    by_merchant: dict[str, list[Transaction]] = defaultdict(list)
    for t in transactions:
        norm = normalize_merchant(t.merchant or "")
        if norm == "unknown":
            continue
        by_merchant[norm].append(t)

    results: list[SubscriptionCandidate] = []

    for merchant, txs in by_merchant.items():
        if len(txs) < 2:
            continue
        txs_sorted = sorted(txs, key=lambda t: t.spent_on)
        dates = [t.spent_on for t in txs_sorted]
        amounts = [Decimal(str(t.amount)) for t in txs_sorted]

        is_known, meta = detect_known_service(merchant)
        display = meta["display"] if (is_known and meta) else display_name(merchant)
        med_amount = Decimal(str(median(amounts)))

        best: SubscriptionCandidate | None = None

        for name, expected_days, tolerance, periods_per_year, min_occ in _INTERVALS:
            if len(txs_sorted) < min_occ:
                continue

            similar = [
                (d, a)
                for d, a in zip(dates, amounts)
                if _similar(a, med_amount) >= 0.85
            ]
            if len(similar) < min_occ:
                continue

            sim_dates = [d for d, _ in similar]
            gaps = [
                (sim_dates[i + 1] - sim_dates[i]).days
                for i in range(len(sim_dates) - 1)
            ]
            if not gaps or not all(abs(g - expected_days) <= tolerance for g in gaps):
                continue

            regularity = 1.0 - (
                sum(abs(g - expected_days) for g in gaps)
                / (len(gaps) * expected_days)
            )
            regularity = max(0.0, min(1.0, regularity))
            occurrence_score = min(1.0, len(sim_dates) / 6)
            confidence = round(0.4 * occurrence_score + 0.6 * regularity, 3)
            if is_known:
                confidence = min(1.0, confidence + 0.15)

            annual_cost = (med_amount * periods_per_year).quantize(Decimal("0.01"))
            cand = SubscriptionCandidate(
                merchant_normalized=merchant,
                merchant_display=display,
                amount=med_amount,
                currency=txs_sorted[0].currency,
                interval=name,
                interval_days=expected_days,
                occurrences=len(sim_dates),
                first_charge_on=sim_dates[0],
                last_charge_on=sim_dates[-1],
                next_charge_eta=sim_dates[-1] + timedelta(days=expected_days),
                annual_cost=annual_cost,
                confidence=Decimal(str(confidence)),
                is_known_service=is_known,
                cancel_url=(meta or {}).get("cancel_url"),
                cancellation_hint=(meta or {}).get("hint"),
            )
            if best is None or cand.confidence > best.confidence:
                best = cand

        if best is not None and best.confidence >= Decimal("0.55"):
            results.append(best)

    results.sort(key=lambda c: (not c.is_known_service, -float(c.confidence)))
    return results