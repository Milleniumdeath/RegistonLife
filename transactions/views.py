from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from datetime import datetime

from shifts.models import Shift
from visits.models import Visit
from transactions.models import OtherIncome
from transactions.serializers import OtherIncomeSerializer
from authentication.permissions import IsWorkerUserRole


class CreateOtherIncomeView(APIView):
    """Ixtiyoriy (qo'shimcha) kirim kiritish. Aktiv smena tushumiga qo'shiladi."""
    permission_classes = [IsWorkerUserRole]

    def post(self, request):
        active_shift = Shift.objects.filter(worker=request.user, is_active=True).first()
        if not active_shift:
            return Response({'error': "Kirim kiritish uchun avval smenani oching!"},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = OtherIncomeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']

        with transaction.atomic():
            income = serializer.save(shift=active_shift)
            # Poyga holatining oldini olish uchun F() ishlatamiz
            Shift.objects.filter(pk=active_shift.pk).update(
                total_income=F('total_income') + amount
            )

        return Response({
            'message': "Ixtiyoriy kirim muvaffaqiyatli saqlandi",
            'income': OtherIncomeSerializer(income).data
        }, status=status.HTTP_201_CREATED)


class IncomeJournalView(APIView):
    """
    Kirimlar jurnali — tanlangan sanadagi barcha kirimlar (tashriflar + ixtiyoriy
    kirimlar) vaqti bo'yicha birlashtirilib ko'rsatiladi.
    ?date=YYYY-MM-DD (standart: bugun). Admin ?worker_id bilan boshqa ishchini ko'radi.
    """
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        date_str = request.query_params.get('date')
        if date_str:
            try:
                target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': "Sana formati noto'g'ri (YYYY-MM-DD)"},
                                status=status.HTTP_400_BAD_REQUEST)
        else:
            target_date = timezone.localdate()

        shifts = Shift.objects.filter(worker=request.user, started_at__date=target_date)

        entries = []
        total = Decimal('0')

        for v in Visit.objects.filter(shift__in=shifts).prefetch_related('extra_items'):
            extra_sum = sum((ei.subtotal for ei in v.extra_items.all()), Decimal('0'))
            amount = v.base_price + extra_sum
            total += amount
            entries.append({
                'type': 'visit',
                'time': v.entry_time.astimezone().strftime('%H:%M'),
                'label': f"Tashrif ({v.num_people} kishi)",
                'amount': float(amount),
            })

        for inc in OtherIncome.objects.filter(shift__in=shifts):
            total += inc.amount
            entries.append({
                'type': 'other',
                'time': inc.created_at.astimezone().strftime('%H:%M'),
                'label': inc.label,
                'amount': float(inc.amount),
            })

        entries.sort(key=lambda e: e['time'])

        return Response({
            'date': target_date.isoformat(),
            'entries': entries,
            'total_income': float(total),
        }, status=status.HTTP_200_OK)
