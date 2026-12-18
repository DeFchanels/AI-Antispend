from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import get_admin_user
from app.models import AnalysisRun, DetectedSubscription, User
from app.schemas import AdminAnalysisStats

router = APIRouter(prefix="/admin/analytics", tags=["admin-analytics"])


@router.get("/stats", response_model=AdminAnalysisStats)
async def stats(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    total = (await db.execute(select(func.count()).select_from(AnalysisRun))).scalar() or 0

    avg_score = (
        await db.execute(select(func.avg(AnalysisRun.health_score)))
    ).scalar()

    rows = (
        await db.execute(
            select(
                DetectedSubscription.merchant_display,
                func.count(DetectedSubscription.id).label("cnt"),
            )
            .group_by(DetectedSubscription.merchant_display)
            .order_by(func.count(DetectedSubscription.id).desc())
            .limit(5)
        )
    ).all()

    top = [{"merchant": r[0], "count": r[1]} for r in rows]

    return AdminAnalysisStats(
        total_runs=total,
        avg_health_score=float(avg_score) if avg_score is not None else None,
        top_subscriptions=top,
    )