import csv
import io
import uuid
from fastapi.responses import Response
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.deps import get_current_user
from app.models import AnalysisRun, User
from app.schemas import AnalysisRunOut, RunAnalysisRequest
from app.services.analysis_orchestrator import run_analysis

router = APIRouter(prefix="/analysis", tags=["analysis"])

_EAGER = (
    selectinload(AnalysisRun.subscriptions),
    selectinload(AnalysisRun.insights),
)


async def _load_with_relations(db: AsyncSession, analysis_id: uuid.UUID) -> AnalysisRun:
    result = await db.execute(
        select(AnalysisRun).options(*_EAGER).where(AnalysisRun.id == analysis_id)
    )
    obj = result.scalar_one_or_none()
    if obj is None:
        raise HTTPException(404, "Анализ не найден")
    return obj


@router.post("/run", response_model=AnalysisRunOut)
async def run(
    body: RunAnalysisRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    analysis = await run_analysis(db, user.id, body.period_start, body.period_end)
    analysis_id = analysis.id
    await db.commit()
    return await _load_with_relations(db, analysis_id)


@router.get("/latest", response_model=AnalysisRunOut)
async def latest(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AnalysisRun)
        .options(*_EAGER)
        .where(AnalysisRun.user_id == user.id)
        .order_by(AnalysisRun.created_at.desc())
        .limit(1)
    )
    analysis = result.scalar_one_or_none()
    if analysis is None:
        raise HTTPException(404, "Нет анализов. Запустите POST /analysis/run.")
    return analysis


@router.get("/runs", response_model=list[AnalysisRunOut])
async def list_runs(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AnalysisRun)
        .options(*_EAGER)
        .where(AnalysisRun.user_id == user.id)
        .order_by(AnalysisRun.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/{analysis_id}", response_model=AnalysisRunOut)
async def get_one(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AnalysisRun)
        .options(*_EAGER)
        .where(AnalysisRun.id == analysis_id, AnalysisRun.user_id == user.id)
    )
    analysis = result.scalar_one_or_none()
    if analysis is None:
        raise HTTPException(404, "Анализ не найден")
    return analysis


@router.get("/{analysis_id}/export")
async def export_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    analysis = await get_one(analysis_id, db, user)

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Тип", "Название", "Сумма", "Период/Описание", "Экономия"])

    for s in analysis.subscriptions:
        writer.writerow([
            "Подписка",
            s.merchant_display,
            f"{s.amount:.2f}",
            f"{s.interval} × {s.occurrences}",
            f"{s.annual_cost:.2f}",
        ])

    for i in analysis.insights:
        writer.writerow([
            "Эмоциональная трата",
            i.title,
            f"{i.amount:.2f}",
            i.description,
            f"{i.potential_savings:.2f}",
        ])

    # utf-8-sig = BOM в начале, чтобы Excel открыл кириллицу без кракозябр
    csv_bytes = buf.getvalue().encode("utf-8-sig")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="analysis-{analysis_id}.csv"'
        },
    )