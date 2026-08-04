"""Kunlik hisobotni Excel (.xlsx) faylga aylantiruvchi modul."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Stil konstantalari
TITLE_FONT = Font(bold=True, size=14, color="FFFFFF")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BOLD_FONT = Font(bold=True)
TITLE_FILL = PatternFill("solid", fgColor="0EA5E9")   # ochiq ko'k
HEADER_FILL = PatternFill("solid", fgColor="0369A1")  # to'q ko'k
INCOME_FILL = PatternFill("solid", fgColor="DCFCE7")  # ochiq yashil
EXPENSE_FILL = PatternFill("solid", fgColor="FEE2E2")  # ochiq qizil
CENTER = Alignment(horizontal="center", vertical="center")
THIN = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _write_header_row(ws, row, headers):
    for col, title in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CENTER
        cell.border = BORDER


def generate_daily_report_excel(data):
    """data (get_daily_report_data natijasi) asosida .xlsx baytlarini qaytaradi."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Kunlik hisobot"
    fmt = data['fmt_money']
    s = data['summary']

    # --- Sarlavha bloki ---
    ws.merge_cells("A1:F1")
    title = ws["A1"]
    title.value = "RegistonLife — Basseyn kunlik hisoboti"
    title.font = TITLE_FONT
    title.fill = TITLE_FILL
    title.alignment = CENTER

    ws["A2"] = "Ishchi:"
    ws["A2"].font = BOLD_FONT
    ws["B2"] = data['worker_name']
    ws["A3"] = "Telefon:"
    ws["A3"].font = BOLD_FONT
    ws["B3"] = data['worker_phone']
    ws["A4"] = "Sana:"
    ws["A4"].font = BOLD_FONT
    ws["B4"] = data['date'].strftime("%d.%m.%Y")

    row = 6

    # --- TASHRIFLAR (KIRIM) ---
    ws.cell(row=row, column=1, value="TASHRIFLAR (KIRIM)").font = Font(bold=True, size=12, color="15803D")
    row += 1
    _write_header_row(ws, row, ["Vaqt", "Odam soni", "Erkak / Ayol", "Asosiy narx",
                                "Qo'shimcha", "Chegirma", "Jami"])
    row += 1

    for v in data['visit_rows']:
        ws.cell(row=row, column=1, value=v['time']).border = BORDER
        ws.cell(row=row, column=2, value=v['num_people']).border = BORDER
        ws.cell(row=row, column=3, value=f"{v['male_count']} / {v['female_count']}").border = BORDER
        ws.cell(row=row, column=4, value=fmt(v['base_price'])).border = BORDER
        c = ws.cell(row=row, column=5, value=f"{v['extra_label']}\n({fmt(v['extra_sum'])})")
        c.border = BORDER
        ws.cell(row=row, column=6, value=v['discount_label']).border = BORDER
        ws.cell(row=row, column=7, value=fmt(v['total'])).border = BORDER
        for col in range(1, 8):
            ws.cell(row=row, column=col).fill = INCOME_FILL
        row += 1

    if not data['visit_rows']:
        ws.cell(row=row, column=1, value="Ushbu kunda tashriflar yo'q").border = BORDER
        row += 1

    row += 1

    # --- IXTIYORIY (QO'SHIMCHA) KIRIM ---
    if data.get('other_income_rows'):
        ws.cell(row=row, column=1, value="IXTIYORIY (QO'SHIMCHA) KIRIM").font = Font(bold=True, size=12, color="15803D")
        row += 1
        _write_header_row(ws, row, ["Vaqt", "Izoh", "Summa"])
        row += 1
        for inc in data['other_income_rows']:
            ws.cell(row=row, column=1, value=inc['time']).border = BORDER
            ws.cell(row=row, column=2, value=inc['label']).border = BORDER
            ws.cell(row=row, column=3, value=fmt(inc['amount'])).border = BORDER
            for col in range(1, 4):
                ws.cell(row=row, column=col).fill = INCOME_FILL
            row += 1
        row += 1

    # --- XARAJATLAR (CHIQIM) ---
    ws.cell(row=row, column=1, value="XARAJATLAR (CHIQIM)").font = Font(bold=True, size=12, color="B91C1C")
    row += 1
    _write_header_row(ws, row, ["Vaqt", "Turkum", "Izoh", "Summa"])
    row += 1

    for e in data['expense_rows']:
        ws.cell(row=row, column=1, value=e['time']).border = BORDER
        ws.cell(row=row, column=2, value=e['category']).border = BORDER
        ws.cell(row=row, column=3, value=e['label']).border = BORDER
        ws.cell(row=row, column=4, value=fmt(e['amount'])).border = BORDER
        for col in range(1, 5):
            ws.cell(row=row, column=col).fill = EXPENSE_FILL
        row += 1

    if not data['expense_rows']:
        ws.cell(row=row, column=1, value="Ushbu kunda xarajatlar yo'q").border = BORDER
        row += 1

    row += 2

    # --- YAKUNIY JAMLANMA ---
    ws.cell(row=row, column=1, value="YAKUNIY JAMLANMA").font = Font(bold=True, size=12, color="0369A1")
    row += 1
    summary_rows = [
        ("Jami tashrif buyuruvchilar", f"{s['total_visitors']} kishi"),
        ("Erkaklar / Ayollar", f"{s['total_male']} / {s['total_female']}"),
        ("Asosiy kirim", fmt(s['total_base_income'])),
        ("Buyum ijarasidan kirim", fmt(s['total_extra_income'])),
        ("Ixtiyoriy (qo'shimcha) kirim", fmt(s['total_other_income'])),
        ("Berilgan chegirmalar", "− " + fmt(s['total_discount'])),
        ("JAMI KIRIM", fmt(s['total_income'])),
        ("JAMI CHIQIM", fmt(s['total_expense'])),
        ("SOF FOYDA", fmt(s['net_profit'])),
    ]
    for label, value in summary_rows:
        lc = ws.cell(row=row, column=1, value=label)
        lc.font = BOLD_FONT
        lc.border = BORDER
        vc = ws.cell(row=row, column=2, value=value)
        vc.border = BORDER
        if label in ("JAMI KIRIM", "JAMI CHIQIM", "SOF FOYDA"):
            lc.font = Font(bold=True, size=11)
            vc.font = Font(bold=True, size=11)
        row += 1

    # Ustun kengliklari
    widths = [20, 12, 16, 22, 28, 30, 22]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
