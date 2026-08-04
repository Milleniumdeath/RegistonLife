from datetime import datetime, timedelta
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db.models import Sum
from django.utils import timezone

from pool_config.models import PoolSchedule, ExtraItemCatalog, PaymentSettings
from pool_config.serializers import (
    PoolScheduleSerializer, ExtraItemCatalogSerializer, AvailableSlotSerializer,
    PaymentSettingsSerializer,
)
from authentication.permissions import IsWorkerUserRole
from bookings.models import Booking, BookingStatus


class PoolScheduleManageView(APIView):
    """Ishchilar uchun haftalik grafikni ko'rish va yangilash"""
    permission_classes = [IsWorkerUserRole]

    def get(self, request):
        schedules = PoolSchedule.objects.all().order_by('day_of_week')
        serializer = PoolScheduleSerializer(schedules, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        # Haftalik grafikni ommaviy yaratish yoki yangilash
        schedules_data = request.data
        if not isinstance(schedules_data, list):
            return Response({'error': "Ma'lumotlar ro'yxat (list) ko'rinishida bo'lishi kerak"}, status=status.HTTP_400_BAD_REQUEST)

        updated_schedules = []
        for data in schedules_data:
            day_of_week = data.get('day_of_week')
            schedule, _ = PoolSchedule.objects.update_or_create(
                day_of_week=day_of_week,
                defaults=data
            )
            updated_schedules.append(schedule)

        serializer = PoolScheduleSerializer(updated_schedules, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AvailableSlotsView(APIView):
    """Tanlangan sana uchun mavjud soatlik slotlar va ulardagi bo'sh o'rinlarni chiqarish"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        date_str = request.query_params.get('date')
        if not date_str:
            return Response({'error': "Sana parametri kiritilishi shart (?date=YYYY-MM-DD)"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': "Sana formati noto'g'ri (YYYY-MM-DD bo'lishi kerak)"}, status=status.HTTP_400_BAD_REQUEST)

        # Haftaning kuni: Python'da Dushanba=0 ... Yakshanba=6.
        # Bizning modelda 0=Yakshanba, 1=Dushanba qilib belgilagandik:
        weekday = (target_date.weekday() + 1) % 7

        schedule = PoolSchedule.objects.filter(day_of_week=weekday).first()
        if not schedule or not schedule.is_open:
            return Response({'is_open': False, 'message': "Basseyn ushbu kunda ishlamaydi", 'slots': []}, status=status.HTTP_200_OK)

        # Slotlarni hosil qilamiz
        slots = []
        fmt = "%H:%M"
        current_time = datetime.combine(target_date, schedule.open_time)
        close_time = datetime.combine(target_date, schedule.close_time)
        slot_delta = timedelta(minutes=schedule.slot_duration_minutes)

        # O'tib ketgan vaqtlarni aniqlash uchun mahalliy "hozir"
        now_local = timezone.localtime()
        today = now_local.date()
        now_time = now_local.time()

        while current_time + slot_delta <= close_time:
            next_time = current_time + slot_delta
            start_str = current_time.strftime(fmt)
            end_str = next_time.strftime(fmt)

            # Ushbu slotga qilingan tasdiqlangan va kutilayotgan bronlar sonini hisoblaymiz
            booked_count = Booking.objects.filter(
                booking_date=target_date,
                start_time=start_str,
                status__in=[BookingStatus.PENDING, BookingStatus.CONFIRMED]
            ).aggregate(total=Sum('num_people'))['total'] or 0

            available_capacity = schedule.max_capacity_per_slot - booked_count

            # Vaqt o'tib ketgan bo'lsa (o'tgan sana yoki bugungi o'tgan soat) — bron qilinmaydi
            is_past = target_date < today or (target_date == today and current_time.time() <= now_time)

            slots.append({
                'start_time': start_str,
                'end_time': end_str,
                'max_capacity': schedule.max_capacity_per_slot,
                'booked_count': booked_count,
                'available_capacity': max(0, available_capacity),
                'is_past': is_past,
                'is_available': available_capacity > 0 and not is_past,
            })

            current_time = next_time

        return Response({
            'is_open': True,
            'date': date_str,
            'slots': slots
        }, status=status.HTTP_200_OK)


class ExtraItemCatalogView(APIView):
    """Qo'shimcha buyumlar (Baloncha, qo'l qobiqlari va h.k.) ro'yxati va ishchi boshqaruvi"""
    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.AllowAny()]
        return [IsWorkerUserRole()]

    def get(self, request):
        items = ExtraItemCatalog.objects.filter(is_active=True)
        serializer = ExtraItemCatalogSerializer(items, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ExtraItemCatalogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PaymentSettingsView(APIView):
    """
    To'lov karta ma'lumotlari. GET — to'lov oynasida ko'rsatish uchun (istalgan
    ro'yxatdan o'tgan foydalanuvchi). POST — Admin karta ma'lumotini o'rnatadi/yangilaydi.
    """
    def get_permissions(self):
        if self.request.method == 'GET':
            return [permissions.IsAuthenticated()]
        return [IsWorkerUserRole()]

    def get(self, request):
        settings_obj = PaymentSettings.get_active()
        if not settings_obj:
            return Response({'error': "To'lov sozlamalari hali kiritilmagan"},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(PaymentSettingsSerializer(settings_obj).data, status=status.HTTP_200_OK)

    def post(self, request):
        # Singleton: mavjud yozuvni yangilaymiz yoki yangi yaratamiz
        settings_obj = PaymentSettings.get_active()
        serializer = PaymentSettingsSerializer(instance=settings_obj, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)