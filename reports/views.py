from datetime import datetime, timedelta

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.utils import timezone

from shifts.models import Shift
from bookings.models import Booking, BookingStatus
from authentication.permissions import IsAdminUserRole, IsWorkerUserRole
from authentication.models import UserRole
from reports.services import get_daily_report_data
from reports.excel import generate_daily_report_excel
from reports.pdf import generate_daily_report_pdf

User = get_user_model()


def _resolve_report_target(request):
    """
    So'rovdan hisobot uchun (ishchi, sana) ni aniqlaydi.
    - Sana: ?date=YYYY-MM-DD (standart: bugun).
    - Ishchi: standart — so'rov yuborgan foydalanuvchi.
      Admin ?worker_id=<uuid> orqali boshqa ishchini tanlashi mumkin.
    Xatolik bo'lsa (target_worker=None, error_response) qaytaradi.
    """
    date_str = request.query_params.get('date')
    if date_str:
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return None, None, Response(
                {'error': "Sana formati noto'g'ri (YYYY-MM-DD bo'lishi kerak)"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    else:
        target_date = timezone.localdate()

    worker_id = request.query_params.get('worker_id')
    if worker_id and request.user.role == UserRole.ADMIN:
        target_worker = User.objects.filter(id=worker_id).first()
        if not target_worker:
            return None, None, Response(
                {'error': "Ishchi topilmadi"}, status=status.HTTP_404_NOT_FOUND
            )
    else:
        # Ishchi faqat o'z hisobotini oladi
        target_worker = request.user

    return target_worker, target_date, None


class AnalyticsDashboardView(APIView):
    """Admin Dashboard uchun umumiy moliyaviy analitika"""
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        now = timezone.now()
        today = now.date()
        start_of_week = today - timedelta(days=today.weekday())
        start_of_month = today.replace(day=1)

        # 1. Bugungi tushum va xarajat
        today_shifts = Shift.objects.filter(started_at__date=today)
        today_income = today_shifts.aggregate(total=Sum('total_income'))['total'] or 0
        today_expense = today_shifts.aggregate(total=Sum('total_expense'))['total'] or 0
        today_visitors = today_shifts.aggregate(total=Sum('total_visitors'))['total'] or 0

        # 2. Shu haftalik tushum va xarajat
        week_shifts = Shift.objects.filter(started_at__date__gte=start_of_week)
        week_income = week_shifts.aggregate(total=Sum('total_income'))['total'] or 0
        week_expense = week_shifts.aggregate(total=Sum('total_expense'))['total'] or 0

        # 3. Shu oylik tushum va xarajat
        month_shifts = Shift.objects.filter(started_at__date__gte=start_of_month)
        month_income = month_shifts.aggregate(total=Sum('total_income'))['total'] or 0
        month_expense = month_shifts.aggregate(total=Sum('total_expense'))['total'] or 0

        # 4. Onlayn bronlardan tushgan tasdiqlangan avanslar
        confirmed_advance = Booking.objects.filter(
            status=BookingStatus.CONFIRMED
        ).aggregate(total=Sum('advance_amount'))['total'] or 0

        return Response({
            'today': {
                'income': today_income,
                'expense': today_expense,
                'net_profit': today_income - today_expense,
                'visitors': today_visitors
            },
            'this_week': {
                'income': week_income,
                'expense': week_expense,
                'net_profit': week_income - week_expense
            },
            'this_month': {
                'income': month_income,
                'expense': month_expense,
                'net_profit': month_income - month_expense
            },
            'total_online_advances': confirmed_advance
        }, status=status.HTTP_200_OK)


class DailyReportPreviewView(APIView):
    """
    Kunlik hisobotni JSON ko'rinishida qaytaradi (interaktiv dizayn / oldindan ko'rish uchun).
    Ishchi o'z hisobotini, Admin istalgan ishchini ?worker_id bilan ko'ra oladi.
    """
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        worker, target_date, error = _resolve_report_target(request)
        if error:
            return error

        data = get_daily_report_data(worker, target_date)
        s = data['summary']
        return Response({
            'worker_name': data['worker_name'],
            'worker_phone': data['worker_phone'],
            'date': target_date.isoformat(),
            'shifts': data['shifts'],
            'visits': [
                {**v, 'base_price': float(v['base_price']),
                 'extra_sum': float(v['extra_sum']),
                 'discount': float(v['discount']),
                 'discount_percent': float(v['discount_percent']),
                 'total': float(v['total'])}
                for v in data['visit_rows']
            ],
            'other_incomes': [
                {**inc, 'amount': float(inc['amount'])} for inc in data['other_income_rows']
            ],
            'expenses': [
                {**e, 'amount': float(e['amount'])} for e in data['expense_rows']
            ],
            'summary': {
                'total_visitors': s['total_visitors'],
                'total_male': s['total_male'],
                'total_female': s['total_female'],
                'total_base_income': float(s['total_base_income']),
                'total_extra_income': float(s['total_extra_income']),
                'total_other_income': float(s['total_other_income']),
                'total_discount': float(s['total_discount']),
                'total_income': float(s['total_income']),
                'total_expense': float(s['total_expense']),
                'net_profit': float(s['net_profit']),
            },
        }, status=status.HTTP_200_OK)


class DailyReportExcelView(APIView):
    """Kunlik hisobotni Excel (.xlsx) fayl sifatida yuklab beradi."""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        worker, target_date, error = _resolve_report_target(request)
        if error:
            return error

        data = get_daily_report_data(worker, target_date)
        content = generate_daily_report_excel(data)

        filename = f"hisobot_{worker.username}_{target_date.isoformat()}.xlsx"
        response = HttpResponse(
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class DailyReportPDFView(APIView):
    """Kunlik hisobotni PDF fayl sifatida yuklab beradi (chop etish uchun)."""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        worker, target_date, error = _resolve_report_target(request)
        if error:
            return error

        data = get_daily_report_data(worker, target_date)
        content = generate_daily_report_pdf(data)

        filename = f"hisobot_{worker.username}_{target_date.isoformat()}.pdf"
        response = HttpResponse(content, content_type="application/pdf")
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response