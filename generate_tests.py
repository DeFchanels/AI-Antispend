import pandas as pd
import random
from datetime import datetime, timedelta
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Подключение шрифта для PDF
try:
    pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/Arial.ttf'))
    FONT_NAME = 'Arial'
except:
    FONT_NAME = 'Helvetica'

random.seed(42) # Фиксируем сид, чтобы данные были одинаковыми при каждом запуске

# Словари для генерации реалистичных трат
shops = ["PYATEROCHKA", "MAGNIT", "PERERESTOK", "VKUSVILL", "LENTA"]
fastfood = ["KFC", "BURGER KING", "VKUSNO I TOCHKA", "DODO PIZZA", "SHAURMA 24"]
transport = ["YANDEX GO", "METRO", "TAXI MOSCOW"]
entertainment = ["KINOPOISK", "STEAM", "VK MUZYKA"]
other = ["WILDBERRIES", "OZON", "APTEKA", "SPORTMASTER"]

def generate_month_data(year, month, is_fitness_active=False):
    data = []
    
    # Регулярные подписки (в одни и те же числа)
    data.append((f"05.{month:02d}.{year}", "YANDEX PLUS", "-399,00"))
    data.append((f"10.{month:02d}.{year}", "ZVUK", "-199,00"))
    data.append((f"15.{month:02d}.{year}", "ONLINE-KINO", "-299,00"))
    if is_fitness_active:
        data.append((f"12.{month:02d}.{year}", "FITNESS CLUB", "-2500,00"))
    
    # Стипендия и подработка (приход)
    data.append((f"25.{month:02d}.{year}", "STIPENDIA", "35000,00"))
    data.append((f"20.{month:02d}.{year}", "FREELANCE", f"{random.randint(5000, 15000)},00"))

    # Крупные импульсивные покупки (1-2 в месяц)
    big_buy = random.choice(["SMART WATCH", "NEW SNEAKERS", "AIRPODS", "MONITOR 27"])
    data.append((f"{random.randint(1,28):02d}.{month:02d}.{year}", big_buy, f"-{random.randint(5000, 25000)},00"))

    # Ежедневные случайные траты (150-180 штук)
    for day in range(1, 29):
        # Иногда пропускаем день (студент ничего не покупал)
        if random.random() < 0.1: continue
        
        # 2-4 траты в день
        for _ in range(random.randint(1, 3)):
            choice = random.random()
            
            if choice < 0.4: # Еда
                shop = random.choice(shops)
                amt = random.uniform(200, 2500)
            elif choice < 0.7: # Фастфуд/Кафе
                shop = random.choice(fastfood)
                amt = random.uniform(300, 1200)
            elif choice < 0.85: # Транспорт
                shop = random.choice(transport)
                amt = random.uniform(50, 450)
            elif choice < 0.95: # Развлечения
                shop = random.choice(entertainment)
                amt = random.uniform(199, 800)
            else: # Прочее
                shop = random.choice(other)
                amt = random.uniform(400, 4000)
                
            # Добавляем случайный номер к магазину (как в выписке банка)
            if shop in shops or shop in fastfood:
                shop = f"{shop} {random.randint(100, 9999)}"
                
            date_str = f"{day:02d}.{month:02d}.{year}"
            amount_str = f"-{amt:.2f}".replace('.', ',')
            data.append((date_str, shop, amount_str))
            
    # Сортируем по дате
    data.sort(key=lambda x: datetime.strptime(x[0], "%d.%m.%Y"))
    return data

if __name__ == '__main__':
    # Генерируем данные за 3 месяца
    aug_data = generate_month_data(2025, 8, is_fitness_active=False)
    sep_data = generate_month_data(2025, 9, is_fitness_active=True)
    oct_data = generate_month_data(2025, 10, is_fitness_active=True)


    # --- 1. ГЕНЕРАЦИЯ CSV (Август) ---
    df_csv = pd.DataFrame(aug_data, columns=["Дата операции", "Описание", "Сумма"])
    df_csv.to_csv("test_data/test_august.csv", index=False, sep=';', encoding='utf-8-sig')
    print(f"✅ Создан test_august.csv (строк: {len(df_csv)})")


    # --- 2. ГЕНЕРАЦИЯ EXCEL (Сентябрь) ---
    # Переводим в английские заголовки и ISO-даты для теста конвертера
    df_xlsx = pd.DataFrame(sep_data, columns=["Date", "Description", "Amount"])
    # Меняем формат даты для Excel
    df_xlsx['Date'] = pd.to_datetime(df_xlsx['Date'], format='%d.%m.%Y').dt.strftime('%Y-%m-%d')
    df_xlsx.to_excel("test_data/test_september.xlsx", index=False, engine='openpyxl')
    print(f"✅ Создан test_september.xlsx (строк: {len(df_xlsx)})")


    # --- 3. ГЕНЕРАЦИЯ PDF (Октябрь) ---
    # Для PDF сделаем таблицу в русском стиле
    pdf_data = [["Дата", "Описание", "Сумма"]]
    pdf_data.extend(oct_data)

    doc = SimpleDocTemplate("test_data/test_october.pdf", pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    table = Table(pdf_data, colWidths=[80, 250, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
    ]))
    doc.build([table])
    print(f"✅ Создан test_october.pdf (страниц: ~4-5)")

    print("\n🎉 Все большие тестовые файлы готовы! Общий объем данных: ~500 транзакций.")


