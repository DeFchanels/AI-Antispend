import requests

def get_ai_advice(stats):
    income = stats.get('total_income', 0)
    expense = stats.get('total_expenses', 0)
    saving = stats.get('total_saving', 0)
    small_exp = stats.get('small_expenses', 0)
    
    cats = stats.get('category_expenses', {})
    cats_str = ", ".join([f"{k}: {v}₽" for k, v in cats.items()])
    subs = stats.get('findings', [])
    subs_str = ", ".join([f"{s['merchant']} ({s['estimated_saving']}₽)" for s in subs[:3]])

    prompt = f"""Ты — профессиональный финансовый аналитик.
Данные студента:
Доходы: {income} ₽, Расходы: {expense} ₽.
Подписки: {saving} ₽ ({subs_str}).
Мелкие траты (до 500 ₽): {small_exp} ₽.
Категории: {cats_str}.
Напиши структурированный отчет (3 пункта): 1. Анализ баланса. 2. Болевые точки. 3. Стратегия экономии.
Без приветствий, с эмодзи и markdown-выделением."""

    try:
        # Пытаемся достучаться до Олламы (таймаут 15 секунд)
        response = requests.post('http://127.0.0.1:11434/api/generate', json={
            "model": "qwen2.5-coder:7b",
            "prompt": prompt,
            "stream": False,
            "think": False
        }, timeout=15)
        
        # Если ответ пустой или с ошибкой - кидаем исключение
        if response.status_code != 200:
            raise Exception("Ollama error")
        return response.json().get('response', '').strip()
        
    except Exception:
        # РЕЗЕРВНЫЙ ВАРИАНТ (если Оллама выключена или зависла)
        fallback = f"**1. Анализ баланса:**\nВаш доход составляет {income:,.0f} ₽. Общие расходы: {expense:,.0f} ₽. "
        if income > 0:
            balance_pct = round((expense / income) * 100)
            fallback += f"Вы тратите {balance_pct}% от всех поступлений. "
        
        fallback += f"\n\n**2. Болевые точки:**\n"
        if saving > 0:
            fallback += f"Скрытые подписки съедают {saving:,.0f} ₽ каждый месяц. Основной удар приходится на: {subs_str}.\n"
        if small_exp > 2000:
            fallback += f"Огромная утечка — мелкие траты (до 500 ₽). Вы потратили на них {small_exp:,.0f} ₽!\n"
            
        fallback += f"\n**3. Стратегия экономии:**\n"
        fallback += "- Отмените неиспользуемые сервисы из списка выше.\n"
        fallback += "- Установите лимит на мелкие перекусы и кофе.\n"
        fallback += "- Проверьте наличие студенческих скидок на ваши подписки."
        
        return fallback.replace(',', ' ')