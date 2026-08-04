from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from django.db import transaction

from shifts.models import Shift
from visits.models import Visit, VisitExtraItem
from pool_config.models import ExtraItemCatalog
from visits.serializers import CreateVisitSerializer, VisitDetailSerializer
from authentication.permissions import IsWorkerUserRole


class CreateVisitView(APIView):
    """Offlayn mijozlarni kassadan o'tkazish (Kirim qilish)"""
    permission_classes = [IsWorkerUserRole]

    def post(self, request):
        # Aktiv smenani topamiz
        active_shift = Shift.objects.filter(worker=request.user, is_active=True).first()
        if not active_shift:
            return Response({'error': "Mijozni qabul qilish uchun avval smenani oching!"},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = CreateVisitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        num_people = data['num_people']
        base_price_per_person = data['base_price']

        visit_total_price = Decimal(num_people) * base_price_per_person

        # 1. Qo'shimcha buyumlarni oldindan tekshiramiz va summasini hisoblaymiz
        #    (chegirma umumiy summadan olinadi, shuning uchun avval kerak).
        resolved_items = []
        extra_total = Decimal('0.00')
        for item_data in data.get('extra_items', []):
            item_id = item_data.get('item_id')
            if not item_id:
                raise ValidationError({'extra_items': "Har bir buyum uchun 'item_id' kiritilishi shart."})

            item = ExtraItemCatalog.objects.filter(id=item_id, is_active=True).first()
            if not item:
                raise ValidationError({'extra_items': f"Buyum topilmadi yoki faol emas: {item_id}"})

            qty = int(item_data.get('quantity', 1))
            subtotal = item.price * Decimal(qty)
            resolved_items.append((item, qty, subtotal))
            extra_total += subtotal

        # 2. Chegirmani hisoblaymiz: foiz berilgan bo'lsa u ustunlik qiladi.
        subtotal_before_discount = visit_total_price + extra_total
        discount_percent = data.get('discount_percent') or Decimal('0')
        discount_amount = data.get('discount_amount') or Decimal('0')

        if discount_percent > 0:
            discount_amount = (subtotal_before_discount * discount_percent / Decimal('100')
                               ).quantize(Decimal('0.01'))
        else:
            discount_percent = Decimal('0')

        if discount_amount > subtotal_before_discount:
            raise ValidationError({'discount_amount': (
                f"Chegirma ({discount_amount:.0f} so'm) umumiy summadan "
                f"({subtotal_before_discount:.0f} so'm) katta bo'lishi mumkin emas."
            )})

        with transaction.atomic():
            # 3. Visit yaratamiz
            visit = Visit.objects.create(
                shift=active_shift,
                worker=request.user,
                num_people=num_people,
                male_count=data.get('male_count', 0),
                female_count=data.get('female_count', 0),
                base_price=visit_total_price,
                discount_amount=discount_amount,
                discount_percent=discount_percent,
                discount_reason=(data.get('discount_reason') or '').strip(),
            )

            # 4. Qo'shimcha ijaraga berilgan buyumlarni saqlaymiz
            for item, qty, subtotal in resolved_items:
                VisitExtraItem.objects.create(
                    visit=visit, item=item, quantity=qty, subtotal=subtotal
                )

            # 5. Smena statistikasi: tushum chegirmadan KEYINGI haqiqiy summa
            active_shift.total_income += subtotal_before_discount - discount_amount
            active_shift.total_visitors += num_people
            active_shift.save()

        return Response({
            'message': "Mijoz muvaffaqiyatli kirim qilindi.",
            'visit': VisitDetailSerializer(visit).data
        }, status=status.HTTP_201_CREATED)