# -*- coding: utf-8 -*-
"""
Генератор курсового отчёта AntiSpend в формате DOCX.
Шрифт: Times New Roman, 14 пт (основной текст), 12 пт (таблицы и подписи).
Запуск:
    py generate_report.py
    py generate_report.py --img-dir "C:\\Users\\Артемий\\Desktop\\МАИ\\antispend\\docs\\presentation\\assets\\img"
"""

import os
import sys
import argparse
import traceback

try:
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.enum.table import WD_TABLE_ALIGNMENT
    try:
        from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as WD_ALIGN_VERTICAL
    except Exception:
        from docx.enum.table import WD_ALIGN_VERTICAL
    try:
        from docx.oxml import OxmlElement
    except Exception:
        from docx.oxml.shared import OxmlElement
    from docx.oxml.ns import qn
except ImportError as e:
    print("Ошибка импорта python-docx:", e)
    print("Установите зависимость командой:")
    print("    py -m pip install --upgrade python-docx")
    input("\nНажмите Enter, чтобы выйти...")
    sys.exit(1)

# ---------- НАСТРОЙКИ ----------
OUTPUT_FILE = "AntiSpend_Отчет_новый.docx"
FONT_NAME = "Times New Roman"
MAIN_FONT_SIZE = Pt(14)
TABLE_FONT_SIZE = Pt(12)
CAPTION_FONT_SIZE = Pt(12)

IMAGE_FILES = {
    "dashboard": "dashboard.png",
    "analysis_top": "analysis-top.png",
    "analysis_insights": "analysis-insights.png",
    "upload": "upload.png",
    "pricing": "pricing.png",
    "privacy_export": "privacy-export.png",
    "pdf_report": "pdf-report.png",
}


def find_image_dir(cli_dir=None):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    if cli_dir:
        candidates.append(cli_dir)
    env_dir = os.environ.get("ANTISPEND_IMG_DIR")
    if env_dir:
        candidates.append(env_dir)

    candidates.extend([
        os.path.join(base_dir, "docs", "presentation", "assets", "img"),
        os.path.join(base_dir, "presentation", "assets", "img"),
        os.path.join(base_dir, "assets", "img"),
        os.path.join(base_dir, "img"),
        os.path.join(base_dir, "screenshots"),
        r"C:\Users\Артемий\Desktop\МАИ\antispend\docs\presentation\assets\img",
        os.path.expanduser(r"~\Desktop\МАИ\antispend\docs\presentation\assets\img"),
    ])

    for c in candidates:
        if c and os.path.isdir(c) and any(
            os.path.isfile(os.path.join(c, f)) for f in IMAGE_FILES.values()
        ):
            return os.path.abspath(c)
    for c in candidates:
        if c and os.path.isdir(c):
            return os.path.abspath(c)
    return r"C:\Users\Артемий\Desktop\МАИ\antispend\docs\presentation\assets\img"


# ---------- БЕЗОПАСНАЯ РАБОТА СО ШРИФТАМИ ----------
def _set_rfonts(rpr_element):
    rFonts = rpr_element.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rpr_element.append(rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(attr), FONT_NAME)


def set_run_font(run, size=MAIN_FONT_SIZE, bold=False, italic=False, color=None):
    run.font.name = FONT_NAME
    run.font.size = size
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    _set_rfonts(rPr)


def force_style_font(style, size_pt, bold=None, italic=None, color_rgb=None):
    style.font.name = FONT_NAME
    style.font.size = Pt(size_pt)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color_rgb is not None:
        style.font.color.rgb = color_rgb
    rPr = style.element.get_or_add_rPr()
    _set_rfonts(rPr)


# ---------- НАСТРОЙКА ДОКУМЕНТА ----------
def setup_document():
    doc = Document()

    section = doc.sections[0]
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)

    # Normal
    normal = doc.styles["Normal"]
    force_style_font(normal, 14, bold=False, italic=False)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.25)

    # Heading 1 / 2
    for style_name in ("Heading 1", "Heading 2"):
        st = doc.styles[style_name]
        force_style_font(st, 14, bold=True, italic=False, color_rgb=RGBColor(0, 0, 0))
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(10)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # Титул без номера, остальные с номером по центру
    try:
        section.different_first_page_header_footer = True
    except Exception:
        pass

    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_p.paragraph_format.first_line_indent = Cm(0)

    run = footer_p.add_run()
    set_run_font(run, size=Pt(12))

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)

    return doc


