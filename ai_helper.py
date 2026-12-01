import urllib.request
import json
import re
import sys

# Промпты для Ollama (жестко заданы, чтобы модель не ошибалась)
PROMPTS = {
    "converter.py": """Write a Python script converter.py using pandas. 
Define a function convert_bank_statement(input_path, output_path) -> int. 
1. Read input CSV, try encodings 'utf-8-sig', 'utf-8', 'cp1251'.
2. Auto-detect columns case-insensitive: date (дата, дата операции, date), description (описание, назначение, merchant), amount (сумма, amount).
3. If debit/credit columns exist, merge them (expenses negative, credits positive). If one amount column, clean it (remove spaces, ruble sign, replace comma with dot).
4. Date: pd.to_datetime(dayfirst=True, errors='coerce'). Format as string 'YYYY-MM-DD'.
5. Drop rows with NaN date or amount.
6. Save to output_path with columns date, description, amount, encoding 'utf-8', float_format='%.2f', index=False.
7. Return len(df).
8. Include argparse with --input and --output, and a __main__ block.
Do NOT use try/except pass. Return ONLY Python code, no markdown.""",

    "analyzer.py": """Write a Python script analyzer.py using pandas. 
Define a function analyze_finances(csv_path) -> dict. 
1. Read csv_path into a DataFrame.
2. Find subscriptions: group by description and amount, filter where combination appears 3+ times.
3. Calculate total monthly subscription cost (sum of unique negative amounts).
4. Return a dictionary strictly with JSON-serializable types: {'subscriptions': [{'description': str, 'amount': float, 'count': int}], 'total_monthly': float, 'total_transactions': int}. 
Cast all types to native Python (float, int, str). Return ONLY Python code, no markdown.""",

    "app.py": """Write a Flask application app.py. 
Imports: os, pandas, pdfplumber, flask (Flask, render_template, request, jsonify), convert_bank_statement from converter, analyze_finances from analyzer. 
Setup app and UPLOAD_FOLDER = 'uploads'. Route '/' returns render_template('index.html'). 
Route '/analyze' accepting POST: 
Get request.files['file']. If missing return jsonify({'error': 'No file'}), 400. 
Save raw file to uploads/. Define clean_csv_path = uploads/<name>_clean.csv. 
If ext in ['.xlsx', '.xls']: pd.read_excel -> save temp csv -> convert_bank_statement -> remove temp. 
If ext == '.pdf': pdfplumber extract_tables -> save temp csv -> convert_bank_statement -> remove temp. If no tables, raise ValueError. 
If ext == '.csv': convert_bank_statement. 
Else: return jsonify({'error': 'Unsupported format'}), 400. 
Wrap logic in try/except. IN EXCEPT: print error, return jsonify({'error': str(e)}), 500. 
If success, call analyze_finances(clean_csv_path) and return jsonify(result). 
Add if __name__ == '__main__': app.run(debug=True). 
Return ONLY Python code, no markdown."""
}

def generate_file(filename, prompt):
    print(f"Генерация {filename}...")
    url = "http://127.0.0.1:11434/api/generate"
    data = {
        "model": "qwen2.5-coder:7b",
        "prompt": prompt,
        "stream": False,
        "think": False
    }
    
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers={'Content-Type': 'application/json'})
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            code = result.get('response', '')
            
            # Очистка от markdown-тегов, если модель их добавила
            code = re.sub(r'^```(?:python|py)?\s*', '', code, flags=re.MULTILINE)
            code = re.sub(r'\s*```$', '', code)
            
            # Запись в файл в UTF-8
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(code.strip())
            print(f"✅ {filename} успешно создан!")
    except Exception as e:
        print(f"❌ Ошибка при генерации {filename}: {e}")

if __name__ == '__main__':
    # Проверяем, что Ollama запущена
    try:
        urllib.request.urlopen("http://127.0.0.1:11434")
    except:
        print("⚠️ ОШИБКА: Сервер Ollama не запущен! Запусти 'ollama serve' в соседнем терминале.")
        sys.exit(1)

    for filename, prompt in PROMPTS.items():
        generate_file(filename, prompt)
    print("\nВсе файлы готовы! Теперь создай index.html вручную.")