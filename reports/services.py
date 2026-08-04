"""
Hisobot uchun ma'lumot yig'uvchi servis.

Bitta ishchining bitta kundagi barcha faoliyati (smenalar, tashriflar,
qo'shimcha buyumlar va xarajatlar) yig'ilib, tartibli dict ko'rinishida qaytariladi.
Bu ma'lumotdan ham PDF, ham Excel hisobotlari yasaladi.
"""
from decimal import Decimal

from django.db.models import Sum

from shifts.models import Shift, ShiftType
from visits.models import Visit
from expenses.models import Expense, ExpenseCategory
from transactions.models import OtherIncome


def _fmt_money(value):
    """1234567.5 -> "1 234 568 so'm" ko'rinishida (mingliklar probel bilan)."""
    value = value or Decimal('0')
    return f"{value:,.0f}".replace(",", " ") + " so'm"


def get_daily_report_data(worker, target_date):
    """
    Berilgan ishchi va sana uchun to'liq kunlik hisobot ma'lumotini qaytaradi.
    Smenalar started_at sanasi bo'yicha filtrlanadi.
    """
    shifts = (
        Shift.objects
        .filter(worker=worker, started_at__date=target_date)
        .order_by('started_at')
    )

    visits = (
        Visit.objects
        .filter(shift__in=shifts)
        .prefetch_related('extra_items__item')
        .order_by('entry_time')
    )

    other_incomes = (
        OtherIncome.objects
        .filter(shift__in=shifts)
        .order_by('created_at')
    )

    expenses = (
        Expense.objects
        .filter(shift__in=shifts)
        .order_by('created_at')
    )

    # --- Tashriflar (kirim) qatorlari ---
    visit_rows = []
    total_base_income = Decimal('0')
    total_extra_income = Decimal('0')
    total_discount = Decimal('0')
    total_male = 0
    total_female = 0
    total_visitors = 0

    for v in visits:
        extra_items = list(v.extra_items.all())
        extra_sum = sum((ei.subtotal for ei in extra_items), Decimal('0'))
        extra_label = ", ".join(
            f"{ei.item.name} x{ei.quantity}" for ei in extra_items
        ) or "—"

        discount = v.discount_amount or Decimal('0')
        # Chegirma yorlig'i: foizda berilgan bo'lsa foizni ham ko'rsatamiz
        if discount > 0:
            pct = f" ({v.discount_percent:.0f}%)" if (v.discount_percent or 0) > 0 else ""
            discount_label = f"{_fmt_money(discount)}{pct} — {v.discount_reason or '—'}"
        else:
            discount_label = "—"

        row_total = v.base_price + extra_sum - discount
        visit_rows.append({
            'time': v.entry_time.astimezone().strftime('%H:%M'),
            'num_people': v.num_people,
            'male_count': v.male_count,
            'female_count': v.female_count,
            'base_price': v.base_price,
            'extra_label': extra_label,
            'extra_sum': extra_sum,
            'discount': discount,
            'discount_percent': v.discount_percent or Decimal('0'),
            'discount_reason': v.discount_reason or '',
            'discount_label': discount_label,
            'total': row_total,
        })

        total_base_income += v.base_price
        total_extra_income += extra_sum
        total_discount += discount
        total_male += v.male_count
        total_female += v.female_count
        total_visitors += v.num_people

    # --- Ixtiyoriy (qo'shimcha) kirim qatorlari ---
    other_income_rows = []
    total_other_income = Decimal('0')
    for inc in other_incomes:
        other_income_rows.append({
            'time': inc.created_at.astimezone().strftime('%H:%M'),
            'label': inc.label,
            'amount': inc.amount,
        })
        total_other_income += inc.amount

    # --- Xarajatlar (chiqim) qatorlari ---
    category_labels = dict(ExpenseCategory.choices)
    expense_rows = []
    total_expense = Decimal('0')
    for e in expenses:
        label = e.custom_label or category_labels.get(e.category, e.category)
        expense_rows.append({
            'time': e.created_at.astimezone().strftime('%H:%M'),
            'category': category_labels.get(e.category, e.category),
            'label': label,
            'amount': e.amount,
        })
        total_expense += e.amount

    # Haqiqiy tushum — berilgan chegirmalar ayirilgan holda
    total_income = total_base_income + total_extra_income + total_other_income - total_discount
    net_profit = total_income - total_expense

    shift_labels = dict(ShiftType.choices)
    shift_summaries = [{
        'type': shift_labels.get(s.shift_type, s.shift_type),
        'started_at': s.started_at.astimezone().strftime('%H:%M'),
        'ended_at': s.ended_at.astimezone().strftime('%H:%M') if s.ended_at else "Ochiq",
        'is_active': s.is_active,
    } for s in shifts]

    return {
        'worker_name': worker.get_full_name() or worker.username,
        'worker_phone': worker.phone_number or "—",
        'date': target_date,
        'shifts': shift_summaries,
        'visit_rows': visit_rows,
        'other_income_rows': other_income_rows,
        'expense_rows': expense_rows,
        'summary': {
            'total_visitors': total_visitors,
            'total_male': total_male,
            'total_female': total_female,
            'total_base_income': total_base_income,
            'total_extra_income': total_extra_income,
            'total_other_income': total_other_income,
            'total_discount': total_discount,
            'total_income': total_income,
            'total_expense': total_expense,
            'net_profit': net_profit,
        },
        'fmt_money': _fmt_money,
    }
