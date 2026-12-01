import pandas as pd
import datetime
import calendar

def get_plural(number, form1, form2, form5):
    n = abs(number) % 100
    n1 = n % 10
    if 10 < n < 20: return form5
    if 1 < n1 < 5: return form2
    if n1 == 1: return form1
    return form5

def categorize(desc):
    desc = str(desc).lower()
    if any(x in desc for x in ['pyaterochka', 'magnit', 'perekrestok', 'kofe', 'shaurma', 'вкусвилл']): return 'Еда'
    if any(x in desc for x in ['yandex go', 'metro', 'такси', 'метро', 'rzd']): return 'Транспорт'
    if any(x in desc for x in ['kinopoisk', 'yandex plus', 'zvuk', 'spotify', 'netflix', 'kino']): return 'Развлечения'
    if any(x in desc for x in ['fitness', 'фитнес']): return 'Спорт'
    return 'Прочее'

def analyze_finances(csv_path):
    try:
        df = pd.read_csv(csv_path)
        
        tx_count = len(df)
        total_income = float(df[df['amount'] > 0]['amount'].sum())
        total_expense = float(abs(df[df['amount'] < 0]['amount'].sum()))

        df['category'] = df['description'].apply(categorize)

        # 1. Ищем подписки
        subs_df = df[df['amount'] < 0].groupby(['description', 'amount']).size().reset_index(name='count')
        subs_df = subs_df[subs_df['count'] >= 3]

        findings = []
        total_saving = 0.0
        advices = []
        
        for _, row in subs_df.iterrows():
            amt = float(abs(row['amount']))
            total_saving += amt
            findings.append({
                'category': 'subscription',
                'occurrences': int(row['count']),
                'merchant': str(row['description']),
                'total_spent': float(amt * row['count']),
                'estimated_saving': amt,
                'reason': f"Регулярное списание {amt:,.2f} ₽ (найдено {row['count']} раз)".replace(',', ' ')
            })

        # 2. Мелкий шум
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.strftime('%Y-%m')
        expenses_df = df[df['amount'] < 0].copy()
        expenses_df['abs_amount'] = expenses_df['amount'].abs()
        small_expenses_sum = float(expenses_df[expenses_df['abs_amount'] <= 500]['abs_amount'].sum())

        # 3. Советы
        if not subs_df.empty:
            exp_name = subs_df.loc[subs_df['amount'].abs().idxmax()]['description']
            advices.append(f"Самая дорогая подписка — **{exp_name}**. Проверьте, нужна ли она вам.")
            advices.append("Проверьте студенческие тарифы на сервисы (Яндекс Плюс, Spotify) — часто есть скидка 50%.")

        if small_expenses_sum > 1500:
            advices.append(f"Вы потратили {small_expenses_sum:.0f} ₽ на мелкие покупки. Попробуйте брать обед с собой.")

        # 4. Данные для графиков
        monthly_trend = expenses_df.groupby('month')['abs_amount'].sum().round(2).to_dict()
        cat_expenses = expenses_df.groupby('category')['abs_amount'].sum().round(2).to_dict()

        # 5. ПРОГНОЗ НА СЛЕДУЮЩИЙ МЕСЯЦ
        months_sorted = sorted(monthly_trend.keys())
        forecast_amount = 0.0
        next_month_name = "След. месяц"
        
        if months_sorted:
            # Берем среднее за последние 3 месяца (или меньше, если данных мало)
            last_3_months = months_sorted[-3:]
            forecast_amount = sum(monthly_trend[m] for m in last_3_months) / len(last_3_months)
            
            # Определяем название следующего месяца
            last_month_str = months_sorted[-1] # формат 'YYYY-MM'
            dt = datetime.datetime.strptime(last_month_str, "%Y-%m")
            
            # Прибавляем один месяц
            if dt.month == 12:
                next_dt = dt.replace(year=dt.year+1, month=1)
            else:
                next_dt = dt.replace(month=dt.month+1)
                
            ru_months = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
            next_month_name = ru_months[next_dt.month - 1]

        # 6. Инсайт
        if total_saving > 2500:
            count = int(total_saving / 2500)
            insight = f"Экономия в {total_saving:.0f} ₽ — это {count} {get_plural(count, 'качественный онлайн-курс', 'качественных онлайн-курса', 'качественных онлайн-курсов')} 🎓"
        elif total_saving > 1000:
            count = int(total_saving / 1000)
            insight = f"Экономия в {total_saving:.0f} ₽ — это {count} {get_plural(count, 'билет на концерт', 'билета на концерт', 'билетов на концерт')} 🎫"
        elif total_saving > 0:
            insight = f"Экономия в {total_saving:.0f} ₽ — это поход в кино с друзьями 🍿"
        else:
            insight = "У вас пока нет забытых подписок. Отличный контроль над бюджетом! 🎉"

        top_expenses = expenses_df.nlargest(5, 'abs_amount')[['date', 'description', 'abs_amount']].copy()
        top_expenses['date'] = top_expenses['date'].dt.strftime('%d.%m.%Y')

        return {
            'total_expenses': total_expense,
            'tx_count': tx_count,
            'total_income': total_income,
            'total_saving': total_saving,
            'saving_share': round((total_saving / total_income) * 100, 1) if total_income > 0 else 0,
            'findings': findings,
            'category_expenses': cat_expenses,
            'monthly_trend': monthly_trend,
            'top_expenses': top_expenses.to_dict('records'),
            'small_expenses': small_expenses_sum,
            'insight': insight,
            'advices': advices,
            # НОВЫЕ ПОЛЯ:
            'forecast_amount': forecast_amount,
            'next_month_name': next_month_name
        }
    except Exception as e:
        return {'error': str(e)}