from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, Field

CENT = Decimal("0.01")

ENCODINGS = ("utf-8-sig", "cp1251", "latin-1")

DATE_KEYS = ("дата операции", "дата транзакции", "дата платежа", "дата", "date", "transaction date")
AMOUNT_KEYS = ("сумма операции", "сумма в валюте счета", "сумма платежа", "сумма", "amount", "sum")
DEBIT_KEYS = ("расход", "списание", "дебет", "debit", "withdrawal")
CREDIT_KEYS = ("приход", "зачисление", "поступление", "кредит", "credit", "deposit")
MERCHANT_KEYS = (
    "описание", "описание операции", "назначение платежа", "контрагент", "получатель",
    "место совершения", "merchant", "description", "payee", "назначение",
)
CATEGORY_KEYS = ("категория", "category")
STATUS_KEYS = ("статус", "status")
EXCLUDE_WORDS = ("кэшбэк", "кешбэк", "бонус", "комисс", "cashback", "fee", "округлен")
FAILED_STATUSES = ("failed", "declined", "отклонена", "отменена", "ошибка")

DATE_FORMATS = (
    "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y", "%d.%m.%y",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d",
    "%d/%m/%Y", "%d-%m-%Y",
)


class ParsedTransaction(BaseModel):
    spent_on: date
    amount: Decimal  # всегда положительная
    merchant: str
    is_income: bool = False
    bank_category: str | None = None


class ParseResult(BaseModel):
    bank: str | None = None
    transactions: list[ParsedTransaction] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def _decode(data: bytes) -> str:
    for enc in ENCODINGS:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _norm_header(h: str) -> str:
    h = (h or "").strip().strip('"').lower().replace("ё", "е")
    return re.sub(r"\s+", " ", h)


def _find_col(headers: list[str], keys: tuple[str, ...], exclude: bool = False) -> int | None:
    def allowed(h: str) -> bool:
        return not (exclude and any(w in h for w in EXCLUDE_WORDS))

    for key in keys:
        for i, h in enumerate(headers):
            if h == key and allowed(h):
                return i
    for key in keys:
        for i, h in enumerate(headers):
            if key in h and allowed(h):
                return i
    return None


def _detect_delimiter(text: str) -> str:
    sample = [ln for ln in text.splitlines()[:30] if ln.strip()]
    joined = "\n".join(sample)
    counts = {d: joined.count(d) for d in (";", ",", "\t")}
    return max(counts, key=counts.get) if any(counts.values()) else ","


def parse_date(raw: str) -> date | None:
    s = (raw or "").strip().strip('"')
    if not s:
        return None
    candidates = [s, s.split()[0], s[:10]]
    for c in candidates:
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(c, fmt).date()
            except ValueError:
                continue
    return None


def parse_amount(raw: str) -> Decimal | None:
    s = (raw or "").strip().strip('"')
    if not s:
        return None
    s = s.replace("\u2212", "-").replace("\xa0", "").replace("\u202f", "").replace(" ", "")
    s = re.sub(r"(?i)(₽|rub|руб\.?|р\.)", "", s)
    if "," in s and "." in s:
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    s = s.replace("+", "")
    try:
        return Decimal(s).quantize(CENT)
    except InvalidOperation:
        return None


def _detect_bank(headers: list[str], filename: str) -> str:
    hs = " | ".join(headers)
    fn = (filename or "").lower()
    if "mcc" in hs or "кэшбэк" in hs or "tinkoff" in fn or "tbank" in fn or "тинькофф" in fn:
        return "tinkoff"
    if "sber" in fn or "сбер" in fn:
        return "sberbank"
    if "alfa" in fn or "альфа" in fn:
        return "alfa"
    return "generic"


def parse_csv(data: bytes, filename: str = "") -> ParseResult:
    result = ParseResult()
    text = _decode(data)
    if not text.strip():
        result.warnings.append("Файл пустой")
        return result

    delimiter = _detect_delimiter(text)
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))

    header_idx = None
    headers: list[str] = []
    date_i = amount_i = debit_i = credit_i = None
    for idx, row in enumerate(rows[:30]):
        hs = [_norm_header(c) for c in row]
        d_i = _find_col(hs, DATE_KEYS)
        a_i = _find_col(hs, AMOUNT_KEYS, exclude=True)
        db_i = _find_col(hs, DEBIT_KEYS, exclude=True)
        cr_i = _find_col(hs, CREDIT_KEYS, exclude=True)
        if d_i is not None and (a_i is not None or db_i is not None):
            header_idx, headers = idx, hs
            date_i, amount_i, debit_i, credit_i = d_i, a_i, db_i, cr_i
            break

    if header_idx is None:
        result.warnings.append(
            "Не найдены колонки с датой и суммой. Нужны заголовки вида «Дата операции», «Сумма», «Описание»."
        )
        return result

    merchant_i = _find_col(headers, MERCHANT_KEYS)
    category_i = _find_col(headers, CATEGORY_KEYS)
    status_i = _find_col(headers, STATUS_KEYS)
    result.bank = _detect_bank(headers, filename)

    raw: list[tuple[date, Decimal, str, str | None]] = []
    bad_rows = 0
    for line_no, row in enumerate(rows[header_idx + 1:], start=header_idx + 2):
        if not row or all(not c.strip() for c in row):
            continue

        def cell(i: int | None) -> str:
            return row[i].strip() if i is not None and i < len(row) else ""

        if cell(status_i).lower() in FAILED_STATUSES:
            continue

        d = parse_date(cell(date_i))
        if d is None:
            bad_rows += 1
            if bad_rows <= 5:
                result.warnings.append(f"Строка {line_no}: не распознана дата «{cell(date_i)}»")
            continue

        if amount_i is not None:
            amt = parse_amount(cell(amount_i))
        else:
            debit = parse_amount(cell(debit_i))
            credit = parse_amount(cell(credit_i))
            if debit:
                amt = -abs(debit)
            elif credit:
                amt = abs(credit)
            else:
                amt = None

        if amt is None or amt == 0:
            bad_rows += 1
            if bad_rows <= 5:
                result.warnings.append(f"Строка {line_no}: не распознана сумма")
            continue

        merchant = cell(merchant_i) or cell(category_i) or "Без описания"
        raw.append((d, amt, merchant, cell(category_i) or None))

    if bad_rows > 5:
        result.warnings.append(f"…и ещё {bad_rows - 5} строк с ошибками")

    has_negative = any(a < 0 for _, a, _, _ in raw)
    if raw and not has_negative:
        result.warnings.append("В файле нет отрицательных сумм — все операции считаются расходами")

    for d, a, m, c in raw:
        result.transactions.append(
            ParsedTransaction(
                spent_on=d,
                amount=abs(a),
                merchant=m,
                is_income=(a > 0) if has_negative else False,
                bank_category=c,
            )
        )
    return result