"""Категоризация мерчантов по правилам (без AI)."""

CATEGORY_RULES: dict[str, tuple[str, ...]] = {
    "food_delivery": (
        "доставка", "delivery", "яндекс еда", "yandex eda",
        "dodo", "sushiwok", "sushi wok",
    ),
    "groceries": (
        "пятерочка", "пятёрочка", "магнит", "лента", "ашан",
        "перекресток", "вкусвилл", "sbermarket",
    ),
    "transport": (
        "метро", "такси", "taxi", "uber", "яндекс го", "yandex go",
        "каршеринг", "азс", "лукойл", "газпромнефть",
    ),
    "gaming": (
        "steam", "playstation", "xbox", "epic games", "riot", "game",
    ),
    "subscriptions": (
        "netflix", "spotify", "yandex plus", "apple", "google play",
        "ivi", "kinopoisk", "okko", "vk music", "telegram premium",
    ),
    "alcohol": (
        "алкоголь", "вино", "пиво", "бар", "pub", "wine", "beer",
    ),
    "fastfood": (
        "kfc", "burger", "макдоналдс", "mcdonald", "фастфуд", "dodo",
    ),
    "impulse_retail": (
        "wildberries", "ozon", "aliexpress", "маркет",
    ),
    "pharmacy": ("аптека", "ригла"),
    "cafes": ("кафе", "coffee", "кофе", "старбакс", "surf coffee"),
}


def classify_category(merchant_normalized: str) -> str:
    """Возвращает slug категории. Если не подошло ни одно правило — 'other'."""
    m = (merchant_normalized or "").lower()
    for cat, kws in CATEGORY_RULES.items():
        if any(k in m for k in kws):
            return cat
    return "other"