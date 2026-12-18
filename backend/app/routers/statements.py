import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import get_current_user
from app.models import Category, Statement, Transaction, User
from app.schemas import StatementOut, StatementUploadResponse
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


@router.post("/upload", response_model=StatementUploadResponse)
async def upload_statement(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(400, "Нет имени файла")
    filename = file.filename.strip()[:512]
    if not filename.lower().endswith(".csv"):
        raise HTTPException(400, "Поддерживается только CSV")

    data = await file.read()
    if not data:
        raise HTTPException(400, "Файл пустой")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Файл больше 5 МБ")

    statement = Statement(
        user_id=user.id,
        tenant_id=getattr(user, "tenant_id", None),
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
        raise HTTPException(422, f"Не удалось разобрать файл: {exc}") from exc

    if not parsed.transactions:
        msg = "; ".join(parsed.warnings) or "В файле не найдено операций"
        statement.status = "failed"
        statement.bank = parsed.bank
        statement.error = msg[:2000]
        await db.commit()
        raise HTTPException(422, msg)

    existing_rows = (
        await db.execute(
            select(Transaction.spent_on, Transaction.amount, Transaction.merchant).where(
                Transaction.user_id == user.id,
                Transaction.source == "import",
            )
        )
    ).all()
    existing_keys = {_key(r[0], r[1], r[2]) for r in existing_rows}

    cats = await _category_map(db, user.id)
    imported = 0
    skipped = 0
    dates: list = []

    for pt in parsed.transactions:
        if pt.is_income:
            skipped += 1
            continue

        key = _key(pt.spent_on, pt.amount, pt.merchant)
        if key in existing_keys:
            skipped += 1
            continue

        merchant_norm = normalize_merchant(pt.merchant)
        cat_slug = classify_category(merchant_norm)
        category_id = cats.get(cat_slug)

        db.add(
            Transaction(
                user_id=user.id,
                tenant_id=getattr(user, "tenant_id", None),
                category_id=category_id,
                amount=pt.amount,
                currency="RUB",
                spent_on=pt.spent_on,
                merchant=merchant_norm,
                note=getattr(pt, "bank_category", None),
                source="import",
            )
        )
        existing_keys.add(key)
        imported += 1
        dates.append(pt.spent_on)

    statement.status = "parsed"
    statement.bank = parsed.bank
    statement.transactions_count = imported
    if dates:
        statement.period_start = min(dates)
        statement.period_end = max(dates)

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
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Statement)
        .where(Statement.user_id == user.id)
        .order_by(Statement.created_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())


@router.get("/{statement_id}", response_model=StatementOut)
async def get_statement(
    statement_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Statement).where(
            Statement.id == statement_id,
            Statement.user_id == user.id,
        )
    )
    statement = result.scalar_one_or_none()
    if statement is None:
        raise HTTPException(404, "Выписка не найдена")
    return statement