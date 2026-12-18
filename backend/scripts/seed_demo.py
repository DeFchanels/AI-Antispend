#!/usr/bin/env python3
"""Сид-скрипт демо-данных для фичи «Анализ выписок» (AntiSpend).

Создаёт демо-пользователя и ~350 транзакций за 12+ месяцев, в которых:
  * 4 регулярные подписки (Netflix, Яндекс Плюс, Spotify, Adobe — все из
    KNOWN_SUBSCRIPTIONS, с транзакциями, точно попадающими в допуски детектора);
  * все эмоциональные паттерны: impulse_day, weekend_splurge, vice_category,
    micro_cluster, gaming_micro;
  * доля подписок > 10% трат — чтобы сработал инсайт subscription_creep
    и health_score опустился ниже 100 (наглядно для демо).

Запуск (из корня проекта, на Windows используйте этот способ, а не Set-Content):
    docker compose run --rm --no-deps api python scripts/seed_demo.py

Опции:
    --email demo@antispend.ru   почта демо-пользователя
    --password demo1234         пароль (используется только при создании)
    --wipe                      удалить ранее созданные этим сидом транзакции
                                (source="demo_seed") и залить заново

Скрипт идемпотентен: повторный запуск без --wipe просто скажет, что данные уже есть.

После успешного запуска: войдите на фронте под demo@antispend.ru / demo1234,
откройте страницу «Анализ» и нажмите «Запустить анализ».
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import os
import random
import sys
from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable

# --- путь к backend/, чтобы `import app` работал и при запуске из scripts/ ---
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

DEMO_SOURCE = "demo_seed"
DATA_START = date(2025, 12, 1)
DATA_END = date(2026, 12, 18)


def D(x) -> Decimal:
    return Decimal(str(x))


# ---------------------------------------------------------------------------
# ЧИСТАЯ ГЕНЕРАЦИЯ ТРАНЗАКЦИЙ (не зависит от БД — можно тестировать отдельно)
# ---------------------------------------------------------------------------

def build_subscription_txns() -> list[tuple[date, Decimal, str, str]]:
    """Подписки: точные суммы и стабильные даты — детектор ловит их уверенно."""
    txns: list[tuple[date, Decimal, str, str]] = []

    # Netflix: 599 ₽ ежемесячно, 5-е число (monthly, 12 списаний)
    for m in range(1, 13):
        txns.append((date(2026, m, 5), D(599.00), "NETFLIX.COM*4471", "Подписка Netflix"))

    # Яндекс Плюс: 399 ₽ ежемесячно, 12-е число; сырая запись с юрлицом —
    # нормализатор почистит префикс ООО
    for m in range(1, 13):
        txns.append((date(2026, m, 12), D(399.00), "ООО Яндекс.Плюс", "Подписка Яндекс Плюс"))

    # Spotify: 299 ₽ еженедельно по понедельникам с 2026-01-05 (weekly, ~50 списаний)
    d = date(2026, 1, 5)
    while d <= DATA_END:
        txns.append((d, D(299.00), "Spotify AB", "Spotify Premium"))
        d += timedelta(days=7)

    # Adobe Creative Cloud: годовая подписка, два списания через год
    # (yearly требует 2 вхождения; допуск по дням ±20)
    txns.append((date(2025, 12, 10), D(1590.00), "ADOBE SYSTEMS", "Adobe — годовая подписка"))
    txns.append((date(2026, 12, 10), D(1590.00), "ADOBE SYSTEMS", "Adobe — продление подписки"))

    # Ещё четыре известных сервиса — чтобы список подписок выглядел богаче
    # и доля подписок перевалила за 10% (сработает subscription_creep)
    for m in range(1, 13):
        txns.append((date(2026, m, 7), D(299.00), "Okko", "Подписка Okko"))
        txns.append((date(2026, m, 20), D(399.00), "Кинопоиск", "Подписка Кинопоиск"))
        txns.append((date(2026, m, 2), D(199.00), "VK Музыка", "Подписка VK Музыка"))
        txns.append((date(2026, m, 27), D(499.00), "Telegram Premium", "Подписка Telegram Premium"))
        txns.append((date(2026, m, 15), D(299.00), "YouTube Premium", "Подписка YouTube Premium"))
        txns.append((date(2026, m, 3), D(199.00), "СберПрайм", "Подписка СберПрайм"))
        txns.append((date(2026, m, 9), D(199.00), "Tinkoff Pro", "Подписка Т-Банк Pro"))
        txns.append((date(2026, m, 18), D(299.00), "IVI", "Подписка IVI"))
        txns.append((date(2026, m, 11), D(199.00), "Zoom", "Подписка Zoom"))
        txns.append((date(2026, m, 22), D(599.00), "Xbox Game Pass", "Подписка Xbox"))

    return txns


def build_impulse_day_txns() -> list[tuple[date, Decimal, str, str]]:
    """Импульсный день: 24.10.2026 (суббота), один день сильно выше среднего."""
    return [
        (date(2026, 10, 24), D(14990.00), "DNS", "Наушники — импульсная покупка"),
        (date(2026, 10, 24), D(7990.00), "WILDBERRIES", "Куртка со скидкой"),
        (date(2026, 10, 24), D(3490.00), "OZON", "Мелочи для дома"),
    ]


def build_micro_cluster_txns() -> list[tuple[date, Decimal, str, str]]:
    """Кластер мелких покупок: неделя 9–15 ноября 2026, 6 покупок ≤ 1000 ₽."""
    return [
        (date(2026, 11, 9), D(890.00), "OZON", "Зарядка для телефона"),
        (date(2026, 11, 10), D(650.00), "WILDBERRIES", "Носки, набор"),
        (date(2026, 11, 11), D(340.00), "FixPrice", "Мелочи"),
        (date(2026, 11, 12), D(299.00), "Светофор", "Хозтовары"),
        (date(2026, 11, 13), D(990.00), "OZON", "Чехол для ноутбука"),
        (date(2026, 11, 15), D(890.00), "Читай-город", "Книга"),
    ]


def build_gaming_txns() -> list[tuple[date, Decimal, str, str]]:
    """Микротранзакции в играх: 4 платежа до 1000 ₽ (gaming_micro + vice).
    Суммы специально разведены, чтобы similarity-тест детектора (>=85%)
    не собрал их в регулярное списание — это эмоциональные траты, а не подписка."""
    return [
        (date(2026, 9, 14), D(499.00), "STEAM GAMES", "Скин в CS2"),
        (date(2026, 10, 3), D(899.00), "STEAM GAMES", "DLC"),
        (date(2026, 11, 20), D(299.00), "PLAYSTATION NETWORK", "Валюта в игре"),
        (date(2026, 12, 6), D(699.00), "STEAM GAMES", "Набор карточек"),
    ]


def build_daily_txns(rng: random.Random, params: dict) -> list[tuple[date, Decimal, str, str]]:
    """Фоновые траты. Параметры подобраны численным поиском так, чтобы:
      * выходные в ~1.5–1.7 раза дороже будней (weekend_splurge);
      * суммы на выходных — узкие полосы, чтобы случайно не плодить
        «импульсные дни» (день >= 2x среднего) вне задуманного;
      * плотность мелких покупок (<= 1000 ₽) держится ниже порога
        micro_cluster (>=5 за неделю), чтобы выделялась специально
        засеянная неделя 9–15 ноября;
      * vice-категории (доставка, фастфуд, игры) — ~15–25% трат."""
    txns: list[tuple[date, Decimal, str, str]] = []
    d = DATA_START
    while d <= DATA_END:
        wd = d.weekday()  # 0=пн ... 5=сб, 6=вс
        weekend = wd >= 5
        m = params["weekend"] if weekend else params["weekday"]

        if weekend:
            for key, merchant, note in (
                ("cafe", "Кофемания", "Бранч/вечер"),
                ("cinema", "Кино «Октябрь»", "Кино с друзьями"),
            ):
                p, lo, hi = m.get(key, (0.0, 0, 0))
                if p and rng.random() < p:
                    txns.append((d, D(round(rng.uniform(lo, hi), 2)), merchant, note))
        else:
            p, lo, hi = m["coffee"]
            if rng.random() < p:
                txns.append((d, D(round(rng.uniform(lo, hi), 2)), "Кофейня «Утро»", "Кофе с собой"))
            p, lo, hi = m["canteen"]
            if rng.random() < p:
                txns.append((d, D(round(rng.uniform(lo, hi), 2)), "Столовая «Мио»", "Обед"))

        # vice: доставка еды и фастфуд в любой день
        p, lo, hi = m["delivery"]
        if rng.random() < p:
            merchant = rng.choice(["Яндекс.Еда", "Самокат"])
            txns.append((d, D(round(rng.uniform(lo, hi), 2)), merchant, "Доставка еды"))
        p, lo, hi = m["fastfood"]
        if rng.random() < p:
            merchant = rng.choice(["Макдоналдс", "Додо Пицца", "Burger King"])
            txns.append((d, D(round(rng.uniform(lo, hi), 2)), merchant, "Фастфуд"))

        # продукты: суммы сильно варьируются, чтобы не похожи на подписку
        p, lo, hi = m["groceries"]
        if rng.random() < p:
            merchant = rng.choice(["Пятёрочка", "ВкусВилл", "Лента"])
            txns.append((d, D(round(rng.uniform(lo, hi), 2)), merchant, "Продукты"))

        d += timedelta(days=1)
    return txns


def build_all_transactions(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    rows = (
        build_subscription_txns()
        + build_impulse_day_txns()
        + build_micro_cluster_txns()
        + build_gaming_txns()
        + build_daily_txns(rng, DEFAULT_PARAMS)
    )
    rows.sort(key=lambda r: r[0])
    return [
        {"spent_on": d, "amount": a, "merchant": m, "note": n}
        for d, a, m, n in rows
    ]


# Параметры фоновых трат: (вероятность, минимум, максимум).
# Подобраны численным поиском по репликам детекторов так, чтобы:
#   * weekend/weekday ratio ~1.55 (weekend_splurge срабатывает, но без десятков
#     случайных "импульсных дней");
#   * засеянная неделя 9–15 ноября — лидер по мелким покупкам;
#   * доля подписок ~12% (subscription_creep срабатывает).
DEFAULT_PARAMS = {
    "weekday": {
        "coffee":    (0.200, 150, 420),
        "canteen":   (0.118, 400, 700),
        "delivery":  (0.145, 500, 1500),
        "fastfood":  (0.185, 500, 1100),
        "groceries": (0.397, 700, 2600),
    },
    "weekend": {
        "cafe":      (0.742, 1100, 1623),
        "cinema":    (0.361, 900, 1200),
        "delivery":  (0.125, 500, 1500),
        "fastfood":  (0.185, 500, 1100),
        "groceries": (0.259, 900, 2400),
    },
}


# ---------------------------------------------------------------------------
# ХЕЛПЕРЫ ОКРУЖЕНИЯ (поиск пароля-хеша и сессии без правки кода проекта)
# ---------------------------------------------------------------------------

def _hash_password(password: str) -> str:
    """Пытаемся переиспользовать функцию проекта; иначе bcrypt напрямую."""
    for mod_name, fn_name in (
        ("app.core.security", "get_password_hash"),
        ("app.core.security", "hash_password"),
        ("app.security", "get_password_hash"),
        ("app.utils.security", "get_password_hash"),
        ("app.auth.security", "get_password_hash"),
    ):
        try:
            mod = importlib.import_module(mod_name)
        except ImportError:
            continue
        fn = getattr(mod, fn_name, None)
        if callable(fn):
            return fn(password)
    try:
        import bcrypt

        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Не найдена функция хеширования пароля проекта и нет пакета bcrypt. "
            "Добавьте путь к своей функции в _hash_password()."
        ) from exc


def _get_session_factory():
    """Находит асинхронную сессию проекта или собирает свою из DATABASE_URL."""
    import app.db as app_db  # noqa: PLC0415 — импорт нужен только в рантайме

    for name in ("AsyncSessionLocal", "async_session_factory", "async_session", "session_factory"):
        factory = getattr(app_db, name, None)
        if factory is not None:
            return factory

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    engine = getattr(app_db, "engine", None)
    if engine is None:
        url = getattr(app_db, "DATABASE_URL", None) or os.getenv("DATABASE_URL")
        if not url:
            try:
                from app.core.config import settings

                url = getattr(settings, "DATABASE_URL", None) or getattr(settings, "database_url", None)
            except Exception:
                pass
        if not url:
            raise RuntimeError(
                "Не нашёл ни фабрику сессий в app.db, ни DATABASE_URL. "
                "Задайте переменную окружения DATABASE_URL."
            )
        engine = create_async_engine(url)
    return async_sessionmaker(engine, expire_on_commit=False)


# ---------------------------------------------------------------------------
# ОСНОВНАЯ ЛОГИКА
# ---------------------------------------------------------------------------

async def get_or_create_user(session, email: str, password: str):
    from app.models import User
    from sqlalchemy import select

    email_field = "email" if hasattr(User, "email") else "username"
    stmt = select(User).where(getattr(User, email_field) == email)
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user is not None:
        print(f"[seed] Пользователь {email} уже существует — используем его.")
        return user

    hashed = _hash_password(password)
    user = None
    for pw_field in ("hashed_password", "password_hash", "password"):
        try:
            user = User(**{email_field: email, pw_field: hashed})
            break
        except TypeError:
            continue
    if user is None:
        raise RuntimeError(
            "Не удалось создать User: проверьте названия полей email/пароля в модели."
        )
    session.add(user)
    await session.flush()
    print(f"[seed] Создан демо-пользователь: {email}")
    return user


async def run(email: str, password: str, wipe: bool) -> None:
    from app.models import Transaction
    from sqlalchemy import func, select

    factory = _get_session_factory()
    async with factory() as session:
        user = await get_or_create_user(session, email, password)

        stmt = select(func.count(Transaction.id)).where(
            Transaction.user_id == user.id, Transaction.source == DEMO_SOURCE
        )
        existing = (await session.execute(stmt)).scalar_one()

        if existing and not wipe:
            print(
                f"[seed] Демо-транзакций уже есть: {existing}. "
                f"Перезапустите с --wipe, чтобы пересоздать."
            )
            return

        if existing:
            rows = (await session.execute(
                select(Transaction).where(
                    Transaction.user_id == user.id, Transaction.source == DEMO_SOURCE
                )
            )).scalars().all()
            for t in rows:
                await session.delete(t)
            await session.commit()
            print(f"[seed] Удалено старых демо-транзакций: {len(rows)}")

        rows = build_all_transactions()
        for r in rows:
            session.add(
                Transaction(
                    user_id=user.id,
                    amount=r["amount"],
                    spent_on=r["spent_on"],
                    merchant=r["merchant"],
                    note=r["note"],
                    category_id=None,
                    source=DEMO_SOURCE,
                )
            )
        await session.commit()

        total = sum(r["amount"] for r in rows)
        print(
            f"[seed] Готово: создано {len(rows)} транзакций за "
            f"{DATA_START} — {DATA_END}, суммарно {total:.2f} ₽."
        )
        print("[seed] Дальше: войдите на фронте (http://localhost:3000) под "
              f"{email} и нажмите «Запустить анализ» на странице «Анализ».")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Демо-данные для фичи «Анализ выписок»")
    parser.add_argument("--email", default="demo@antispend.ru")
    parser.add_argument("--password", default="demo1234")
    parser.add_argument("--wipe", action="store_true", help="пересоздать демо-транзакции")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(run(args.email, args.password, args.wipe))
