"""Kunlik hisobotni PDF faylga aylantiruvchi modul (reportlab)."""
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
)

SKY = colors.HexColor("#0EA5E9")
DARK_SKY = colors.HexColor("#0369A1")
GREEN = colors.HexColor("#15803D")
RED = colors.HexColor("#B91C1C")
LIGHT_GREEN = colors.HexColor("#DCFCE7")
LIGHT_RED = colors.HexColor("#FEE2E2")
GREY = colors.HexColor("#CBD5E1")


def _section_title(text, color):
    style = ParagraphStyle('section', fontName='Helvetica-Bold', fontSize=12,
                           textColor=color, spaceBefore=10, spaceAfter=6)
    return Paragraph(text, style)


def generate_daily_report_pdf(data):
    """data (get_daily_report_data natijasi) asosida PDF baytlarini qaytaradi."""
    fmt = data['fmt_money']
    s = data['summary']
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=15 * mm, bottomMargin=15 * mm,
        leftMargin=12 * mm, rightMargin=12 * mm,
        title="RegistonLife kunlik hisobot",
    )
    styles = getSampleStyleSheet()
    cell = ParagraphStyle('cell', fontName='Helvetica', fontSize=8, leading=10)
    elements = []

    # --- Sarlavha ---
    title_style = ParagraphStyle('title', fontName='Helvetica-Bold', fontSize=16,
                                 textColor=colors.white, alignment=1)
    header_tbl = Table([[Paragraph("RegistonLife — Basseyn kunlik hisoboti", title_style)]],
                       colWidths=[186 * mm])
    header_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), SKY),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(header_tbl)
    elements.append(Spacer(1, 8))

    info = (f"<b>Ishchi:</b> {data['worker_name']} &nbsp;&nbsp; "
            f"<b>Tel:</b> {data['worker_phone']} &nbsp;&nbsp; "
            f"<b>Sana:</b> {data['date'].strftime('%d.%m.%Y')}")
    elements.append(Paragraph(info, styles['Normal']))

    # --- TASHRIFLAR (KIRIM) ---
    elements.append(_section_title("TASHRIFLAR (KIRIM)", GREEN))
    visit_head = ["Vaqt", "Odam", "Erkak/Ayol", "Asosiy narx", "Qo'shimcha", "Chegirma", "Jami"]
    visit_data = [visit_head]
    for v in data['visit_rows']:
        visit_data.append([
            v['time'], str(v['num_people']), f"{v['male_count']}/{v['female_count']}",
            fmt(v['base_price']),
            Paragraph(f"{v['extra_label']} ({fmt(v['extra_sum'])})", cell),
            Paragraph(v['discount_label'], cell),
            fmt(v['total']),
        ])
    if not data['visit_rows']:
        visit_data.append(["—", "—", "—", "—", "Tashriflar yo'q", "—", "—"])

    visit_tbl = Table(visit_data,
                      colWidths=[14*mm, 12*mm, 18*mm, 28*mm, 48*mm, 40*mm, 26*mm],
                      repeatRows=1)
    visit_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), DARK_SKY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GREEN]),
        ('GRID', (0, 0), (-1, -1), 0.5, GREY),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (2, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(visit_tbl)

    # --- IXTIYORIY (QO'SHIMCHA) KIRIM ---
    if data.get('other_income_rows'):
        elements.append(_section_title("IXTIYORIY (QO'SHIMCHA) KIRIM", GREEN))
        oi_data = [["Vaqt", "Izoh", "Summa"]]
        for inc in data['other_income_rows']:
            oi_data.append([inc['time'], Paragraph(inc['label'], cell), fmt(inc['amount'])])
        oi_tbl = Table(oi_data, colWidths=[16*mm, 130*mm, 40*mm], repeatRows=1)
        oi_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), DARK_SKY),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GREEN]),
            ('GRID', (0, 0), (-1, -1), 0.5, GREY),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(oi_tbl)

    # --- XARAJATLAR (CHIQIM) ---
    elements.append(_section_title("XARAJATLAR (CHIQIM)", RED))
    exp_data = [["Vaqt", "Turkum", "Izoh", "Summa"]]
    for e in data['expense_rows']:
        exp_data.append([e['time'], e['category'], Paragraph(e['label'], cell), fmt(e['amount'])])
    if not data['expense_rows']:
        exp_data.append(["—", "—", "Xarajatlar yo'q", "—"])

    exp_tbl = Table(exp_data, colWidths=[16*mm, 40*mm, 90*mm, 40*mm], repeatRows=1)
    exp_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), DARK_SKY),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_RED]),
        ('GRID', (0, 0), (-1, -1), 0.5, GREY),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(exp_tbl)

    # --- YAKUNIY JAMLANMA ---
    elements.append(_section_title("YAKUNIY JAMLANMA", DARK_SKY))
    summary_data = [
        ["Jami tashrif buyuruvchilar", f"{s['total_visitors']} kishi"],
        ["Erkaklar / Ayollar", f"{s['total_male']} / {s['total_female']}"],
        ["Asosiy kirim", fmt(s['total_base_income'])],
        ["Buyum ijarasidan kirim", fmt(s['total_extra_income'])],
        ["Ixtiyoriy (qo'shimcha) kirim", fmt(s['total_other_income'])],
        ["Berilgan chegirmalar", "- " + fmt(s['total_discount'])],
        ["JAMI KIRIM", fmt(s['total_income'])],
        ["JAMI CHIQIM", fmt(s['total_expense'])],
        ["SOF FOYDA", fmt(s['net_profit'])],
    ]
    sum_tbl = Table(summary_data, colWidths=[100*mm, 86*mm])
    sum_tbl.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, GREY),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        # Oxirgi 3 qatorni (JAMI KIRIM / JAMI CHIQIM / SOF FOYDA) ajratib ko'rsatamiz
        ('BACKGROUND', (0, 5), (-1, 5), LIGHT_GREEN),
        ('BACKGROUND', (0, 6), (-1, 6), LIGHT_RED),
        ('BACKGROUND', (0, 7), (-1, 7), colors.HexColor("#DBEAFE")),
        ('FONTNAME', (0, 5), (-1, 7), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 5), (-1, 7), 10),
    ]))
    elements.append(sum_tbl)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
