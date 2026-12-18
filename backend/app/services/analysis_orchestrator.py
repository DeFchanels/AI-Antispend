"""Сборка анализа: подписки + эмоциональные траты + health score (async)."""
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    AnalysisRun,
    DetectedSubscription,
    EmotionalPurchaseInsight,
    Transaction,
)
from app.services.emotional_purchase_analyzer import (
    EmotionalInsightData,
    detect_emotional_purchases,
)
from app.services.subscription_detector import detect_subscriptions


def _to_monthly(amount: Decimal, interval: str) -> Decimal:
    if interval == "weekly":
        return amount * Decimal("4.33")
    if interval == "monthly":
        return amount
    if interval == "quarterly":
        return amount / Decimal("3")
    if interval == "yearly":
        return amount / Decimal("12")
    return amount


def _health_score(
    total_spend: Decimal,
    subs_monthly: Decimal,
    emotional_total: Decimal,
) -> int:
    score = 100
    if total_spend > 0:
        sub_share = subs_monthly / total_spend
        if sub_share > Decimal("0.15"):
            score -= 20
        elif sub_share > Decimal("0.08"):
            score -= 10
        emo_share = emotional_total / total_spend
        if emo_share > Decimal("0.3"):
            score -= 25
        elif emo_share > Decimal("0.15"):
            score -= 10
    return max(0, min(100, score))


def _top_merchants(txns: list[Transaction], limit: int = 5) -> list[dict]:
    totals: dict[str, Decimal] = {}
    counts: dict[str, int] = {}
    for t in txns:
        m = t.merchant or "Неизвестно"
        totals[m] = totals.get(m, Decimal("0")) + Decimal(str(t.amount))
        counts[m] = counts.get(m, 0) + 1
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    return [
        {"merchant": m, "total": str(v), "count": counts[m]}
        for m, v in ranked
    ]


async def run_analysis(
    db: AsyncSession,
    user_id,
    period_start: date | None = None,
    period_end: date | None = None,
) -> AnalysisRun:
    stmt = select(Transaction).where(Transaction.user_id == user_id)
    if period_start is not None:
        stmt = stmt.where(Transaction.spent_on >= period_start)
    if period_end is not None:
        stmt = stmt.where(Transaction.spent_on <= period_end)
    stmt = stmt.order_by(Transaction.spent_on.asc())

    result = await db.execute(stmt)
    txns: list[Transaction] = list(result.scalars().all())

    total_spend = sum((Decimal(str(t.amount)) for t in txns), Decimal("0"))

    run = AnalysisRun(
        user_id=user_id,
        period_start=period_start or (txns[0].spent_on if txns else None),
        period_end=period_end or (txns[-1].spent_on if txns else None),
        txns_count=len(txns),
        total_spend=total_spend,
        created_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.flush()  # нужен run.id до создания дочерних записей

    # ---------- Подписки ----------
    sub_candidates = detect_subscriptions(txns)
    for c in sub_candidates:
        db.add(DetectedSubscription(
            user_id=user_id,
            analysis_id=run.id,
            merchant_normalized=c.merchant_normalized,
            merchant_display=c.merchant_display,
            amount=c.amount,
            currency=c.currency,
            interval=c.interval,
            interval_days=c.interval_days,
            occurrences=c.occurrences,
            first_charge_on=c.first_charge_on,
            last_charge_on=c.last_charge_on,
            next_charge_eta=c.next_charge_eta,
            annual_cost=c.annual_cost,
            confidence=c.confidence,
            is_known_service=c.is_known_service,
            cancel_url=c.cancel_url,
            cancellation_hint=c.cancellation_hint,
        ))

    subs_monthly = sum(
        (_to_monthly(Decimal(str(c.amount)), c.interval) for c in sub_candidates),
        Decimal("0"),
    )
    subs_annual = sum(
        (Decimal(str(c.annual_cost)) for c in sub_candidates),
        Decimal("0"),
    )

    # ---------- Эмоциональные траты ----------
    insights = detect_emotional_purchases(txns)
    emotional_total = Decimal("0")
    potential_monthly = Decimal("0")

    for ins in insights:
        db.add(EmotionalPurchaseInsight(
            user_id=user_id,
            analysis_id=run.id,
            pattern_type=ins.pattern_type,
            severity=ins.severity,
            score=ins.score,
            title=ins.title,
            description=ins.description,
            amount=ins.amount,
            potential_savings=ins.potential_savings,
            evidence=ins.evidence,
        ))
        emotional_total += Decimal(str(ins.amount))
        potential_monthly += Decimal(str(ins.potential_savings))

    # ---------- Subscription creep (из подписок, не из txns) ----------
    if subs_monthly > 0 and total_spend > 0:
        share = subs_monthly / total_spend
        if share >= Decimal("0.1"):
            creep_savings = (subs_monthly * Decimal("0.3")).quantize(Decimal("0.01"))
            potential_monthly += creep_savings
            creep = EmotionalInsightData(
                pattern_type="subscription_creep",
                severity=3 if share >= Decimal("0.2") else 2,
                score=Decimal(str(min(1.0, float(share)))),
                title=f"Подписки: {subs_monthly:.0f} ₽/мес ({share * 100:.0f}% трат)",
                description=(
                    f"На подписки уходит {subs_monthly:.0f} ₽ в месяц — "
                    f"это {share * 100:.0f}% всех трат. За год набегает "
                    f"{subs_annual:.0f} ₽. Проверьте, какие из них реально нужны."
                ),
                amount=subs_monthly,
                potential_savings=creep_savings,
                evidence={
                    "monthly": str(subs_monthly),
                    "annual": str(subs_annual),
                    "count": len(sub_candidates),
                },
            )
            db.add(EmotionalPurchaseInsight(
                user_id=user_id,
                analysis_id=run.id,
                pattern_type=creep.pattern_type,
                severity=creep.severity,
                score=creep.score,
                title=creep.title,
                description=creep.description,
                amount=creep.amount,
                potential_savings=creep.potential_savings,
                evidence=creep.evidence,
            ))

    # ---------- Сводка ----------
    run.subscriptions_monthly_cost = subs_monthly.quantize(Decimal("0.01"))
    run.subscriptions_annual_cost = subs_annual
    run.emotional_total = emotional_total
    run.potential_monthly_savings = potential_monthly.quantize(Decimal("0.01"))
    run.potential_annual_savings = (
        potential_monthly * Decimal("12")
    ).quantize(Decimal("0.01"))
    run.health_score = _health_score(total_spend, subs_monthly, emotional_total)
    run.summary = {
        "top_merchants": _top_merchants(txns, 5),
        "subscriptions_count": len(sub_candidates),
        "subscriptions_known_count": sum(
            1 for c in sub_candidates if c.is_known_service
        ),
        "insights_count": len(insights),
    }

    await db.flush()
    return run