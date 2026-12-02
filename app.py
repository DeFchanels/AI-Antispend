import os
import io
import json
import pandas as pd
import pdfplumber
from flask import Flask, render_template, request, jsonify, send_file
from converter import convert_bank_statement
from analyzer import analyze_finances
from ai_advisor import get_ai_advice
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

REPORT_JSON_PATH = os.path.join(UPLOAD_FOLDER, 'last_report.json')

try:
    pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/Arial.ttf'))
    FONT_NAME = 'Arial'
except:
    FONT_NAME = 'Helvetica'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    files = request.files.getlist('files')
    if not files or files[0].filename == '':
        return jsonify({'error': 'Файлы не выбраны'}), 400

    all_dfs = []
    for file in files:
        filename = file.filename
        base_name, ext = os.path.splitext(filename)
        ext = ext.lower()
        safe_base = f"temp_{base_name}"
        raw_path = os.path.join(UPLOAD_FOLDER, f"{safe_base}_raw{ext}")
        clean_csv = os.path.join(UPLOAD_FOLDER, f"{safe_base}_clean.csv")
        file.save(raw_path)

        try:
            if ext in ['.xlsx', '.xls']:
                df = pd.read_excel(raw_path)
                df.to_csv(clean_csv, index=False, encoding='utf-8')
                convert_bank_statement(clean_csv, clean_csv)
            elif ext == '.pdf':
                rows = []
                with pdfplumber.open(raw_path) as pdf:
                    for page in pdf.pages:
                        for table in page.extract_tables() or []:
                            for row in table:
                                if any(row): rows.append(row)
                if not rows: raise ValueError("В PDF не найдено таблиц.")
                df = pd.DataFrame(rows[1:], columns=rows[0])
                df.to_csv(clean_csv, index=False, encoding='utf-8')
                convert_bank_statement(clean_csv, clean_csv)
            elif ext == '.csv':
                convert_bank_statement(raw_path, clean_csv)
            else:
                continue
            all_dfs.append(pd.read_csv(clean_csv))
        except Exception as e:
            return jsonify({'error': f"Ошибка в файле {filename}: {str(e)}"}), 500
        finally:
            for p in [raw_path, clean_csv]:
                if os.path.exists(p): os.remove(p)

    if not all_dfs:
        return jsonify({'error': 'Не удалось обработать файлы'}), 400

    combined = pd.concat(all_dfs, ignore_index=True)
    combined = combined.drop_duplicates(subset=['date', 'description', 'amount'])
    final_path = os.path.join(UPLOAD_FOLDER, "combined_clean.csv")
    combined.to_csv(final_path, index=False, encoding='utf-8')

    result = analyze_finances(final_path)
    
    if 'error' not in result:
        result['ai_advice'] = get_ai_advice(result)
        with open(REPORT_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False)
            
    return jsonify(result)

# Словарь для PDF
RU_MONTHS = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]

def format_month_year(ym):
    if not ym: return ""
    year, month = ym.split('-')
    return f"{RU_MONTHS[int(month)-1]} {year}"

def build_month_history_table(trend_data):
    """Собирает блок «История расходов по месяцам» с красивыми названиями месяцев."""
    header_style = ParagraphStyle('Header', parent=ParagraphStyle('tmp', fontName=FONT_NAME), textColor=colors.white)
    text_style = ParagraphStyle('Text', parent=ParagraphStyle('tmp', fontName=FONT_NAME), fontSize=10, leading=12)
    h2_style = ParagraphStyle('H2', fontName=FONT_NAME, fontSize=14, spaceAfter=10, textColor=colors.HexColor("#0f172a"))

    hist_data = [[Paragraph("<b>Месяц</b>", header_style), Paragraph("<b>Сумма расходов</b>", header_style)]]
    for m, amt in trend_data.items():
        hist_data.append([
            Paragraph(format_month_year(m), text_style),
            Paragraph(f"{amt:,.2f} ₽".replace(',', ' '), text_style)
        ])

    t_hist = Table(hist_data, colWidths=[200, 200])
    t_hist.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
    ]))
    return [Paragraph("История расходов по месяцам", h2_style), t_hist, Spacer(1, 30)]

