import argparse
import pandas as pd
import re

def convert_bank_statement(input_path, output_path) -> int:
    df = None
    # Пробуем разные кодировки
    for enc in ['utf-8-sig', 'utf-8', 'cp1251']:
        try:
            df = pd.read_csv(input_path, sep=None, engine='python', encoding=enc)
            break
        except Exception:
            continue
    
    if df is None:
        raise ValueError("Не удалось прочитать файл. Проверьте кодировку.")

    # Приводим названия колонок к нижнему регистру для поиска
    cols = {c.lower().strip(): c for c in df.columns}

    date_col = next((c for c in cols if any(x in c for x in ['date', 'дата'])), None)
    desc_col = next((c for c in cols if any(x in c for x in ['description', 'описание', 'назначение', 'merchant'])), None)
    amt_col = next((c for c in cols if any(x in c for x in ['amount', 'сумма'])), None)

    if not all([date_col, desc_col, amt_col]):
        raise ValueError(f"Не удалось найти нужные колонки. Доступные: {list(df.columns)}")

    # Оставляем только нужные колонки и переименовываем
    df = df[[cols[date_col], cols[desc_col], cols[amt_col]]].copy()
    df.columns = ['date', 'description', 'amount']

    # Функция очистки суммы: убирает буквы, пробелы, меняет запятую на точку
    def clean_amount(val):
        if pd.isna(val): return None
        val_str = str(val).replace(' ', '').replace(',', '.').replace('₽', '')
        val_clean = re.sub(r'[^\d.-]', '', val_str) # оставляем только цифры, точку и минус
        try:
            return float(val_clean)
        except ValueError:
            return None # Если получился бред (как 'abc'), возвращаем None

    df['amount'] = df['amount'].apply(clean_amount)

    # Очистка даты
    df['date'] = pd.to_datetime(df['date'], errors='coerce', dayfirst=True).dt.strftime('%Y-%m-%d')

    # Удаляем строки, где дата или сумма не распознались
    df = df.dropna(subset=['date', 'amount'])

    # Сохраняем результат
    df.to_csv(output_path, index=False, encoding='utf-8', float_format='%.2f')
    return len(df)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    count = convert_bank_statement(args.input, args.output)
    print(f"Converted {count} rows")