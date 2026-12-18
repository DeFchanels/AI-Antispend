"""Демо-данные: пользователь + транзакции с подписками и эмоциональными тратами."""
import asyncio
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Category, Transaction, User


async def main() -> None:
    async with SessionLocal() as db:
        # пользователь
        user = (await db.execute(select(User).limit(1))).scalar_one_or_none()
        if user is None:
            user = User(email="demo@antispend.local", display_name="Demo")
            db.add(user)
            await db.flush()

        # категории
        cat_map = {}
        for slug in ("subscriptions", "food_delivery", "gaming", "groceries"):
            cat = (
                await db.execute(
                    select(Category).where(Category.slug == slug).limit(1)
                )
            ).scalar_one_or_none()
            if cat is None:
                cat = Category(slug=slug, name=slug, user_id=user.id)
                db.add(cat)
                await db.flush()
            cat_map[slug] = cat.id

        today = date.today()
        rows = []

        # Netflix × 3
        for i in range(3):
            rows.append((today - timedelta(days=30 * (2 - i)), Decimal("799"), "netflix", "subscriptions"))

        # Яндекс Плюс × 3
        for i in range(3):
            rows.append((today - timedelta(days=30 * (2 - i)), Decimal("299"), "яндекс плюс", "subscriptions"))

        # Steam × 3 в один день
        for amt in ("299", "199", "99"):
            rows.append((today - timedelta(days=10), Decimal(amt), "steam", "gaming"))

        # Яндекс Еда × 3
        for i in range(3):
            rows.append((today - timedelta(days=15 + i * 7), Decimal("1200"), "яндекс еда", "food_delivery"))

        # Пятёрочка × 4
        for i in range(4):
            rows.append((today - timedelta(days=5 + i * 10), Decimal("900"), "пятерочка", "groceries"))

        for spent_on, amount, merchant, slug in rows:
            db.add(
                Transaction(
                    user_id=user.id,
                    category_id=cat_map.get(slug),
                    amount=amount,
                    spent_on=spent_on,
                    merchant=merchant,
                    source="seed",
                )
            )

        await db.commit()
        print("Demo data seeded")


if __name__ == "__main__":
    asyncio.run(main())