import base64
import binascii
import uuid
from collections import Counter
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import get_current_user
from app.models import Category, Statement, Transaction
from app.schemas import StatementImportRequest, StatementOut, StatementUploadResponse
from app.services.category_classifier import classify_category
from app.services.merchant_normalizer import normalize_merchant
from app.services.statement_parser import parse_csv

router = APIRouter(prefix="/statements", tags=["statements"])

MAX_BYTES = 5 * 1024 * 1024
CENT = Decimal("0.01")


def _norm(merchant: str | None) -> str:
    return normalize_merchant(merchant) if merchant else ""


def _key(spent_on, amount, merchant: str | None):
    return (spent_on, Decimal(amount).quantize(CENT), _norm(merchant))


async def _category_map(db: AsyncSession, user_id) -> dict[str, uuid.UUID]:
    slug_col = getattr(Category, "slug", None)
    if slug_col is None:
        return {}
    stmt = select(Category)
    owner_col = getattr(Category, "user_id", None)
    if owner_col is not None:
        stmt = stmt.where(or_(owner_col == user_id, owner_col.is_(None)))
    rows = (await db.execute(stmt)).scalars().all()
    result: dict[str, uuid.UUID] = {}
    for c in rows:
        slug = getattr(c, "slug", None)
        if slug and (slug not in result or getattr(c, "user_id", None) == user_id):
            result[slug] = c.id
    return result


@router.post("/import", response_model=StatementUploadResponse)
async def import_statement(
    payload: StatementImportRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    filename = (payload.filename or "statement.csv").strip()[:512]
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Поддерживается только CSV")

    try:
        data = base64.b64decode(payload.content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Файл повреждён при передаче")
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Файл пустой")
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Файл больше 5 МБ")

    statement = Statement(
        user_id=user.id,
        filename=filename,
        file_format="csv",
        status="pending",
        transactions_count=0,
    )
    db.add(statement)
    await db.flush()

    try:
        parsed = parse_csv(data, filename)
    except Exception as exc:  # noqa: BLE001
        statement.status = "failed"
        statement.error = str(exc)[:2000]
        await db.commit()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Не удалось разобрать файл: {exc}")

    if not parsed.transactions:
        msg = "; ".join(parsed.warnings) or "В файле не найдено операций"
        statement.status = "failed"
        statement.bank = parsed.bank
        statement.error = msg[:2000]
        await db.commit()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, msg)

    existing_rows = (
        await db.execute(
            select(Transaction.spent_on, Transaction.amount, Transaction.merchant).where(
                Transaction.user_id == user.id,
                Transaction.source == "import",
            )
        )
    ).all()
    existing = Counter(_key(r.spent_on, r.amount, r.merchant) for r in existing_rows)

    categories = await _category_map(db, user.id)

    imported = 0
    skipped = 0
    dates = []
    for tx in parsed.transactions:
        if tx.is_income:
            skipped += 1
            continue
        key = _key(tx.spent_on, tx.amount, tx.merchant)
        if existing[key] > 0:
            existing[key] -= 1
            skipped += 1
            continue
        slug = classify_category(_norm(tx.merchant))
        db.add(
            Transaction(
                user_id=user.id,
                amount=tx.amount,
                spent_on=tx.spent_on,
                merchant=tx.merchant[:255],
                note=None,
                category_id=categories.get(slug),
                source="import",
            )
        )
        imported += 1
        dates.append(tx.spent_on)

    all_dates = [t.spent_on for t in parsed.transactions]
    statement.status = "parsed"
    statement.bank = parsed.bank
    statement.transactions_count = imported
    statement.period_start = min(all_dates)
    statement.period_end = max(all_dates)

    await db.commit()
    await db.refresh(statement)

    return StatementUploadResponse(
        statement=StatementOut.model_validate(statement),
        imported_count=imported,
        skipped_count=skipped,
        warnings=parsed.warnings,
    )


@router.get("", response_model=list[StatementOut])
async def list_statements(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(Statement)
            .where(Statement.user_id == user.id)
            .order_by(Statement.created_at.desc())
            .limit(min(max(limit, 1), 200))
        )
    ).scalars().all()
    return [StatementOut.model_validate(s) for s in rows]


@router.get("/{statement_id}", response_model=StatementOut)
async def get_statement(
    statement_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    s = (
        await db.execute(
            select(Statement).where(Statement.id == statement_id, Statement.user_id == user.id)
        )
    ).scalar_one_or_none()
    if s is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Выписка не найдена")
    return StatementOut.model_validate(s)