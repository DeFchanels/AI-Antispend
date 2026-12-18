"""Нормализация названий мерчантов + словарь известных подписок."""
import re
from typing import Optional

KNOWN_SUBSCRIPTIONS: dict[str, dict] = {
    "netflix": {"display": "Netflix", "cancel_url": "https://www.netflix.com/cancelplan",
                "hint": "Аккаунт → Отменить подписку."},
    "spotify": {"display": "Spotify", "cancel_url": "https://www.spotify.com/account/subscription/",
                "hint": "Страница подписки в аккаунте."},
    "yandex plus": {"display": "Яндекс Плюс", "cancel_url": "https://plus.yandex.ru/",
                    "hint": "Управление подпиской в Плюсе."},
    "plus": {
    "display": "Яндекс Плюс",
    "cancel_url": "https://plus.yandex.ru/",
    "hint": "Управление подпиской в Плюсе.",
},
    "apple": {"display": "Apple", "cancel_url": "https://apps.apple.com/account/subscriptions",
              "hint": "Настройки iPhone → Apple ID → Подписки."},
    "google play": {"display": "Google Play", "cancel_url": "https://play.google.com/store/account/subscriptions",
                    "hint": "Google Play → Подписки."},
    "kinopoisk": {"display": "Кинопоиск", "cancel_url": "https://www.kinopoisk.ru/",
                  "hint": "Управление подпиской в профиле."},
    "ivi": {"display": "IVI", "cancel_url": "https://www.ivi.ru/",
            "hint": "Отмена в личном кабинете."},
    "okko": {"display": "Okko", "cancel_url": "https://okko.tv/",
             "hint": "Отмена в личном кабинете."},
    "tinkoff pro": {"display": "Tinkoff Pro", "cancel_url": "https://www.tinkoff.ru/",
                    "hint": "Отмена в приложении банка."},
    "sber prime": {"display": "СберПрайм", "cancel_url": "https://www.sberbank.ru/",
                   "hint": "Отмена в СберБанк Онлайн."},
    "youtube premium": {"display": "YouTube Premium",
                        "cancel_url": "https://www.youtube.com/paid_memberships",
                        "hint": "Настройки аккаунта."},
    "vk music": {"display": "VK Музыка", "cancel_url": "https://vk.com/music",
                 "hint": "Раздел подписок VK."},
    "telegram premium": {"display": "Telegram Premium", "cancel_url": "https://telegram.org/",
                         "hint": "Настройки Telegram."},
    "chatgpt": {"display": "ChatGPT Plus", "cancel_url": "https://chat.openai.com/",
                "hint": "Настройки аккаунта OpenAI."},
    "zoom": {"display": "Zoom", "cancel_url": "https://zoom.us/billing",
             "hint": "Раздел Billing."},
    "adobe": {"display": "Adobe", "cancel_url": "https://account.adobe.com/plans",
              "hint": "Управление планом."},
    "playstation": {"display": "PlayStation Plus", "cancel_url": "https://www.playstation.com/",
                    "hint": "Настройки аккаунта PSN."},
    "xbox": {"display": "Xbox Game Pass", "cancel_url": "https://account.microsoft.com/services",
             "hint": "Подписки Microsoft."},
}

_STRIP_RE = re.compile(r"[^a-zа-я0-9]+", re.IGNORECASE)
_MULTISPACE_RE = re.compile(r"\s+")


def normalize_merchant(raw: str) -> str:
    """'OOO YANDEX*1234 12.01.2024' -> 'yandex'."""
    if not raw:
        return "unknown"
    s = raw.lower().strip()
    s = re.sub(r"^(ooo|ооо|ip|ип|ao|ао|pao|пао|zao|зао)\s+", "", s)
    s = re.sub(r"\*+\d+", "", s)
    s = re.sub(r"\b[a-z0-9]{6,}\b", "", s)
    s = re.sub(r"\d{1,2}[./-]\d{1,2}([./-]\d{2,4})?", "", s)
    s = re.sub(r"\d+[.,]\d{2}", "", s)
    s = _STRIP_RE.sub(" ", s)
    s = _MULTISPACE_RE.sub(" ", s).strip()
    return s or "unknown"


def detect_known_service(merchant_normalized: str) -> tuple[bool, Optional[dict]]:
    m = merchant_normalized
    for key, meta in KNOWN_SUBSCRIPTIONS.items():
        if key in m or key.replace(" ", "") in m.replace(" ", ""):
            return True, meta
    return False, None


def display_name(merchant_normalized: str) -> str:
    is_known, meta = detect_known_service(merchant_normalized)
    if is_known and meta:
        return meta["display"]
    if not merchant_normalized or merchant_normalized == "unknown":
        return "Неизвестно"
    return " ".join(w.capitalize() for w in merchant_normalized.split())