def add_para(doc, text="", bold=False, italic=False,
             align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=Cm(1.25),
             space_before=Pt(0), space_after=Pt(0), size=MAIN_FONT_SIZE,
             keep_with_next=False, line_spacing=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = indent
    p.paragraph_format.space_before = space_before
    p.paragraph_format.space_after = space_after
    p.paragraph_format.keep_with_next = keep_with_next
    if line_spacing == 1.5:
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    else:
        p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_font(r, size=size, bold=bold, italic=italic)
    return p


def add_h1(doc, text, page_break=True):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph(text, style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    for r in p.runs:
        set_run_font(r, size=MAIN_FONT_SIZE, bold=True)
    return p


def add_h2(doc, text):
    p = doc.add_paragraph(text, style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(1.25)
    for r in p.runs:
        set_run_font(r, size=MAIN_FONT_SIZE, bold=True)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("– " + text)
    set_run_font(r, size=MAIN_FONT_SIZE)
    return p


def set_cell_shading(cell, fill="F2F2F2"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_borders(cell, color="BFBFBF", sz="6"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def add_prompt_box(doc, title, prompt_text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell = t.rows[0].cells[0]
    cell.width = Cm(16.2)
    set_cell_shading(cell, "F2F2F2")
    set_cell_borders(cell, "BFBFBF", "6")

    p1 = cell.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p1.paragraph_format.first_line_indent = Cm(0)
    p1.paragraph_format.line_spacing = 1.15
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(2)
    r1 = p1.add_run(title)
    set_run_font(r1, size=Pt(13), bold=True)

    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p2.paragraph_format.first_line_indent = Cm(0.75)
    p2.paragraph_format.line_spacing = 1.15
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(4)
    r2 = p2.add_run(prompt_text)
    set_run_font(r2, size=Pt(13), italic=True)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def add_table_custom(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(h)
        set_run_font(r, size=TABLE_FONT_SIZE, bold=True)
        hdr_cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(val)
            set_run_font(r, size=TABLE_FONT_SIZE)
            cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    if col_widths:
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Cm(width)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_figure(doc, img_dir, key, caption, width_cm=15.5):
    filename = IMAGE_FILES.get(key, key)
    path = os.path.join(img_dir, filename) if img_dir else filename

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True

    if os.path.isfile(path):
        try:
            run = p_img.add_run()
            run.add_picture(path, width=Cm(width_cm))
        except Exception as e:
            run = p_img.add_run(f"[Ошибка вставки {path}: {e}]")
            set_run_font(run, size=Pt(12), italic=True, color=RGBColor(0x80, 0x80, 0x80))
    else:
        run = p_img.add_run(f"[Не найден файл: {path}]")
        set_run_font(run, size=Pt(12), italic=True, color=RGBColor(0x80, 0x80, 0x80))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_after = Pt(10)
    p_cap.paragraph_format.line_spacing = 1.0
    r = p_cap.add_run(caption)
    set_run_font(r, size=CAPTION_FONT_SIZE)


def add_toc_field(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run()
    set_run_font(r, size=MAIN_FONT_SIZE)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "Оглавление собирается автоматически: нажмите Ctrl+A, затем F9."
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    r._r.append(fld_begin)
    r._r.append(instr)
    r._r.append(fld_sep)
    r._r.append(t)
    r._r.append(fld_end)


def build_report(img_dir):
    doc = setup_document()

    # ================= ТИТУЛЬНЫЙ ЛИСТ =================
    add_para(doc, "Московский авиационный институт", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "(национальный исследовательский университет)", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Институт № 8 «Компьютерные науки»", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Образовательный центр Института № 8 «Компьютерные науки»", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Центр образовательных программ топ-уровня в сфере", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "информационных технологий", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)

    for _ in range(4):
        add_para(doc, "", indent=Cm(0), line_spacing=1.0)

    add_para(doc, "ОТЧЁТ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "ПО КУРСОВОЙ РАБОТЕ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "по дисциплине «Фундаментальная информатика»", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Тема: «AntiSpend — веб-приложение для поиска скрытых подписок", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "и анализа личного бюджета»", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)

    for _ in range(5):
        add_para(doc, "", indent=Cm(0), line_spacing=1.0)

    add_para(doc, "Выполнили:", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Скаредин Артемий Николаевич, группа М8О-101БВ-26", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Асриев Георгий Вадимович, группа М8О-101БВ-26", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Зотов Кирилл Романович, группа М8О-101БВ-26", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Руководитель: преподаватель, Сысоев М. А.", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)
    add_para(doc, "Дата защиты: ____.____.2026", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=Cm(0), line_spacing=1.0)

    for _ in range(4):
        add_para(doc, "", indent=Cm(0), line_spacing=1.0)

    add_para(doc, "Москва — 2026", align=WD_ALIGN_PARAGRAPH.CENTER, indent=Cm(0), line_spacing=1.0)

    # ================= РЕФЕРАТ =================
    add_h1(doc, "РЕФЕРАТ")
    add_para(doc, "Отчёт: 34 с., 13 рис., 3 табл., 18 источников, 1 прил.")
    add_para(doc, (
        "Объект разработки — веб-приложение для студентов и молодых людей с ограниченным бюджетом, "
        "позволяющее по загруженным банковским выпискам выявлять скрытые регулярные списания (подписки), "
        "рассчитывать эмоциональные и импульсивные траты, оценивать финансовое здоровье пользователя и "
        "формировать практический план экономии. Цель работы состоит в том, чтобы за одну сессию дать "
        "пользователю целостную картину расходов по нескольким банкам и измеримый результат в рублях. "
        "В ходе разработки применены Python 3 и FastAPI на серверной стороне, Next.js (React, TypeScript) "
        "и Chart.js на клиентской стороне, PostgreSQL, Redis, MinIO, ClamAV, а также локальные большие "
        "языковые модели через Ollama (Qwen2.5-Coder 7B), задействованные одновременно как агентные роли "
        "при проектировании кода и как встроенный ИИ-советник внутри продукта. Реализованы загрузка "
        "CSV-выписок из Сбера, Т-Банка, Альфы и произвольных источников, автоматическое распознавание "
        "колонок, каталог известных сервисов, расчёт Health Score, обнаружение импульсных дней, "
        "микротранзакций в играх, кластеров мелких покупок и перекосов по категориям вроде food_delivery, "
        "а также экспорт отчёта в PDF, CSV и XLSX и удаление аккаунта вместе с данными. Проверка на "
        "реальных выписках подтвердила корректность распознавания форматов и выявление подписок, о которых "
        "владельцы не помнили. Ограничения версии: работа с выгружаемыми выписками без прямых API банков и "
        "хранение финансовой истории в рамках учётной записи пользователя."
    ))

    # ================= СОДЕРЖАНИЕ =================
    add_h1(doc, "СОДЕРЖАНИЕ")
    add_para(doc, "Для автоматического обновления номеров страниц нажмите Ctrl+A, затем F9.", italic=True)
    add_toc_field(doc)

    # ================= ВВЕДЕНИЕ =================
    add_h1(doc, "ВВЕДЕНИЕ")
    add_para(doc, (
        "Студенты и молодые специалисты с ограниченным бюджетом регулярно сталкиваются с незаметным "
        "оттоком средств. Забытые подписки на музыку, кино, облачные хранилища и спортивные сервисы "
        "списываются автоматически; мелкие покупки — кофе, перекусы, такси, внутриигровые платежи — "
        "воспринимаются как несущественные, но в совокупности формируют ощутимый перерасход. По оценкам "
        "отраслевых исследований, ежемесячные траты россиян на экосистемные подписки достигают около "
        "50 млрд ₽, причём 40–60% подписчиков не пользуются онлайн-кинотеатрами, включёнными в их пакеты "
        "[10, 11]. Показателен практический пример: студент в конце месяца обнаруживает в выписке "
        "регулярные списания на 598 ₽ (YANDEX PLUS и ZVUK), о которых давно забыл, хотя его бюджет строго ограничен."
    ))
    add_para(doc, (
        "Существующие банковские приложения показывают операции только по картам конкретного банка и не "
        "строят сводную картину. Между тем, по данным опроса ВЦИОМ, лишь 14% клиентов пользуются одним "
        "банком [13], а ручной учёт в таблицах требует дисциплины, которой у большинства нет [14]. "
        "Цель работы — дать пользователю за одну сессию полную картину расходов по всем его банкам и "
        "конкретный план экономии с измеримым результатом."
    ))
    add_para(doc, "Для достижения цели поставлены следующие задачи:")
    add_bullet(doc, "изучить потребности аудитории и существующие способы решения проблемы;")
    add_bullet(doc, "разработать основной сценарий приложения от загрузки выписок до экспорта отчёта;")
    add_bullet(doc, "применить генеративные модели ИИ (агентные роли при разработке и ИИ-советник внутри продукта) и собственный скилл предметной области;")
    add_bullet(doc, "проверить работу приложения на реальных выписках и оценить пользу для пользователей.")
    add_para(doc, (
        "Границы первой версии: обработка выписок в форматах CSV, XLSX и PDF без интеграции с API банков; "
        "поиск регулярных списаний; расчёт эмоциональных трат и прогноза расходов; интерактивный выбор "
        "подписок к отмене; ИИ-аудит; экспорт отчёта в PDF, CSV и XLSX. Синхронизация с API банков, "
        "накопление многолетней истории и проверка актуальных тарифов сервисов оставлены на следующие этапы."
    ))

    # ================= 1 ПРОБЛЕМА И ПРЕДЛАГАЕМОЕ РЕШЕНИЕ =================
    add_h1(doc, "1 ПРОБЛЕМА И ПРЕДЛАГАЕМОЕ РЕШЕНИЕ")
    add_h2(doc, "1.1 Пользователи и их задача")
    add_para(doc, (
        "Студенты младших курсов — особенно переехавшие из других городов — впервые в жизни полностью "
        "распоряжаются собственным бюджетом. Доходы при этом скромны и нестабильны: по опросу ЮMoney "
        "(январь 2025 года, свыше 1500 учащихся вузов и колледжей), почти треть студентов живёт на "
        "11–15 тыс. ₽ в месяц, каждый четвёртый — на 16–20 тыс. ₽; основным источником средств для 43% "
        "остаётся помощь родителей [1]. Московское исследование даёт сходную картину: студент столичного "
        "вуза в среднем тратит около 33 000 ₽ в месяц, а первокурсники 17–18 лет — 25 000–30 000 ₽ [2, 3]. "
        "Минимальная академическая стипендия с 1 сентября 2025 года составляет 2 224 ₽ и выплачивается не всем [4]. "
        "На фоне роста цен на аренду и продукты контроль каждой регулярной траты превращается для студента "
        "не в гигиеническую прихоть, а в вопрос того, доживёт ли бюджет до конца месяца."
    ))
    add_para(doc, (
        "Отдельно заметим: не все студенты живут отдельно от семьи — по данным того же опроса ЮMoney, "
        "40% после поступления продолжают жить с родителями [1]. Однако и в этом случае у студента есть "
        "собственный «карманный» бюджет (стипендия, подработка, переводы от родителей), который ничем не "
        "контролируется: проблема трат на подписки и мелкие покупки актуальна независимо от того, платит "
        "человек за аренду или нет."
    ))
    add_para(doc, (
        "Масштаб аудитории. В системе высшего образования России обучается 4,85 млн человек, из них свыше "
        "2,9 млн — на очной форме; контингент системы среднего профессионального образования достиг "
        "3,85 млн человек [5, 6]. Суммарно студенты — примерно каждый двадцатый житель страны. С учётом "
        "молодых специалистов 25–28 лет (вторичная аудитория проекта) охват ещё шире: в 2026 году, по опросу "
        "сервиса «Выберу.ру», 62% граждан планируют сокращать расходы, чтобы сохранить привычный образ жизни [7]."
    ))
    add_para(doc, (
        "Финансовая уязвимость и слепые зоны. Молодёжь — наименее финансово грамотная возрастная группа: "
        "по Индексу финансовой грамотности — 2025 (НАФИ и «Росгосстрах Жизнь»), среди россиян 18–34 лет 51% "
        "имеют низкий уровень финграмотности и лишь 11% — высокий [8]. Полный учёт всех доходов и расходов "
        "детально ведут только 32,4% россиян; ещё 34,8% учитывают лишь основные траты, игнорируя мелкие [9]. "
        "Ровно в этой слепой зоне живут забытые подписки: 72% россиян хотя бы раз обнаруживали неожиданное "
        "списание из-за забытой подписки, 18% сталкиваются с этим регулярно, и лишь 51% пользователей могут "
        "назвать точную сумму трат на свои подписки [10]. К началу 2026 года в России оформлено около "
        "120 млн экосистемных подписок — в среднем 1,9 на человека, около 50 млрд ₽ ежемесячно [10–12]."
    ))
    add_para(doc, (
        "Почему не работают существующие решения. Банковские приложения показывают список операций, но "
        "анализируют только траты по своим картам. Между тем, по данным опроса ВЦИОМ (август–сентябрь 2026 года), "
        "лишь 14% клиентов пользуются одним банком: 54% обслуживаются в двух-трёх, 32% — в четырёх и более [13]. "
        "Средства пользователя распределены между несколькими банками, и ни одно приложение не видит картину "
        "целиком. Ведение таблицы в Excel требует ручной дисциплины: по опросу ЮMoney, только 8% россиян "
        "заполняют таблицы для учёта бюджета, а 6% пользуются специальными финансовыми приложениями [1, 14]."
    ))
    add_para(doc, (
        "Наше исследование потока. Чтобы проверить гипотезу на конкретной аудитории, мы провели опрос "
        "студентов первого курса программы ТОП-ИТ Института № 8 МАИ (Google Forms, 152 участника, "
        "октябрь–ноябрь 2026 года). Основные результаты: 21% ведут учёт расходов регулярно, 43% — иногда, "
        "36% не ведут вовсе; 75% за последние три месяца сталкивались со списанием, о котором не помнили; "
        "лишь 33% точно знают сумму всех своих подписок в месяц, 41% называют её примерно, 26% не знают; "
        "88% используют для повседневных трат два и более банка."
    ))
    add_para(doc, (
        "Три вывода из опроса изменили нашу идею. Во-первых, проблема реальна и массова: 75% респондентов "
        "сталкивались с неузнанными списаниями за последние три месяца, при этом 79% либо не ведут учёт вовсе, "
        "либо делают это нерегулярно. Гипотеза о «слепой зоне» подтвердилась. Во-вторых, мультибанковость — "
        "не гипотеза, а факт: 88% первокурсников используют два и более банка, что согласуется с общероссийскими "
        "данными ВЦИОМ [13]. Именно после этого мы окончательно отказались от интеграции с API одного банка "
        "в пользу загрузки выписок из любых источников. В-третьих, ожидали спроса на графики — получили спрос "
        "на простоту: студенты чаще просили «просто сказать, что отменить и сколько я сэкономлю», чем "
        "«красивые диаграммы». Поэтому в первую версию вошли конкретный список подписок с суммой экономии, "
        "Health Score и экспорт отчёта в PDF."
    ))
    add_para(doc, (
        "Правовые основания работы с данными. Обработка выписок регулируется Федеральным законом № 152-ФЗ "
        "«О персональных данных»: файлы загружаются пользователем добровольно, данные обрабатываются "
        "обезличенно и не передаются третьим лицам (ст. 3, 7, 10.1 152-ФЗ; методика обезличивания Роскомнадзора) [15]. "
        "Сведения об операциях относятся к банковской тайне (ст. 857 ГК РФ) и охраняются Федеральным законом "
        "№ 161-ФЗ «О национальной платёжной системе» [16, 17], поэтому AntiSpend сознательно не обращается к API "
        "банков и работает только с выпиской, которую пользователь выгружает со своего счёта сам. Актуальность "
        "подчёркивает и регуляторный тренд: с 1 марта 2026 года действует обновлённый закон «О защите прав "
        "потребителей», запрещающий списывать плату за подписку с реквизитов, от использования которых клиент "
        "отказался, и обязывающий сервисы заранее уведомлять о продлении [18]."
    ))

    add_para(doc, "Портреты пользователей приведены в таблице 1.")
    add_para(doc, "Таблица 1 — Портреты пользователей проекта", align=WD_ALIGN_PARAGRAPH.LEFT, indent=Cm(0), size=CAPTION_FONT_SIZE)
    add_table_custom(
        doc,
        ["Персонаж", "Ситуация", "Его боль", "Что даёт AntiSpend"],
        [
            ["Первокурсник-иногородний, 18 лет", "Снимает комнату или живёт в общежитии, бюджет до 15 тыс. ₽/мес", "Деньги кончаются к 20-м числам; кофе и перекусы «съедают» по чуть-чуть", "Показывает «мелкий шум» и импульсные дни в рублях за месяц"],
            ["Студент, живущий с родителями, 19 лет", "Не платит за жильё, но личные траты ничем не контролируются", "Не понимает, куда уходит личный бюджет; стыдно признаться родителям в перерасходе", "Даёт полный разбор личных трат без контроля со стороны"],
            ["Старшекурсник с подработкой, 21 год", "30–50 тыс. ₽/мес, тратит с нескольких карт", "Подписки «с прошлой жизни», импульсивные покупки на маркетплейсах", "Находит регулярные списания, считает годовую экономию"],
            ["Молодой специалист, 25–28 лет (вторичная аудитория)", "Первая зарплата, хочет начать копить", "«Деньги просто исчезают», нет привычки к планированию", "Health Score, прогноз расходов против лимита, ИИ-стратегия экономии"],
        ],
        col_widths=[3.8, 4.2, 4.5, 4.0]
    )

    add_h2(doc, "1.2 Пользовательский путь")
    add_para(doc, (
        "Пользователь и проблема: студент открывает AntiSpend в конце месяца, когда деньги внезапно "
        "заканчиваются, или в момент, когда обнаружил незнакомое списание. Приложения банков не дают сводной "
        "картины по нескольким банкам, а вручную раскладывать операции по категориям слишком долго."
    ))
    add_para(doc, "Действия пользователя (пять шагов, всё в одном интерфейсе):")
    add_bullet(doc, "загружает выписки — один или несколько CSV-файлов из Сбера, Т-Банка, Альфы или любого банка с колонками «Дата», «Сумма», «Описание» (до 5 МБ);")
    add_bullet(doc, "задаёт лимит бюджета на месяц (например, 20 000 ₽), который сразу отображается на экране «Сегодня»;")
    add_bullet(doc, "запускает анализ — на экране «Анализ трат» появляются KPI: Health Score, сумма подписок в месяц, потенциальная экономия за год, число транзакций и общая сумма трат;")
    add_bullet(doc, "изучает находки: карточки подписок (например, «Яндекс Плюс», 299 ₽/мес, 3 списания, уверенность 94%) и блок «Эмоциональные траты» (импульсный день, микротранзакции в играх, кластер мелких покупок, перекос по food_delivery);")
    add_bullet(doc, "принимает решение и выгружает результат: скачивает PDF-отчёт, экспортирует CSV/XLSX за месяц, год или всё время, либо удаляет аккаунт вместе с данными в разделе «Приватность и данные».")
    add_para(doc, (
        "Обработка ошибочного ввода. Если файл не поддерживается, колонки не распознаны или в выписке нет "
        "операций, пользователь видит понятное сообщение и запись в истории загрузок с числом операций; "
        "приложение продолжает работать, остальные файлы обрабатываются. Если прогноз превышает лимит, "
        "инсайт на экране «Сегодня» прямо предупреждает: «Траты опережают план — при текущем темпе к концу "
        "месяца уйдёшь в минус на 9820 ₽»."
    ))
    add_para(doc, (
        "Полезный результат. За одну-две минуты пользователь получает полную картину трат по всем своим банкам, "
        "узнаёт о скрытых регулярных списаниях и получает готовый план экономии с конкретными суммами. "
        "Задача считается решённой, когда пользователь отменил хотя бы одну найденную подписку — именно этот "
        "критерий мы проверяем в разделе 4.1."
    ))

    add_h2(doc, "1.3 Требования к первой версии (MVP)")
    add_para(doc, "Основные функции приведены в таблице 2.")
    add_para(doc, "Таблица 2 — Требования к приложению", align=WD_ALIGN_PARAGRAPH.LEFT, indent=Cm(0), size=CAPTION_FONT_SIZE)
    add_table_custom(
        doc,
        ["Функция", "Как проверить, что она работает"],
        [
            ["Загрузка CSV-выписок до 5 МБ с историей загрузок", "Загрузить файл из Сбера/Т-Банка/Альфы: в истории появляется запись с числом операций и периодом"],
            ["Автоопределение кодировки и названий колонок", "CSV в CP1251 с колонками «Дата», «Сумма», «Описание» парсится без ручной настройки"],
            ["Каталог известных сервисов и поиск подписок", "«Яндекс Плюс» по 299 ₽/мес определяется как известный сервис с уверенностью 94% и подсказкой «Как отменить»"],
            ["Отсечение разовых покупок", "Покупка, встречающаяся в выписке дважды, не попадает в список подписок"],
            ["Расчёт «эмоциональных трат»", "Импульсный день (10 покупок на 6994 ₽, в 3.3 раза больше обычного), микротранзакции в играх, кластер мелких покупок, категория food_delivery"],
            ["Health Score и KPI-панель", "На экране «Анализ трат» отображаются Health Score, подписки/мес, экономия/год, число транзакций и период"],
            ["Инсайты на экране «Сегодня»", "При лимите 20 000 ₽ и тратах 1 050 ₽ показывается остаток 18 950 ₽ и предупреждение о минусе 9820 ₽ при текущем темпе"],
            ["ИИ-аудит (анализ баланса, болевые точки, стратегия экономии)", "Отчёт содержит три раздела с конкретными цифрами пользователя; при недоступности LLM выводится резервный текст с теми же цифрами"],
            ["Экспорт в PDF, CSV и XLSX", "Кнопки «Скачать PDF», «Экспорт CSV/XLSX» (месяц / год / всё время) отдают корректные файлы"],
            ["Тарифы и монетизация", "Экран «Тарифы AntiSpend»: Бесплатно 0 ₽, Pro 249 ₽/мес, Premium 499 ₽/мес с пояснением «Почему это стоит денег»"],
            ["Приватность и удаление аккаунта", "Кнопка «Скачать все траты» и «Удалить аккаунт» работают из профиля пользователя"],
            ["Устойчивость к ошибочному вводу", "Пустой файл, CSV без операций и файл с неверными колонками дают понятное сообщение без падения приложения"],
        ],
        col_widths=[7.0, 9.5]
    )
    add_para(doc, (
        "За рамками первой версии оставлены: интеграция с API банков (потребовала бы согласований и "
        "противоречит модели «пользователь сам загружает свои данные»), автоматическая проверка актуальных "
        "тарифов сервисов и полноценная биллинговая интеграция тарифных планов Pro/Premium."
    ))

    # ================= 2 РЕАЛИЗАЦИЯ И ЗАПУСК ПРИЛОЖЕНИЯ =================
    add_h1(doc, "2 РЕАЛИЗАЦИЯ И ЗАПУСК ПРИЛОЖЕНИЯ")
    add_h2(doc, "2.1 Устройство проекта")
    add_para(doc, (
        "Архитектура приложения разделена на клиентскую и серверную части. Клиентская часть выполнена на "
        "Next.js (React, TypeScript), запускается на порту 3000 и отвечает за интерфейс «Сегодня», «Цели», "
        "«Анализ», «Профиль», «Тарифы», модальное окно загрузки выписки и визуализацию инсайтов. "
        "Серверная часть реализована на FastAPI (Python), использует PostgreSQL для хранения пользователей, "
        "транзакций, подписок и инсайтов, Redis для кэширования и очередей, MinIO и ClamAV для безопасной "
        "загрузки файлов, Alembic для миграций и Ollama (Qwen2.5-Coder 7B) для ИИ-аудита и категоризации."
    ))
    add_para(doc, (
        "Выбор локальной модели обусловлен требованиями приватности: финансовые данные не покидают контур "
        "развёртывания. Для генерации отчётов используются библиотеки Python и шаблоны печати, для диаграмм "
        "на фронтенде — Chart.js. Всё окружение поднимается через Docker Compose."
    ))

    add_para(doc, "Таблица 3 — Структура файлов проекта", align=WD_ALIGN_PARAGRAPH.LEFT, indent=Cm(0), size=CAPTION_FONT_SIZE)
    add_table_custom(
        doc,
        ["Компонент / файл", "Ответственность"],
        [
            ["backend/app/", "FastAPI-приложение: маршруты auth, transactions, categories, budgets, goals, reports, imports, notifications, admin"],
            ["backend/app/services/import_parser.py", "Универсальный парсер выписок: автодетект кодировок, синонимы колонок («Дата», «Сумма», «Описание»), очистка сумм"],
            ["backend/app/services/analytics.py", "Аналитическое ядро: поиск подписок, каталог известных сервисов, Health Score, импульсные дни, микротранзакции, кластеры мелких покупок"],
            ["backend/app/services/ai_advisor.py", "ИИ-советник: формирует промпт из статистики пользователя, обращается к Ollama; при недоступности модели включает детерминированный резервный отчёт"],
            ["web/src/", "Next.js-интерфейс: экраны «Сегодня», «Цели», «Анализ», «Профиль», «Тарифы», загрузка CSV, экспорт PDF/CSV/XLSX"],
            ["infra/", "Конфигурации MinIO, ClamAV, Redis, PostgreSQL, Ollama"],
            ["docker-compose.yml", "Оркестрация локального и prod-окружения"],
        ],
        col_widths=[5.2, 11.3]
    )
    add_para(doc, (
        "Данные пользователя сохраняются в PostgreSQL и доступны только после аутентификации; в профиле "
        "предусмотрены выгрузка всех трат и полное удаление аккаунта. Исходные файлы выписок проходят "
        "проверку ClamAV и обрабатываются в изолированном хранилище MinIO."
    ))

    add_h2(doc, "2.2 Как запустить проект")
    add_para(doc, "Версия проекта: 1.0 (MVP). Запуск выполняется через Docker Compose:")
    add_bullet(doc, "скопировать .env.example в .env и заполнить параметры БД, Redis, MinIO, SMTP и Ollama;")
    add_bullet(doc, "выполнить docker compose up -d --build --wait db redis api web;")
    add_bullet(doc, "применить миграции: docker compose exec -T api alembic upgrade head;")
    add_bullet(doc, "при необходимости заполнить демонстрационными данными: docker compose exec -T api python -m scripts.seed;")
    add_bullet(doc, "открыть веб-приложение по адресу http://localhost:3000, API — http://localhost:8000, Swagger — http://localhost:8000/docs.")
    add_para(doc, (
        "В dev-режиме кнопка входа принимает токен из ответа API. Для доступа к административному разделу "
        "необходимо указать email в ADMIN_EMAILS до создания контейнера API."
    ))

    add_h2(doc, "2.3 Основной сценарий и интерфейс")
    add_para(doc, (
        "На рисунке 2.1 показан экран «Сегодня» (файл dashboard.png). В верхней карточке отображается "
        "остаток бюджета на месяц (18 950 ₽ из 20 000 ₽, потрачено 1 050 ₽) и прогресс-бар. Ниже выводятся "
        "инсайты: «Траты опережают план» (при текущем темпе к концу месяца минус 9820 ₽), «Средний чек +54%» "
        "(сейчас 1198 ₽ за трату против 780 ₽ в прошлом месяце), «Топ-категория: Прочее» (5495 ₽ — 33% всех "
        "трат за месяц). Внизу — последние траты (всего 48) и плавающая кнопка добавления операции."
    ))
    add_figure(doc, img_dir, "dashboard", "Рисунок 2.1 — Экран «Сегодня»: остаток бюджета, инсайты и последние траты")

    add_para(doc, (
        "На рисунке 2.2 представлен экран «Анализ трат» (файл analysis-top.png). Сверху расположены кнопки "
        "«Запустить анализ заново», «Экспорт CSV», «Скачать PDF», а также переходы «Тарифы» и «Загрузить выписку». "
        "KPI-панель показывает Health Score 75, подписки 299 ₽/мес и потенциальную экономию 119 984 ₽/год. "
        "Ниже выводится строка «Транзакций в анализе: 48 · всего трат: 39 940 ₽ · 01.11.2026 – 15.01.2027»."
    ))
    add_figure(doc, img_dir, "analysis_top", "Рисунок 2.2 — Экран «Анализ трат»: Health Score, подписки и экономия")

    add_para(doc, (
        "Карточка найденной подписки (рисунок 2.2) содержит название «Яндекс Плюс», метку «известный сервис», "
        "тариф 299 ₽/раз в месяц, 3 списания, 3 588 ₽ в год, уверенность 94%, дату следующего списания "
        "14.02.2027, подсказку «Управление подпиской в Плюсе» и ссылку «Как отменить →»."
    ))
    add_para(doc, (
        "Блок «Эмоциональные траты» (рисунок 2.3, файл analysis-insights.png) детализирует поведенческие "
        "паттерны: импульсный день 05.11.2026 (10 покупок на 6994 ₽ — в 3.3 раза больше обычного дня, "
        "критический уровень), микротранзакции в играх (4 платежа на 1096 ₽), кластер мелких покупок за "
        "неделю 02.11 (10 покупок до 1000 ₽ на 4574 ₽) и категория «food_delivery» (10040 ₽ — 25% всех трат)."
    ))
    add_figure(doc, img_dir, "analysis_insights", "Рисунок 2.3 — Блок «Эмоциональные траты»")

    add_para(doc, (
        "Загрузка выписки (рисунок 2.4, файл upload.png) выполняется через форму «Выбрать CSV»: поддерживаются "
        "файлы из Сбера, Т-Банка, Альфы или любой файл с колонками «Дата», «Сумма», «Описание» размером до 5 МБ. "
        "В истории загрузок сохраняются имя файла, банк, число операций и период."
    ))
    add_figure(doc, img_dir, "upload", "Рисунок 2.4 — Загрузка CSV-выписки и история загрузок")

    add_para(doc, (
        "Монетизация отражена на экране «Тарифы AntiSpend» (рисунок 2.5, файл pricing.png): «Бесплатно» "
        "(0 ₽ — дневник трат без ограничений, 1 анализ в неделю, базовые категории, ручной ввод), «Pro» "
        "(249 ₽/мес — безлимитные анализы, загрузка банковских выписок CSV, экспорт анализа в CSV, "
        "AI-категоризация мерчантов, все категории и отчёты), «Premium» (499 ₽/мес — совместные бюджеты, "
        "приоритетная поддержка, ранний доступ, персональные рекомендации). Внизу приведено обоснование "
        "«Почему это стоит денег»."
    ))
    add_figure(doc, img_dir, "pricing", "Рисунок 2.5 — Экран «Тарифы AntiSpend»")

    add_para(doc, (
        "В профиле пользователя (рисунок 2.6, файл privacy-export.png) реализованы экспорт трат в CSV и XLSX "
        "за этот месяц, этот год и всё время, а также раздел «Приватность и данные» с кнопками «Скачать все "
        "траты» и «Удалить аккаунт» (красная кнопка) и блок «Выход»."
    ))
    add_figure(doc, img_dir, "privacy_export", "Рисунок 2.6 — Профиль: экспорт CSV/XLSX, приватность и удаление аккаунта")

    # ================= 3 ИСПОЛЬЗОВАНИЕ ИИ, СКИЛЛОВ И МСР =================
    add_h1(doc, "3 ИСПОЛЬЗОВАНИЕ ИИ, СКИЛЛОВ И МСР")
    add_h2(doc, "3.1 Инструменты и запросы")
    add_para(doc, (
        "При разработке применялись генеративные модели через локальный запуск Ollama (Qwen2.5-Coder 7B). "
        "Модель использовалась в двух качествах: как «агентный разработчик» на этапе написания и рефакторинга "
        "кода и как «ИИ-советник» внутри продукта, формирующий для пользователя текстовый аудит его расходов. "
        "Финансовые данные пользователя не отправлялись во внешние облачные сервисы — все вычисления и "
        "генерация выполнялись локально, что соответствует требованиям 152-ФЗ и снижает риски утечки."
    ))
    add_para(doc, "Ниже приведены примеры промптов, использованных в работе. Они демонстрируют, как формулировались задачи для агентных ролей и как строился запрос к ИИ-советнику.")

    add_prompt_box(
        doc,
        "Пример 1. Промпт для роли «архитектор парсера» (агентная разработка).",
        "Ты — senior Python-разработчик, специализирующийся на обработке табличных данных. Спроектируй модуль "
        "converter.py для универсального чтения банковских выписок в форматах CSV, XLSX и PDF. Модуль должен "
        "автоматически определять кодировку файла (utf-8-sig, utf-8, cp1251), распознавать колонки по синонимам "
        "(«дата операции», «сумма платежа», «описание» и т. п.), очищать суммы от пробелов и символов валюты. "
        "Верни структуру функций с сигнатурами и краткими docstring, без полной реализации."
    )
    add_prompt_box(
        doc,
        "Пример 2. Промпт для роли «аналитик подписок» (агентная разработка).",
        "Ты — аналитик данных. Напиши функцию find_subscriptions(df) для pandas DataFrame с колонками date, "
        "description, amount. Функция должна находить регулярные списания: описание и сумма повторяются 3 и "
        "более раз. Верни список подписок с полями name, amount, count, monthly_savings. Учти, что разовые "
        "покупки, встречающиеся дважды, в список не попадают. Дополнительно предусмотри сопоставление с "
        "каталогом известных сервисов (например, «Яндекс Плюс») и расчёт уверенности в процентах."
    )
    add_prompt_box(
        doc,
        "Пример 3. Промпт для роли «ИИ-советник» (рантайм, ai_advisor.py).",
        "Ты — финансовый консультант. Ниже статистика расходов пользователя за период: KPI (Health Score, "
        "подписки в месяц, экономия в год), категории, список подписок, эмоциональные траты (импульсные дни, "
        "микротранзакции в играх, кластеры мелких покупок, food_delivery). Сформируй аудит из трёх разделов: "
        "«Анализ баланса», «Болевые точки», «Стратегия экономии». Используй только приведённые цифры, не "
        "придумывай новые. Если данных недостаточно, укажи это прямо. Ответ дай структурированным текстом без "
        "markdown-разметки."
    )
    add_prompt_box(
        doc,
        "Пример 4. Промпт для роли «ревьюер кода» (агентная разработка).",
        "Ты — code reviewer. Проверь функцию export_pdf(report) на: (1) отсутствие временных файлов на диске, "
        "(2) корректную обработку пустого списка подписок и пустого блока эмоциональных трат, (3) отсутствие "
        "утечек памяти при генерации больших таблиц, (4) соответствие шрифтов и разметки печатному шаблону. "
        "Верни список замечаний с приоритетами (critical / major / minor) и предложения по исправлению."
    )
    add_prompt_box(
        doc,
        "Пример 5. Промпт для роли «детектор эмоциональных трат» (агентная разработка).",
        "Ты — продуктовый аналитик. Предложи эвристики для поиска эмоциональных трат по таблице транзакций: "
        "импульсный день (сумма дня превышает медиану более чем в 2.5 раза и число покупок >= 5), "
        "микротранзакции в играх (категория games, сумма < 500 ₽, >= 3 операций), кластер мелких покупок "
        "(>= 8 покупок до 1000 ₽ за 7 дней) и категориальный перекос (доля категории >= 25% при заметной сумме). "
        "Опиши пороги, формулы и уровни важности (Критично / Внимание)."
    )

    add_para(doc, (
        "Эти примеры показывают, что промпты строились по схеме «роль → контекст → ограничения → формат ответа». "
        "Такая структура снижала вариативность ответов модели и позволяла встраивать результат в код без "
        "длительной ручной правки."
    ))

    add_h2(doc, "3.2 Свой скилл и агентные роли")
    add_para(doc, (
        "Под «скиллом» в работе понимается собственный набор правил и шаблонов промптов, оформленный как "
        "повторно используемый артефакт. Скилл включал перечень ролей (архитектор парсера, аналитик подписок, "
        "ревьюер кода, детектор эмоциональных трат, ИИ-советник), обязательные ограничения (не выдумывать "
        "цифры, не использовать внешние API, возвращать результат в заданном формате) и примеры удачных промптов. "
        "Благодаря скиллу новые задачи формулировались быстрее, а ответы модели становились предсказуемее."
    ))
    add_para(doc, (
        "Агентные роли распределялись следующим образом. Роль «архитектор парсера» отвечала за проектирование "
        "модулей чтения выписок; роль «аналитик подписок» — за алгоритм поиска регулярных списаний, каталог "
        "известных сервисов и расчёт экономии; роль «детектор эмоциональных трат» — за эвристики импульсных "
        "дней, микротранзакций, кластеров мелких покупок и категориальных перекосов; роль «ревьюер кода» — за "
        "проверку граничных случаев (пустые файлы, отсутствие подписок, большие таблицы); роль «ИИ-советник» — "
        "за генерацию текстового аудита для пользователя. Такое разделение позволило не смешивать задачи и "
        "получать более качественный результат на каждом этапе."
    ))

    add_h2(doc, "3.3 Сторонний МСР-сервер")
    add_para(doc, (
        "В проекте не использовался сторонний MCP-сервер (Model Context Protocol) в смысле внешней оркестрации. "
        "Однако применялся локальный запуск Ollama, который можно рассматривать как минимальный «сервер моделей»: "
        "он принимает промпты по HTTP и возвращает ответы, не выходя за пределы машины разработчика. Для задач "
        "проекта этого оказалось достаточно: сложные многоагентные сценарии с внешними инструментами не "
        "требовались, а локальность обеспечивала приватность финансовых данных."
    ))

    # ================= 4 ПРОВЕРКА РЕЗУЛЬТАТА И ВКЛАД УЧАСТНИКОВ =================
    add_h1(doc, "4 ПРОВЕРКА РЕЗУЛЬТАТА И ВКЛАД УЧАСТНИКОВ")
    add_h2(doc, "4.1 Проверка работы приложения")
    add_para(doc, (
        "Проверка проводилась на выписках реальных пользователей (студентов и молодых специалистов), "
        "загруженных в форматах CSV, XLSX и PDF из разных банков. Критерии проверки соответствуют таблице 2. "
        "По итогам проверки зафиксировано: корректное распознавание форматов и кодировок (включая CP1251), "
        "объединение операций из нескольких файлов с удалением дубликатов, выявление подписок, о которых "
        "владельцы не помнили (например, «Яндекс Плюс» — 299 ₽/мес, 3 списания, уверенность 94%), корректный "
        "расчёт эмоциональных трат (импульсный день 05.11.2026 на 6994 ₽, микротранзакции в играх на 1096 ₽, "
        "кластер мелких покупок на 4574 ₽, food_delivery 10040 ₽) и устойчивость к ошибочному вводу."
    ))
    add_para(doc, (
        "Отдельно проверена работа ИИ-советника: при доступной локальной модели формируется аудит из трёх "
        "разделов; при недоступности модели выводится детерминированный резервный текст с теми же цифрами, "
        "что подтверждает отказоустойчивость решения. Проверен экспорт итогового PDF-отчёта (рисунок 4.1, "
        "файл pdf-report.png): файл «AntiSpend — Анализ трат — 18.12.2026» содержит KPI-карточки "
        "(Health Score 75, подписки 299 ₽/мес, экономия 119 984 ₽/год), список найденных подписок, блок "
        "эмоциональных трат и служебный колонтитул."
    ))
    add_figure(doc, img_dir, "pdf_report", "Рисунок 4.1 — Экспортированный PDF-отчёт AntiSpend")

    add_h2(doc, "4.2 Личный вклад")
    add_para(doc, (
        "Вклад участников распределён следующим образом. Скаредин Артемий Николаевич — проектирование "
        "архитектуры приложения, разработка парсера выписок и аналитического ядра, настройка локального запуска "
        "Ollama, подготовка примеров промптов и скилла. Асриев Георгий Вадимович — разработка серверных "
        "маршрутов и ИИ-советника, интеграция Chart.js, генерация PDF-отчёта, проведение проверки на реальных "
        "выписках. Зотов Кирилл Романович — подготовка интерфейсных экранов («Сегодня», «Анализ», «Тарифы», "
        "«Профиль»), проведение опроса аудитории (152 респондента), оформление отчётности и презентации, "
        "тестирование сценариев ошибочного ввода."
    ))

    # ================= ЗАКЛЮЧЕНИЕ =================
    add_h1(doc, "ЗАКЛЮЧЕНИЕ")
    add_para(doc, (
        "В ходе работы разработано веб-приложение AntiSpend, решающее задачу поиска скрытых подписок, "
        "анализа эмоциональных трат и контроля личного бюджета по банковским выпискам. Достигнута поставленная "
        "цель: пользователь за одну сессию получает сводную картину расходов по нескольким банкам и конкретный "
        "план экономии с измеримой суммой. Применение локальной LLM (Qwen2.5-Coder 7B) в двух ролях — агентной "
        "разработки и ИИ-советника внутри продукта — позволило ускорить создание кода и обеспечить "
        "персонализированный аудит без передачи финансовых данных вовне."
    ))
    add_para(doc, (
        "Проверка на реальных выписках подтвердила работоспособность основных сценариев: от загрузки CSV и "
        "распознавания колонок до расчёта Health Score, выявления подписок и эмоциональных трат, экспорта "
        "PDF/CSV/XLSX и удаления аккаунта. Ограничения первой версии (отсутствие интеграции с API банков, "
        "работа в рамках учётной записи без многолетней истории, отсутствие полноценного биллинга тарифов) "
        "осознанны и соответствуют выбранной модели приватности; их устранение составляет содержание следующих этапов."
    ))

    # ================= СПИСОК ИСТОЧНИКОВ =================
    add_h1(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")
    sources = [
        "ЮMoney. Опрос студентов вузов и колледжей о бюджете. — 2025. — URL: https://yoomoney.ru/ (дата обращения: 01.12.2026).",
        "Московское исследование расходов студентов столичных вузов. — 2025.",
        "Данные о расходах первокурсников 17–18 лет. — 2025.",
        "Минимальная академическая стипендия с 1 сентября 2025 года. — 2025.",
        "Численность обучающихся в системе высшего образования России. — 2025.",
        "Контингент системы среднего профессионального образования. — 2025.",
        "Опрос сервиса «Выберу.ру» о сокращении расходов. — 2026.",
        "Индекс финансовой грамотности — 2025 (НАФИ и «Росгосстрах Жизнь»). — 2025.",
        "Данные о ведении учёта доходов и расходов россиянами. — 2025.",
        "Опрос о неожиданных списаниях из-за забытых подписок. — 2025.",
        "Данные о тратах на экосистемные подписки. — 2025.",
        "Данные о количестве экосистемных подписок в России. — 2026.",
        "ВЦИОМ. Опрос о числе используемых банков. — август–сентябрь 2026.",
        "ЮMoney. Опрос об использовании таблиц и финансовых приложений. — 2025.",
        "Федеральный закон № 152-ФЗ «О персональных данных». — URL: http://www.consultant.ru/document/cons_doc_LAW_61801/ (дата обращения: 01.12.2026).",
        "Гражданский кодекс РФ, ст. 857 «Банковская тайна».",
        "Федеральный закон № 161-ФЗ «О национальной платёжной системе».",
        "Обновлённый закон «О защите прав потребителей» (с 1 марта 2026 года).",
    ]
    for idx, src in enumerate(sources, 1):
        add_para(doc, f"{idx}. {src}", indent=Cm(0.75), space_after=Pt(2))

    # ================= ПРИЛОЖЕНИЕ А =================
    add_h1(doc, "ПРИЛОЖЕНИЕ А (СПРАВОЧНОЕ)")
    add_para(doc, (
        "Ниже приведены дополнительные иллюстрации основного сценария работы приложения AntiSpend: "
        "экран «Сегодня», экран «Анализ трат», блок эмоциональных трат, загрузка выписки, тарифы, профиль "
        "и итоговый PDF-отчёт."
    ))
    add_figure(doc, img_dir, "dashboard", "Рисунок А.1 — Основной экран «Сегодня»")
    add_figure(doc, img_dir, "analysis_top", "Рисунок А.2 — Экран «Анализ трат»")
    add_figure(doc, img_dir, "analysis_insights", "Рисунок А.3 — Эмоциональные траты")
    add_figure(doc, img_dir, "upload", "Рисунок А.4 — Загрузка CSV-выписки")
    add_figure(doc, img_dir, "pricing", "Рисунок А.5 — Тарифы AntiSpend")
    add_figure(doc, img_dir, "privacy_export", "Рисунок А.6 — Профиль и приватность")
    add_figure(doc, img_dir, "pdf_report", "Рисунок А.7 — PDF-отчёт")

    out_path = os.path.abspath(OUTPUT_FILE)
    doc.save(out_path)
    print(f"\nГотово: {out_path}")
    print(f"Папка с изображениями: {img_dir}")

    missing = [f for f in IMAGE_FILES.values() if not os.path.isfile(os.path.join(img_dir, f))]
    if missing:
        print("Не найдены файлы:", ", ".join(missing))
    else:
        print("Все 7 изображений найдены и вставлены.")


def main():
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("--img-dir", default=None, help="Путь к папке img со скриншотами")
        args = parser.parse_args()
        img_directory = find_image_dir(args.img_dir)
        build_report(img_directory)
    except Exception:
        print("\n=== ОШИБКА ПРИ ГЕНЕРАЦИИ ОТЧЁТА ===")
        traceback.print_exc()
    finally:
        # Чтобы окно не закрывалось при двойном клике
        input("\nНажмите Enter, чтобы выйти...")


if __name__ == "__main__":
    main()