@app.route('/export', methods=['GET'])
def export_pdf():
    try:
        if not os.path.exists(REPORT_JSON_PATH):
            return jsonify({'error': 'Сначала проанализируйте файлы'}), 400
            
        with open(REPORT_JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontName=FONT_NAME, fontSize=24, spaceAfter=15, textColor=colors.HexColor("#1e293b"), alignment=1)
        h2_style = ParagraphStyle('H2', parent=styles['Heading2'], fontName=FONT_NAME, fontSize=14, spaceAfter=10, textColor=colors.HexColor("#0f172a"))
        text_style = ParagraphStyle('Text', parent=styles['Normal'], fontName=FONT_NAME, fontSize=10, leading=12)
        header_style = ParagraphStyle('Header', parent=text_style, textColor=colors.white, fontName=FONT_NAME)
        kpi_val_style = ParagraphStyle('KpiVal', parent=styles['Normal'], fontName=FONT_NAME, fontSize=16, alignment=1, leading=20)
        
        story.append(Paragraph("Финансовый дашборд AntiSpend", title_style))
        story.append(Spacer(1, 10))

        # --- KPI ---
        kpi_data = [
            [Paragraph("Доходы", text_style), Paragraph("Расходы", text_style), Paragraph("Подписки (мес)", text_style), Paragraph("Мелкий шум", text_style), Paragraph("Прогноз", text_style)],
            [
                Paragraph(f"{data.get('total_income', 0):,.0f} ₽".replace(',', ' '), kpi_val_style), 
                Paragraph(f"{data.get('total_expenses', 0):,.0f} ₽".replace(',', ' '), kpi_val_style), 
                Paragraph(f"{data.get('total_saving', 0):,.0f} ₽".replace(',', ' '), kpi_val_style), 
                Paragraph(f"{data.get('small_expenses', 0):,.0f} ₽".replace(',', ' '), kpi_val_style),
                Paragraph(f"{data.get('forecast_amount', 0):,.0f} ₽".replace(',', ' '), kpi_val_style)
            ]
        ]
        t_kpi = Table(kpi_data, colWidths=[140, 140, 140, 140, 140])
        t_kpi.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ('BACKGROUND', (2, 1), (2, 1), colors.HexColor("#dcfce7")),
            ('BACKGROUND', (4, 1), (4, 1), colors.HexColor("#fef3c7")),
        ]))
        story.append(t_kpi)
        story.append(Spacer(1, 30))

        # --- ГРАФИКИ ---
        chart_drawing = Drawing(780, 280)
        
        # Круговая
        pie = Pie()
        pie.x = 30
        pie.y = 80
        pie.width = 160
        pie.height = 160
        cat_data = data.get('category_expenses', {})
        if cat_data:
            pie.data = list(cat_data.values())
            pie.labels = [''] * len(cat_data)
            pie.slices.strokeWidth = 0.5
            colors_list = [colors.HexColor("#38bdf8"), colors.HexColor("#22c55e"), colors.HexColor("#f59e0b"), colors.HexColor("#f87171"), colors.HexColor("#a78bfa")]
            for i in range(len(pie.data)):
                pie.slices[i].fillColor = colors_list[i % len(colors_list)]
            chart_drawing.add(pie)

            legend = Legend()
            legend.x = 210
            legend.y = 160
            legend.alignment = 'right'
            legend.fontName = FONT_NAME
            legend.fontSize = 10
            legend.columnMaximum = 5
            legend.colorNamePairs = [(colors_list[i % len(colors_list)], f"{k}: {v:,.0f} ₽".replace(',', ' ')) for i, (k, v) in enumerate(cat_data.items())]
            chart_drawing.add(legend)

        # Столбчатая (тренд)
        bar = VerticalBarChart()
        bar.x = 400
        bar.y = 50
        bar.height = 180
        bar.width = 350
        trend_data = data.get('monthly_trend', {})
        if trend_data:
            bar.data = [list(trend_data.values())]
            # Используем красивые названия месяцев
            formatted_months = [format_month_year(m) for m in trend_data.keys()]
            bar.categoryAxis.categoryNames = formatted_months
            
            bar.categoryAxis.labels.fontName = FONT_NAME
            bar.categoryAxis.labels.fontSize = 8
            bar.categoryAxis.labels.angle = 45
            bar.categoryAxis.labels.dy = -15
            bar.valueAxis.labels.fontName = FONT_NAME
            bar.bars[0].fillColor = colors.HexColor("#38bdf8")
            chart_drawing.add(bar)

        story.append(chart_drawing)
        story.append(Spacer(1, 20))

        # --- ИСТОРИЯ РАСХОДОВ ПО МЕСЯЦАМ (один блок) ---
        story.extend(build_month_history_table(trend_data))

        # --- ИИ-СОВЕТНИК ---
        story.append(Paragraph("Аудит от ИИ-советника", h2_style))
        ai_text = data.get('ai_advice', 'Советы отсутствуют.')
        ai_text_html = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', ai_text).replace('\n', '<br/>')
        
        ai_style = ParagraphStyle('AI', parent=text_style, backColor=colors.HexColor("#f0f9ff"), borderColor=colors.HexColor("#38bdf8"), borderWidth=1, borderPadding=10, borderRadius=5, leading=14)
        story.append(Paragraph(ai_text_html, ai_style))
        story.append(Spacer(1, 20))

        # --- ТОП-5 ТРАТ ---
        story.append(Paragraph("Топ-5 крупных трат", h2_style))
        top_data = [[
            Paragraph("<b>Дата</b>", header_style),
            Paragraph("<b>Описание</b>", header_style),
            Paragraph("<b>Сумма</b>", header_style)
        ]]
        for item in data.get('top_expenses', []):
            top_data.append([
                Paragraph(item['date'], text_style),
                Paragraph(item['description'], text_style),
                Paragraph(f"{item['abs_amount']:,.2f} ₽".replace(',', ' '), text_style)
            ])
        t_top = Table(top_data, colWidths=[100, 350, 150])
        t_top.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ]))
        story.append(t_top)
        story.append(Spacer(1, 20))

        # --- ТАБЛИЦА ПОДПИСОК ---
        story.append(Paragraph("Детализация найденных подписок", h2_style))
        table_data = [[
            Paragraph("<b>Сервис / Описание</b>", header_style), 
            Paragraph("<b>Стоимость в месяц</b>", header_style), 
            Paragraph("<b>Кол-во списаний</b>", header_style), 
            Paragraph("<b>Общая сумма</b>", header_style)
        ]]
        for item in data.get('findings', []):
            table_data.append([
                Paragraph(str(item['merchant']), text_style), 
                Paragraph(f"{item['estimated_saving']:,.2f} ₽".replace(',', ' '), text_style), 
                Paragraph(str(item['occurrences']), text_style), 
                Paragraph(f"{item['total_spent']:,.2f} ₽".replace(',', ' '), text_style)
            ])
            
        t = Table(table_data, colWidths=[250, 150, 120, 150])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ]))
        story.append(t)

        doc.build(story)
        buffer.seek(0)
        
        return send_file(buffer, as_attachment=True, download_name="AntiSpend_Report.pdf", mimetype='application/pdf')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

from generate_tests import generate_month_data

@app.route('/demo', methods=['POST'])
def demo():
    try:
        aug = generate_month_data(2025, 8, is_fitness_active=False)
        sep = generate_month_data(2025, 9, is_fitness_active=True)
        oct_data = generate_month_data(2025, 10, is_fitness_active=True)
        rows = [{'date': d, 'description': desc, 'amount': float(amt.replace(',', '.'))} for d, desc, amt in (aug + sep + oct_data)]
        df = pd.DataFrame(rows)
        df['date'] = pd.to_datetime(df['date'], format='%d.%m.%Y').dt.strftime('%Y-%m-%d')
        final_path = os.path.join(UPLOAD_FOLDER, "combined_clean.csv")
        df.to_csv(final_path, index=False, encoding='utf-8')
        result = analyze_finances(final_path)
        if 'error' not in result:
            result['ai_advice'] = get_ai_advice(result)
            with open(REPORT_JSON_PATH, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
